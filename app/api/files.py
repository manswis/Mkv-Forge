"""Library files and single-file inspection/rescan API endpoints."""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import stat
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse

from app.config import AppConstants
from app.db.repositories import JobRepository, MediaFileRepository, decode_audio_summary_json
from app.models.schemas import (
    AudioTrackSummary,
    AudioTypeFacet,
    FolderTreeEntry,
    LibraryFacets,
    MediaFileDetailResponse,
    MediaFileInfoResponse,
    MediaFileListItem,
    MediaFileListResponse,
    OtherFileEntry,
    SidecarSubtitleInfo,
)
from app.services.file_diagnostics import apply_file_diagnostics
from app.services.folder_service import (
    parse_visible_extensions_set,
    search_storage_other_files,
)
from app.services.folder_sync import FolderReconcileCache, reconcile_folder_snapshot
from app.services.media_info_extractor import extract_media_file_info
from app.services.playback_profile import (
    PlaybackProfileSpec,
    evaluate_file_needs_conversion,
)
from app.services.probe_parser import extract_attachments_from_probe, parse_mkvmerge_json
from app.services.subtitle_service import (
    discover_sidecar_subtitles_sync,
    find_conflicting_media_replace_job,
)
from app.services.thumbnail_service import (
    extract_attachment_preview_bytes,
    get_or_extract_other_file_thumbnail,
    get_or_extract_thumbnail,
    is_image_attachment,
    is_other_file_thumbnail_candidate,
)
from app.services.deep_probe_service import (
    merge_deep_probe_into_payload,
    probe_file_deep,
)
from app.services.ffprobe_parser import has_current_ffprobe_deep
from app.services.scanner import (
    LibraryScanner,
    ProbeError,
    exec_probe_subprocess,
    probe_container_tags_with_ffprobe,
)
from app.services.watcher import LibraryWatcher
from app.utils.paths import (
    PathSafetyError,
    normalize_storage_filepath,
    safe_resolve_path,
    to_relative_storage_path,
)

router = APIRouter(prefix="/api/files", tags=["files"])
logger = logging.getLogger(__name__)


def _row_to_list_item(
    row: dict[str, Any],
    *,
    playback_profile: PlaybackProfileSpec | None = None,
) -> MediaFileListItem:
    """Convert a SQLite media_files row into a MediaFileListItem schema."""
    summary_dicts = decode_audio_summary_json(row.get("audio_summary_json"))
    audio_summary = [AudioTrackSummary(**entry) for entry in summary_dicts]
    container_title = str(row.get("container_title") or "")
    has_global_tags = bool(row.get("has_global_tags"))
    scan_status = str(row.get("scan_status") or AppConstants.FILE_SCAN_STATUS_READY)
    needs_conversion = (
        evaluate_file_needs_conversion(
            summary_dicts, playback_profile, scan_status=scan_status
        )
        if playback_profile is not None
        else False
    )

    return MediaFileListItem(
        id=int(row["id"]),
        filepath=str(row["filepath"]),
        folder=str(row["folder"]),
        filename=str(row["filename"]),
        size_bytes=int(row["size_bytes"]),
        mtime=float(row["mtime"]),
        duration_us=int(row["duration_us"]),
        resolution=row.get("resolution"),
        video_codec=row.get("video_codec"),
        video_dynamic_range=row.get("video_dynamic_range"),
        video_dv_profile=row.get("video_dv_profile"),
        audio_summary=audio_summary,
        subtitle_count=int(row.get("subtitle_count") or 0),
        container_title=container_title,
        has_global_tags=has_global_tags,
        has_metadata=bool(container_title) or has_global_tags,
        has_aac_51=bool(row.get("has_aac_51")),
        has_ac3_eac3=bool(row.get("has_ac3_eac3")),
        has_cover_art=bool(row.get("has_cover_art")),
        needs_conversion=needs_conversion,
        scan_status=scan_status,  # type: ignore[arg-type]
        verify_status=row.get("verify_status"),
        verify_mode=row.get("verify_mode"),
        verify_error_count=row.get("verify_error_count"),
        verified_at=row.get("verified_at"),
        scanned_at=str(row["scanned_at"]),
    )


def _row_to_detail(
    row: dict[str, Any],
    raw_payload_override: dict[str, Any] | None = None,
) -> MediaFileDetailResponse:
    """Convert a full media_files row (with raw_json) into MediaFileDetailResponse."""
    base = _row_to_list_item(row)
    if raw_payload_override is not None:
        raw_payload = raw_payload_override
    else:
        raw_json_str = str(row.get("raw_json") or "{}")
        try:
            raw_payload = json.loads(raw_json_str)
        except json.JSONDecodeError:
            raw_payload = {}

    probe = parse_mkvmerge_json(raw_payload if isinstance(raw_payload, dict) else {})
    return MediaFileDetailResponse(
        **base.model_dump(),
        has_track_tags=probe.has_track_tags,
        global_tags_count=probe.global_tags_count,
        track_tags_count=probe.track_tags_count,
        attachments_count=probe.attachments_count,
        chapters_count=probe.chapters_count,
        attachments=list(probe.attachments),
        tag_entries=list(probe.tag_entries),
        tracks=probe.tracks,
    )


def _has_active_job_for_filepath(
    job_repo: JobRepository | None,
    filepath: str,
) -> bool:
    """Return True if any currently running job targets `filepath`."""
    if job_repo is None:
        return False
    target = str(filepath or "").strip().lstrip("/")
    if not target:
        return False
    for job in job_repo.list_active():
        active_fp = str(job.get("filepath") or "").strip().lstrip("/")
        if active_fp == target:
            return True
    return False


async def _enrich_raw_payload_tags(
    request: Request,
    row: dict[str, Any],
    *,
    include_deep: bool = False,
) -> dict[str, Any]:
    """Parse `row['raw_json']` and lazily enrich `ffprobe_deep` & `container_tags` if missing.

    - Only performs deep FFprobe backfill when `include_deep=True` (File Info view),
      the row is in `'ready'` state with parsed tracks, and no active job owns the file.
    - Persists lazily discovered `ffprobe_deep` metadata back to SQLite with an
      optimistic `(mtime, size_bytes)` guard so stale probes cannot clobber rescans.
    """
    raw_json_str = str(row.get("raw_json") or "{}")
    try:
        parsed = json.loads(raw_json_str)
    except json.JSONDecodeError:
        return {}
    if not isinstance(parsed, dict):
        return {}

    scan_status = str(row.get("scan_status") or AppConstants.FILE_SCAN_STATUS_READY)
    raw_tracks = parsed.get("tracks")
    has_parsed_tracks = isinstance(raw_tracks, list) and len(raw_tracks) > 0
    needs_deep = (
        include_deep
        and scan_status == AppConstants.FILE_SCAN_STATUS_READY
        and has_parsed_tracks
        and not has_current_ffprobe_deep(parsed)
    )
    global_tags = parsed.get("global_tags")
    needs_tags = (
        isinstance(global_tags, list)
        and len(global_tags) > 0
        and "container_tags" not in parsed
    )
    if not needs_deep and not needs_tags:
        return parsed

    try:
        storage_dir = request.app.state.settings.storage_dir
        rel_filepath = str(row["filepath"])
        abs_path = safe_resolve_path(rel_filepath, storage_dir)
        if not await asyncio.to_thread(abs_path.is_file):
            return parsed

        if needs_deep:
            job_repo: JobRepository | None = getattr(request.app.state, "job_repo", None)
            if await asyncio.to_thread(_has_active_job_for_filepath, job_repo, rel_filepath):
                needs_deep = False

        if needs_deep:
            deep_payload = await probe_file_deep(
                abs_path,
                exec_fn=exec_probe_subprocess,
            )
            updated, changed = merge_deep_probe_into_payload(parsed, deep_payload)
            if changed:
                parsed = updated
                file_id = row.get("id")
                media_repo: MediaFileRepository | None = getattr(
                    request.app.state, "media_repo", None
                )
                if media_repo is not None and file_id is not None:
                    refreshed_probe = parse_mkvmerge_json(parsed)
                    updated_raw_json = json.dumps(parsed, separators=(",", ":"))
                    expected_mtime = (
                        float(row["mtime"]) if row.get("mtime") is not None else None
                    )
                    expected_size = (
                        int(row["size_bytes"])
                        if row.get("size_bytes") is not None
                        else None
                    )
                    await asyncio.to_thread(
                        media_repo.update_deep_probe_metadata,
                        int(file_id),
                        raw_json=updated_raw_json,
                        video_dynamic_range=refreshed_probe.video_dynamic_range,
                        video_dv_profile=refreshed_probe.video_dv_profile,
                        audio_summary_json=refreshed_probe.audio_summary_json,
                        expected_mtime=expected_mtime,
                        expected_size_bytes=expected_size,
                    )
                return parsed

        if needs_tags:
            tags = await probe_container_tags_with_ffprobe(abs_path)
            if tags:
                parsed["container_tags"] = tags
    except Exception:
        pass
    return parsed


def _load_library_queries(
    media_repo: MediaFileRepository,
    *,
    q: str | None,
    folder: str | None,
    focus_filepath: str | None = None,
    audio_type: str | None,
    audio_codec: str | None,
    video_codec: str | None,
    resolution: str | None,
    dynamic_range: str | None,
    audio_channels: str | None,
    audio_language: str | None,
    no_subtitles: bool,
    aac51_only: bool,
    aac51: bool,
    has_metadata: bool,
    no_dolby: bool,
    needs_conversion: bool,
    playback_profile: PlaybackProfileSpec | None,
    sort: str,
    order: str,
    page: int,
    limit: int,
) -> tuple[
    list[dict[str, Any]],
    int,
    list[str],
    list[dict[str, Any]],
    dict[str, int],
    dict[str, int],
    int,
    int | None,
    int | None,
]:
    """Execute all Library SQLite read queries in a single worker-thread call."""
    focus_file_id: int | None = None
    focus_index: int | None = None
    effective_page = page
    if focus_filepath and folder and not needs_conversion:
        located = media_repo.locate_file_position(
            filepath=focus_filepath,
            folder=folder,
            q=q,
            audio_type=audio_type,
            audio_codec=audio_codec,
            video_codec=video_codec,
            resolution=resolution,
            dynamic_range=dynamic_range,
            audio_channels=audio_channels,
            audio_language=audio_language,
            no_subtitles=no_subtitles,
            aac51_only=aac51_only,
            aac51=aac51,
            has_metadata=has_metadata,
            no_dolby=no_dolby,
            sort=sort,
            order=order,
        )
        if located is not None:
            focus_file_id, focus_index = located
            effective_page = (focus_index // max(1, limit)) + 1

    rows, total = media_repo.list_files(
        q=q,
        folder=folder,
        audio_type=audio_type,
        audio_codec=audio_codec,
        video_codec=video_codec,
        resolution=resolution,
        dynamic_range=dynamic_range,
        audio_channels=audio_channels,
        audio_language=audio_language,
        no_subtitles=no_subtitles,
        aac51_only=aac51_only,
        aac51=aac51,
        has_metadata=has_metadata,
        no_dolby=no_dolby,
        needs_conversion=needs_conversion,
        playback_profile=playback_profile,
        sort=sort,
        order=order,
        page=effective_page,
        limit=limit,
    )
    folders = media_repo.list_folders(
        q=q,
        audio_type=audio_type,
        audio_codec=audio_codec,
        video_codec=video_codec,
        resolution=resolution,
        dynamic_range=dynamic_range,
        audio_channels=audio_channels,
        audio_language=audio_language,
        no_subtitles=no_subtitles,
        aac51_only=aac51_only,
        aac51=aac51,
        has_metadata=has_metadata,
        no_dolby=no_dolby,
        needs_conversion=needs_conversion,
        playback_profile=playback_profile,
    )
    audio_facets_raw = media_repo.list_audio_types(
        q=q,
        folder=folder,
        audio_codec=audio_codec,
        video_codec=video_codec,
        resolution=resolution,
        dynamic_range=dynamic_range,
        audio_channels=audio_channels,
        audio_language=audio_language,
        no_subtitles=no_subtitles,
        aac51_only=aac51_only,
        aac51=aac51,
        has_metadata=has_metadata,
        no_dolby=no_dolby,
        needs_conversion=needs_conversion,
        playback_profile=playback_profile,
    )
    workflow_counts = media_repo.get_workflow_facet_counts(
        q=q,
        folder=folder,
        audio_type=audio_type,
        audio_codec=audio_codec,
        video_codec=video_codec,
        resolution=resolution,
        dynamic_range=dynamic_range,
        audio_channels=audio_channels,
        audio_language=audio_language,
        no_subtitles=no_subtitles,
        playback_profile=playback_profile,
    )
    folder_counts = media_repo.get_folder_file_counts()
    return (
        rows,
        total,
        folders,
        audio_facets_raw,
        workflow_counts,
        folder_counts,
        effective_page,
        focus_file_id,
        focus_index,
    )


@router.get("", response_model=MediaFileListResponse)
async def list_files(
    request: Request,
    q: str | None = Query(default=None),
    folder: str | None = Query(default=None),
    focus_filepath: str | None = Query(default=None),
    audio_type: str | None = Query(default=None),
    audio_codec: str | None = Query(default=None),
    video_codec: str | None = Query(default=None),
    resolution: str | None = Query(default=None),
    dynamic_range: str | None = Query(default=None),
    audio_channels: str | None = Query(default=None),
    audio_language: str | None = Query(default=None),
    no_subtitles: bool = Query(default=False),
    aac51_only: bool = Query(default=False),
    aac51: bool = Query(default=False),
    has_metadata: bool = Query(default=False),
    no_dolby: bool = Query(default=False),
    needs_conversion: bool = Query(default=False),
    sort: str = Query(default=AppConstants.DEFAULT_SORT_FIELD),
    order: str = Query(default=AppConstants.DEFAULT_SORT_ORDER),
    page: int = Query(default=AppConstants.DEFAULT_PAGE, ge=AppConstants.DEFAULT_PAGE),
    limit: int = Query(
        default=AppConstants.DEFAULT_PAGE_LIMIT,
        ge=AppConstants.MIN_PAGE_LIMIT,
        le=AppConstants.MAX_PAGE_LIMIT,
    ),
) -> MediaFileListResponse:
    """List cached media files with search, filter chips, sorting, and pagination."""
    media_repo: MediaFileRepository = request.app.state.media_repo

    subfolders: list[FolderTreeEntry] = []
    other_files: list[OtherFileEntry] = []
    folder_exists = True
    reconcile_ms = 0.0
    pruned_count = 0
    probe_candidate_count = 0
    storage_dir = request.app.state.settings.storage_dir
    user_settings_service = getattr(request.app.state, "user_settings_service", None)
    current_user = getattr(request.state, "current_user", None)
    effective_uid = (
        int(current_user.id)
        if current_user is not None and not getattr(current_user, "is_anonymous", True)
        else None
    )
    show_media_only = AppConstants.DEFAULT_SHOW_MEDIA_FILES_ONLY
    visible_exts = parse_visible_extensions_set(
        AppConstants.DEFAULT_VISIBLE_MEDIA_EXTENSIONS
    )
    if user_settings_service is not None:
        eff_settings = await asyncio.to_thread(
            user_settings_service.get, user_id=effective_uid
        )
        show_media_only = bool(eff_settings.show_media_files_only)
        visible_exts = parse_visible_extensions_set(
            eff_settings.visible_media_extensions
        )

    has_folder_scope = bool(folder is not None and folder.strip())
    focus_path = normalize_storage_filepath(
        focus_filepath or "", storage_dir
    ) or None
    if has_folder_scope:
        assert folder is not None
        t_rec = time.perf_counter()
        folder_cache: FolderReconcileCache | None = getattr(
            request.app.state, "folder_reconcile_cache", None
        )
        if folder_cache is not None:
            reconcile = await folder_cache.get_or_reconcile(
                folder.strip(),
                storage_dir=storage_dir,
                media_repo=media_repo,
                check_grand_children=False,
                show_media_files_only=show_media_only,
                visible_extensions=visible_exts,
                reconcile_fn=reconcile_folder_snapshot,
            )
        else:
            reconcile = await asyncio.to_thread(
                reconcile_folder_snapshot,
                folder.strip(),
                storage_dir=storage_dir,
                media_repo=media_repo,
                check_grand_children=False,
                show_media_files_only=show_media_only,
                visible_extensions=visible_exts,
            )
        reconcile_ms = (time.perf_counter() - t_rec) * 1000.0
        folder_exists = reconcile.folder_exists
        pruned_count = reconcile.pruned_count
        probe_candidate_count = len(reconcile.probe_candidates)
        subfolders = [
            FolderTreeEntry(
                name=child.name,
                path=child.path,
                has_children=child.has_children,
            )
            for child in reconcile.subfolders
        ]
        q_filter = (q or "").strip().lower()
        other_files = [
            OtherFileEntry(
                name=entry.name,
                filepath=entry.rel_filepath,
                folder=entry.folder,
                size_bytes=entry.size_bytes,
                mtime=entry.mtime,
                ext=entry.ext,
                has_thumbnail_candidate=is_other_file_thumbnail_candidate(entry.ext),
            )
            for entry in reconcile.other_files
            if not q_filter
            or q_filter in entry.name.lower()
            or q_filter in entry.rel_filepath.lower()
        ]
        watcher: LibraryWatcher | None = getattr(
            request.app.state, "library_watcher", None
        )
        if watcher is not None and reconcile.probe_candidates:
            for rel_path in reconcile.probe_candidates:
                watcher.schedule_background_probe(rel_path)
    else:
        has_media_only_filters = any(
            (
                bool(audio_type and audio_type.strip()),
                bool(audio_codec and audio_codec.strip()),
                bool(video_codec and video_codec.strip()),
                bool(resolution and resolution.strip()),
                bool(dynamic_range and dynamic_range.strip()),
                bool(audio_channels and audio_channels.strip()),
                bool(audio_language and audio_language.strip()),
                bool(no_subtitles),
                bool(aac51_only or aac51),
                bool(has_metadata),
                bool(no_dolby),
                bool(needs_conversion),
            )
        )
        is_query_search = bool(q and q.strip())
        if not has_media_only_filters and (
            is_query_search or page == AppConstants.DEFAULT_PAGE
        ):
            raw_other_matches = await asyncio.to_thread(
                search_storage_other_files,
                storage_dir,
                query=q,
                show_media_files_only=show_media_only,
                visible_extensions=visible_exts,
            )
            other_files = [
                OtherFileEntry(
                    name=entry.name,
                    filepath=entry.rel_filepath,
                    folder=entry.folder,
                    size_bytes=entry.size_bytes,
                    mtime=entry.mtime,
                    ext=entry.ext,
                    has_thumbnail_candidate=is_other_file_thumbnail_candidate(entry.ext),
                )
                for entry in raw_other_matches
            ]

    user_settings_service = getattr(request.app.state, "user_settings_service", None)
    playback_profile = (
        await asyncio.to_thread(user_settings_service.get_playback_profile)
        if user_settings_service is not None
        else None
    )

    t_db = time.perf_counter()
    (
        rows,
        total,
        folders,
        audio_facets_raw,
        workflow_counts,
        folder_counts,
        effective_page,
        focus_file_id,
        focus_index,
    ) = await asyncio.to_thread(
        _load_library_queries,
        media_repo,
        q=q,
        folder=folder,
        focus_filepath=focus_path,
        audio_type=audio_type,
        audio_codec=audio_codec,
        video_codec=video_codec,
        resolution=resolution,
        dynamic_range=dynamic_range,
        audio_channels=audio_channels,
        audio_language=audio_language,
        no_subtitles=no_subtitles,
        aac51_only=aac51_only,
        aac51=aac51,
        has_metadata=has_metadata,
        no_dolby=no_dolby,
        needs_conversion=needs_conversion,
        playback_profile=playback_profile,
        sort=sort,
        order=order,
        page=page,
        limit=limit,
    )
    db_ms = (time.perf_counter() - t_db) * 1000.0
    total_ms = reconcile_ms + db_ms
    log_fn = (
        logger.warning
        if total_ms >= AppConstants.LOG_SLOW_FILES_QUERY_MS
        else logger.debug
    )
    log_fn(
        "Library query scope=%s reconcile_ms=%.1f db_ms=%.1f items=%d total=%d subfolders=%d pruned=%d candidates=%d",
        "folder" if has_folder_scope else "all",
        reconcile_ms,
        db_ms,
        len(rows),
        total,
        len(subfolders),
        pruned_count,
        probe_candidate_count,
    )
    audio_facets = [AudioTypeFacet(**entry) for entry in audio_facets_raw]
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return MediaFileListResponse(
        items=[
            _row_to_list_item(row, playback_profile=playback_profile)
            for row in rows
        ],
        total=total,
        page=effective_page,
        limit=limit,
        total_pages=total_pages,
        folders=folders,
        focus_file_id=focus_file_id,
        focus_index=focus_index,
        audio_types=[entry.label for entry in audio_facets],
        facets=LibraryFacets(
            aac51_only=workflow_counts["aac51_only"],
            has_metadata=workflow_counts["has_metadata"],
            no_dolby=workflow_counts["no_dolby"],
            needs_conversion=workflow_counts.get("needs_conversion", 0),
            audio_types=audio_facets,
        ),
        subfolders=subfolders,
        other_files=other_files,
        folder_counts=folder_counts,
        folder_exists=folder_exists,
    )


def _is_blocked_download_path(canonical_rel: str, name: str) -> bool:
    """Return True if any path segment is hidden or filename is a partial/internal temp file."""
    if any(part.startswith(".") for part in Path(canonical_rel).parts):
        return True
    lower = name.lower()
    if not lower or lower.startswith("."):
        return True
    if AppConstants.TEMP_MARKER in lower:
        return True
    suffix = Path(lower).suffix
    return suffix in AppConstants.IGNORED_PARTIAL_SUFFIXES


def _validate_download_path_sync(
    rel_filepath: str,
    *,
    storage_dir: Path,
    job_repo: JobRepository | None = None,
    check_active_job: bool = False,
) -> tuple[Path, os.stat_result]:
    """Resolve and validate a downloadable regular file strictly inside `storage_dir`."""
    try:
        abs_path = safe_resolve_path(rel_filepath, storage_dir)
    except PathSafetyError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    canonical_rel = to_relative_storage_path(abs_path, storage_dir)
    if _is_blocked_download_path(canonical_rel, abs_path.name):
        raise HTTPException(
            status_code=AppConstants.HTTP_FORBIDDEN,
            detail="Temporary or hidden files cannot be downloaded.",
        )

    if check_active_job and job_repo is not None:
        active_job = job_repo.get_active_job_for_filepath(canonical_rel)
        if active_job is not None:
            raise HTTPException(
                status_code=AppConstants.HTTP_CONFLICT,
                detail=(
                    "File is currently being processed by an active job — "
                    "wait until it finishes before downloading."
                ),
            )

    try:
        st = abs_path.stat()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail="File not found on disk.",
        ) from exc
    except OSError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail="File is not accessible on disk.",
        ) from exc

    if stat.S_ISDIR(st.st_mode):
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail="Directories cannot be downloaded directly.",
        )
    if not stat.S_ISREG(st.st_mode):
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail="Only regular files can be downloaded.",
        )
    return abs_path, st


def _build_download_file_response(
    abs_path: Path,
    stat_result: os.stat_result,
) -> FileResponse:
    """Build a range-capable, proxy-friendly attachment FileResponse with RFC 5987 filename."""
    return FileResponse(
        path=abs_path,
        stat_result=stat_result,
        filename=abs_path.name,
        content_disposition_type="attachment",
        headers={
            AppConstants.DOWNLOAD_ACCEL_BUFFERING_HEADER: AppConstants.DOWNLOAD_ACCEL_BUFFERING_VALUE,
            "Cache-Control": AppConstants.DOWNLOAD_CACHE_CONTROL_HEADER,
        },
    )


@router.api_route("/other/download", methods=["GET", "HEAD"])
async def download_other_file(
    request: Request,
    filepath: str = Query(..., min_length=1),
) -> FileResponse:
    """Stream a non-indexed file as an attachment with HTTP Range support and proxy buffering disabled."""
    abs_path, st = await asyncio.to_thread(
        _validate_download_path_sync,
        filepath,
        storage_dir=request.app.state.settings.storage_dir,
        job_repo=getattr(request.app.state, "job_repo", None),
        check_active_job=True,
    )
    return _build_download_file_response(abs_path, st)


@router.get("/other/thumbnail")
async def get_other_file_thumbnail(
    request: Request,
    filepath: str = Query(..., min_length=1),
) -> Response:
    """Serve cached or lazily extracted album/cover art for non-indexed files in Folder View."""
    try:
        result = await get_or_extract_other_file_thumbnail(
            filepath,
            storage_dir=request.app.state.settings.storage_dir,
            data_dir=request.app.state.settings.data_dir,
        )
    except PathSafetyError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    if result is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail="No album art or thumbnail available",
        )
    image_bytes, media_type = result
    return Response(
        content=image_bytes,
        media_type=media_type,
        headers={
            "Cache-Control": AppConstants.THUMBNAIL_CACHE_CONTROL_HEADER,
        },
    )


@router.get("/{file_id}", response_model=MediaFileDetailResponse)
async def get_file_detail(request: Request, file_id: int) -> MediaFileDetailResponse:
    """Return full parsed tracks and container metadata for the file editor."""
    media_repo: MediaFileRepository = request.app.state.media_repo
    row = await asyncio.to_thread(media_repo.get_by_id, file_id)
    if row is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Media file {file_id} not found",
        )
    raw_payload = await _enrich_raw_payload_tags(request, row)
    return _row_to_detail(row, raw_payload)


@router.api_route("/{file_id}/download", methods=["GET", "HEAD"])
async def download_media_file(request: Request, file_id: int) -> FileResponse:
    """Stream an indexed media file as an attachment with HTTP Range & active-job conflict guard."""
    media_repo: MediaFileRepository = request.app.state.media_repo
    row = await asyncio.to_thread(media_repo.get_by_id, file_id)
    if row is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Media file {file_id} not found",
        )
    if row.get("scan_status") == AppConstants.FILE_SCAN_STATUS_SCANNING:
        raise HTTPException(
            status_code=AppConstants.HTTP_CONFLICT,
            detail="File is currently being indexed — try downloading again in a moment.",
        )
    abs_path, st = await asyncio.to_thread(
        _validate_download_path_sync,
        str(row["filepath"]),
        storage_dir=request.app.state.settings.storage_dir,
        job_repo=getattr(request.app.state, "job_repo", None),
        check_active_job=True,
    )
    return _build_download_file_response(abs_path, st)


@router.get("/{file_id}/thumbnail")
async def get_file_thumbnail(request: Request, file_id: int) -> Response:
    """Serve cached or lazily extracted embedded container cover art with immutable HTTP caching."""
    media_repo: MediaFileRepository = request.app.state.media_repo
    row = await asyncio.to_thread(media_repo.get_by_id, file_id)
    if row is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Media file {file_id} not found",
        )
    result = await get_or_extract_thumbnail(
        row,
        storage_dir=request.app.state.settings.storage_dir,
        data_dir=request.app.state.settings.data_dir,
    )
    if result is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail="No embedded container cover art available",
        )
    image_bytes, media_type = result
    return Response(
        content=image_bytes,
        media_type=media_type,
        headers={
            "Cache-Control": AppConstants.THUMBNAIL_CACHE_CONTROL_HEADER,
        },
    )


@router.get("/{file_id}/attachments/{att_id}/preview")
async def preview_embedded_attachment(
    request: Request,
    file_id: int,
    att_id: int,
) -> Response:
    """Read-only preview for one embedded image attachment (zero persistent disk cache)."""
    media_repo: MediaFileRepository = request.app.state.media_repo
    row = await asyncio.to_thread(media_repo.get_by_id, file_id)
    if row is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Media file {file_id} not found",
        )

    rel_filepath = str(row["filepath"])
    job_repo = getattr(request.app.state, "job_repo", None)
    if job_repo is not None:
        conflict = await asyncio.to_thread(
            find_conflicting_media_replace_job,
            job_repo,
            rel_filepath,
        )
        if conflict is not None:
            raise HTTPException(
                status_code=AppConstants.HTTP_CONFLICT,
                detail=f"Cannot preview attachment while replace job {conflict['id']} is active.",
            )

    raw_json_str = str(row.get("raw_json") or "{}")
    try:
        parsed_raw = json.loads(raw_json_str) if raw_json_str else {}
    except json.JSONDecodeError:
        parsed_raw = {}
    attachments = extract_attachments_from_probe(
        parsed_raw if isinstance(parsed_raw, dict) else {}
    )
    target_att = next((a for a in attachments if a.id == att_id), None)
    if target_att is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Attachment #{att_id} not found in {row['filename']}",
        )
    if not is_image_attachment(target_att):
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail=f"Attachment #{att_id} ({target_att.content_type}) is not an image attachment.",
        )

    try:
        abs_media_path = safe_resolve_path(
            rel_filepath, request.app.state.settings.storage_dir
        )
    except PathSafetyError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    extracted = await extract_attachment_preview_bytes(abs_media_path, att_id)
    if extracted is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Unable to extract image preview for attachment #{att_id}",
        )
    img_bytes, media_type = extracted
    return Response(
        content=img_bytes,
        media_type=media_type,
        headers={
            "Cache-Control": AppConstants.ATTACHMENT_PREVIEW_CACHE_CONTROL,
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/{file_id}/info", response_model=MediaFileInfoResponse)
async def get_file_info(request: Request, file_id: int) -> MediaFileInfoResponse:
    """Return comprehensive MediaInfo-style container, track, and attachment metadata."""
    media_repo: MediaFileRepository = request.app.state.media_repo
    user_settings_service = getattr(request.app.state, "user_settings_service", None)
    row = await asyncio.to_thread(media_repo.get_by_id, file_id)
    if row is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Media file {file_id} not found",
        )
    raw_payload = await _enrich_raw_payload_tags(request, row, include_deep=True)
    playback_profile = (
        await asyncio.to_thread(user_settings_service.get_playback_profile)
        if user_settings_service is not None
        else None
    )
    info = extract_media_file_info(row, raw_payload)
    sidecars: list[SidecarSubtitleInfo] = []
    try:
        storage_dir = request.app.state.settings.storage_dir
        abs_path = safe_resolve_path(str(row["filepath"]), storage_dir)
        raw_sidecars = await asyncio.to_thread(
            discover_sidecar_subtitles_sync, abs_path, storage_dir
        )
        sidecars = [SidecarSubtitleInfo(**item) for item in raw_sidecars]
    except Exception:
        sidecars = []
    if sidecars:
        info = info.model_copy(update={"sidecar_subtitles": sidecars})
    return apply_file_diagnostics(info, playback_profile)


@router.post("/{file_id}/rescan", response_model=MediaFileDetailResponse)
async def rescan_single_file(request: Request, file_id: int) -> MediaFileDetailResponse:
    """Re-probe one media file on disk and return its updated metadata."""
    media_repo: MediaFileRepository = request.app.state.media_repo
    scanner: LibraryScanner = request.app.state.scanner

    existing = await asyncio.to_thread(media_repo.get_by_id, file_id)
    if existing is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Media file {file_id} not found",
        )

    try:
        refreshed = await scanner.probe_single_file(str(existing["filepath"]))
    except PathSafetyError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except ProbeError as exc:
        await asyncio.to_thread(
            media_repo.mark_scan_error,
            filepath=str(existing["filepath"]),
            folder=str(existing["folder"]),
            filename=str(existing["filename"]),
            size_bytes=int(existing["size_bytes"]),
            mtime=float(existing["mtime"]),
        )
        folder_cache: FolderReconcileCache | None = getattr(
            request.app.state, "folder_reconcile_cache", None
        )
        if folder_cache is not None:
            folder_cache.invalidate_for_filepath(str(existing["filepath"]))
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    if refreshed is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail="File no longer exists on disk and was removed from library",
        )

    return _row_to_detail(refreshed)
