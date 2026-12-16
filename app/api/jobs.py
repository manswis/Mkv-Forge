"""Job queue management and real-time SSE progress API endpoints."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

from app.config import AppConstants
from app.db.repositories import (
    JobRepository,
    MediaFileRepository,
    decode_warnings_json,
)
from app.models.schemas import (
    JobCommandPreviewResponse,
    JobCreateRequest,
    JobHistoryDeleteResponse,
    JobItemResponse,
    JobListResponse,
)
from app.services.command_preview import build_job_command_preview
from app.services.job_summary import summarize_job_changes
from app.services.job_worker import (
    DuplicateJobError,
    JobNotCancellableError,
    JobWorker,
)
from app.services.preflight import (
    InvalidAudioConversionError,
    validate_audio_conversion_pair,
)
from app.services.probe_parser import parse_mkvmerge_json
from app.services.processing_policy import resolve_processing_policy
from app.services.subtitle_service import (
    is_convertible_external_subtitle,
    is_text_subtitle_kind,
)
from app.services.sse_broker import JobSSEBroker
from app.services.upload_service import (
    UploadNotFoundError,
    UploadService,
    UploadTooLargeError,
    UploadValidationError,
)
from app.utils.job_lanes import normalize_job_lane
from app.utils.paths import (
    PathSafetyError,
    ensure_save_as_target_available,
    normalize_storage_filepath,
    safe_resolve_path,
)

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _row_to_job_item(
    row: dict[str, Any],
    *,
    storage_root: Path | None = None,
) -> JobItemResponse:
    """Convert a SQLite jobs row into a JobItemResponse schema with change summary."""
    filepath = str(row["filepath"])
    output_filepath = row.get("output_filepath")
    if storage_root is not None:
        filepath = normalize_storage_filepath(filepath, storage_root)
        if output_filepath:
            output_filepath = normalize_storage_filepath(
                str(output_filepath), storage_root
            )
    status = str(row["status"])
    warnings = decode_warnings_json(row.get("warnings_json"))
    output_mode, changes = summarize_job_changes(
        row.get("config_json"),
        filepath=filepath,
        output_filepath=str(output_filepath) if output_filepath else None,
        status=status,
        warnings=warnings,
    )
    return JobItemResponse(
        id=str(row["id"]),
        filepath=filepath,
        output_filepath=output_filepath,
        output_mode=output_mode,
        status=status,
        stage=row.get("stage"),
        progress=int(row.get("progress") or 0),
        changes=changes,
        warnings=warnings,
        error_message=row.get("error_message"),
        created_at=str(row["created_at"]),
        completed_at=row.get("completed_at"),
        created_by_name=str(
            row.get("created_by_name") or AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME
        ),
        batch_id=str(row["batch_id"]) if row.get("batch_id") else None,
        lane=normalize_job_lane(row.get("lane")),
    )


@router.post(
    "",
    response_model=JobItemResponse,
    status_code=AppConstants.HTTP_ACCEPTED,
)
async def create_job(
    request: Request,
    payload: JobCreateRequest,
) -> JSONResponse:
    """Validate target file, guard against duplicates (409), and enqueue a job."""
    media_repo: MediaFileRepository = request.app.state.media_repo
    job_worker: JobWorker = request.app.state.job_worker

    target_filepath: str
    media_row: dict[str, Any] | None = None
    if payload.file_id is not None:
        media_row = await asyncio.to_thread(media_repo.get_by_id, payload.file_id)
        if media_row is None:
            raise HTTPException(
                status_code=AppConstants.HTTP_NOT_FOUND,
                detail=f"Media file {payload.file_id} not found",
            )
        target_filepath = str(media_row["filepath"])
    else:
        assert payload.filepath is not None
        target_filepath = normalize_storage_filepath(
            payload.filepath, request.app.state.settings.storage_dir
        )
        media_row = await asyncio.to_thread(
            media_repo.get_by_filepath, target_filepath
        )

    if (
        media_row is not None
        and str(media_row.get("scan_status") or AppConstants.FILE_SCAN_STATUS_READY)
        == AppConstants.FILE_SCAN_STATUS_SCANNING
    ):
        raise HTTPException(
            status_code=AppConstants.HTTP_CONFLICT,
            detail=f"Cannot process {media_row['filename']} while metadata scan is still in progress.",
        )

    if payload.config.audio_conversion.enabled:
        try:
            validate_audio_conversion_pair(
                payload.config.audio_conversion.source_codec,
                payload.config.audio_conversion.target_codec,
                source_channels=payload.config.audio_conversion.source_channels,
                target_channels=payload.config.audio_conversion.target_channels,
            )
        except InvalidAudioConversionError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    if payload.config.external_tracks:
        upload_service: UploadService = request.app.state.upload_service
        try:
            resolved_ext = await asyncio.to_thread(
                upload_service.resolve_external_tracks,
                payload.config.external_tracks,
            )
        except UploadValidationError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        except UploadNotFoundError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_NOT_FOUND,
                detail=str(exc),
            ) from exc
        for ext_cfg, ext_path in resolved_ext:
            if ext_cfg.convert_to_srt and not is_convertible_external_subtitle(ext_path):
                raise HTTPException(
                    status_code=AppConstants.HTTP_BAD_REQUEST,
                    detail=(
                        f"External subtitle {ext_path.name!r} cannot be converted to .srt "
                        "(only .ass, .ssa, and .vtt are eligible)."
                    ),
                )

    if payload.config.container.add_attachments:
        upload_service = request.app.state.upload_service
        try:
            await asyncio.to_thread(
                upload_service.resolve_add_attachments,
                payload.config.container.add_attachments,
            )
        except UploadTooLargeError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_PAYLOAD_TOO_LARGE,
                detail=str(exc),
            ) from exc
        except UploadValidationError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        except UploadNotFoundError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_NOT_FOUND,
                detail=str(exc),
            ) from exc

    embedded_sub_convs = [
        track
        for track in payload.config.tracks
        if track.enabled and track.convert_to_srt
    ]
    if embedded_sub_convs and media_row is not None:
        raw_json_str = str(media_row.get("raw_json") or "{}")
        try:
            parsed_raw = json.loads(raw_json_str) if raw_json_str else {}
        except json.JSONDecodeError:
            parsed_raw = {}
        probe = parse_mkvmerge_json(parsed_raw if isinstance(parsed_raw, dict) else {})
        tracks_by_id = {t.id: t for t in probe.tracks}
        for track_cfg in embedded_sub_convs:
            probed = tracks_by_id.get(track_cfg.id)
            if probed is None or probed.type != "subtitles":
                raise HTTPException(
                    status_code=AppConstants.HTTP_BAD_REQUEST,
                    detail=f"Subtitle track #{track_cfg.id} was not found in {media_row['filename']}.",
                )
            if not is_text_subtitle_kind(probed.subtitle_format_kind):
                raise HTTPException(
                    status_code=AppConstants.HTTP_BAD_REQUEST,
                    detail=(
                        f"Subtitle track #{track_cfg.id} ({probed.codec}) is a bitmap/image "
                        "subtitle and requires OCR; cannot convert to .srt."
                    ),
                )

    if payload.config.output_mode == AppConstants.OUTPUT_MODE_SAVE_AS:
        settings = request.app.state.settings
        try:
            resolved_source = safe_resolve_path(target_filepath, settings.storage_dir)
            assert payload.config.output_path is not None
            ensure_save_as_target_available(
                payload.config.output_path,
                settings.storage_dir,
                source_path=resolved_source,
            )
        except PathSafetyError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        except FileExistsError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_CONFLICT,
                detail=str(exc),
            ) from exc

    current_user = getattr(request.state, "current_user", None)
    created_by_user_id = (
        int(current_user.id)
        if current_user is not None and not getattr(current_user, "is_anonymous", True)
        else None
    )
    created_by_name = (
        str(current_user.display_name)
        if current_user is not None and getattr(current_user, "display_name", "")
        else AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME
    )

    try:
        job_row = await job_worker.enqueue_job(
            filepath=target_filepath,
            config=payload.config,
            created_by_user_id=created_by_user_id,
            created_by_name=created_by_name,
        )
    except PathSafetyError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except DuplicateJobError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_CONFLICT,
            detail=str(exc),
        ) from exc

    return JSONResponse(
        status_code=AppConstants.HTTP_ACCEPTED,
        content=_row_to_job_item(
            job_row, storage_root=request.app.state.settings.storage_dir
        ).model_dump(),
    )


@router.post("/preview-command", response_model=JobCommandPreviewResponse)
async def preview_job_command(
    request: Request,
    payload: JobCreateRequest,
) -> JobCommandPreviewResponse:
    """Return exact read-only CLI command(s) for `payload` without queueing or writing to disk."""
    media_repo: MediaFileRepository = request.app.state.media_repo
    settings = request.app.state.settings
    upload_service: UploadService = request.app.state.upload_service

    media_row = None
    if payload.file_id is not None:
        media_row = await asyncio.to_thread(media_repo.get_by_id, payload.file_id)
        if media_row is None:
            raise HTTPException(
                status_code=AppConstants.HTTP_NOT_FOUND,
                detail=f"Media file {payload.file_id} not found",
            )
        target_filepath = str(media_row["filepath"])
    else:
        assert payload.filepath is not None
        target_filepath = normalize_storage_filepath(
            payload.filepath, settings.storage_dir
        )
        media_row = await asyncio.to_thread(media_repo.get_by_filepath, target_filepath)

    try:
        source_path = safe_resolve_path(target_filepath, settings.storage_dir)
    except PathSafetyError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if payload.config.audio_conversion.enabled:
        try:
            validate_audio_conversion_pair(
                payload.config.audio_conversion.source_codec,
                payload.config.audio_conversion.target_codec,
                source_channels=payload.config.audio_conversion.source_channels,
                target_channels=payload.config.audio_conversion.target_channels,
            )
        except InvalidAudioConversionError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    resolved_ext = []
    if payload.config.external_tracks:
        try:
            resolved_ext = await asyncio.to_thread(
                upload_service.resolve_external_tracks,
                payload.config.external_tracks,
            )
        except UploadValidationError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_BAD_REQUEST, detail=str(exc)
            ) from exc
        except UploadNotFoundError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_NOT_FOUND, detail=str(exc)
            ) from exc

    resolved_atts = []
    if payload.config.container.add_attachments:
        try:
            resolved_atts = await asyncio.to_thread(
                upload_service.resolve_add_attachments,
                payload.config.container.add_attachments,
            )
        except UploadTooLargeError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_PAYLOAD_TOO_LARGE, detail=str(exc)
            ) from exc
        except UploadValidationError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_BAD_REQUEST, detail=str(exc)
            ) from exc
        except UploadNotFoundError as exc:
            raise HTTPException(
                status_code=AppConstants.HTTP_NOT_FOUND, detail=str(exc)
            ) from exc

    source_tracks = None
    source_attachments = None
    if media_row is not None and media_row.get("raw_json"):
        try:
            probe = parse_mkvmerge_json(json.loads(str(media_row["raw_json"])))
            source_tracks = probe.tracks
            source_attachments = list(probe.attachments)
        except Exception:
            source_tracks = None
            source_attachments = None

    user_settings_service = getattr(request.app.state, "user_settings_service", None)
    scratch_dir = None
    ffmpeg_threads = None
    if user_settings_service is not None:
        eff_settings = await asyncio.to_thread(user_settings_service.get, user_id=None)
        policy = resolve_processing_policy(eff_settings, settings=settings)
        scratch_dir = policy.scratch_dir
        ffmpeg_threads = policy.ffmpeg_threads

    try:
        return build_job_command_preview(
            source_path,
            payload.config,
            source_tracks=source_tracks,
            source_attachments=source_attachments,
            resolved_external_tracks=resolved_ext,
            resolved_add_attachments=resolved_atts,
            storage_root=settings.storage_dir,
            scratch_dir=scratch_dir,
            ffmpeg_threads=ffmpeg_threads,
        )
    except (PathSafetyError, ValueError) as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("", response_model=JobListResponse)
async def list_jobs(request: Request) -> JobListResponse:
    """Return active jobs (across both lanes), queued jobs, and recent job history."""
    job_repo: JobRepository = request.app.state.job_repo

    active_rows = await asyncio.to_thread(job_repo.list_active)
    queued_rows = await asyncio.to_thread(job_repo.list_queued)
    history_rows = await asyncio.to_thread(
        job_repo.list_history, AppConstants.JOB_HISTORY_LIMIT
    )

    storage_root = request.app.state.settings.storage_dir
    active_items = [
        _row_to_job_item(row, storage_root=storage_root) for row in active_rows
    ]
    return JobListResponse(
        active=active_items[0] if active_items else None,
        active_jobs=active_items,
        queued=[
            _row_to_job_item(row, storage_root=storage_root) for row in queued_rows
        ],
        history=[
            _row_to_job_item(row, storage_root=storage_root) for row in history_rows
        ],
    )


@router.delete("/history", response_model=JobHistoryDeleteResponse)
async def clear_job_history(request: Request) -> JobHistoryDeleteResponse:
    """Remove all terminal (`completed`, `failed`, `cancelled`) jobs from history."""
    job_repo: JobRepository = request.app.state.job_repo
    deleted_count = await asyncio.to_thread(job_repo.clear_history)
    return JobHistoryDeleteResponse(deleted=deleted_count)


@router.delete("/history/{job_id}", response_model=JobHistoryDeleteResponse)
async def delete_job_history_item(
    request: Request, job_id: str
) -> JobHistoryDeleteResponse:
    """Remove one terminal job entry from history (refuses active/queued jobs)."""
    job_repo: JobRepository = request.app.state.job_repo
    existing = await asyncio.to_thread(job_repo.get_by_id, job_id)
    if existing is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )
    deleted = await asyncio.to_thread(job_repo.delete_history_item, job_id)
    if not deleted:
        raise HTTPException(
            status_code=AppConstants.HTTP_CONFLICT,
            detail=f"Job {job_id} is active or queued; cancel it before removing from history",
        )
    return JobHistoryDeleteResponse(deleted=1, id=job_id)


@router.delete("/{job_id}", response_model=JobItemResponse)
async def cancel_job(request: Request, job_id: str) -> JobItemResponse:
    """Cancel a queued or running job and clean up subprocesses/temp files."""
    job_worker: JobWorker = request.app.state.job_worker

    try:
        updated = await job_worker.cancel_job(job_id)
    except JobNotCancellableError as exc:
        raise HTTPException(
            status_code=AppConstants.HTTP_CONFLICT,
            detail=str(exc),
        ) from exc

    if updated is None:
        raise HTTPException(
            status_code=AppConstants.HTTP_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    return _row_to_job_item(
        updated, storage_root=request.app.state.settings.storage_dir
    )


@router.get("/stream")
async def stream_job_progress(request: Request) -> EventSourceResponse:
    """Stream live job progress and CLI logs over keepalive-protected SSE."""
    broker: JobSSEBroker = request.app.state.job_broker

    async def _event_generator() -> AsyncIterator[dict[str, str]]:
        async for event in broker.subscribe():
            if await request.is_disconnected():
                break
            yield {
                "event": AppConstants.SSE_JOB_EVENT_NAME,
                "data": event.model_dump_json(),
            }

    return EventSourceResponse(
        _event_generator(),
        ping=AppConstants.SSE_PING_INTERVAL_SEC,
        headers={
            AppConstants.SSE_ACCEL_BUFFERING_HEADER: AppConstants.SSE_ACCEL_BUFFERING_VALUE,
        },
    )
