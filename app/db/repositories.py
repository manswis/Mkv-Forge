"""SQLite repository layer for app_state, media_files, and jobs."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable

from app.config import AppConstants
from app.db.connection import DatabaseManager
from app.services.playback_profile import (
    PlaybackProfileSpec,
    evaluate_file_needs_conversion,
)
from app.services.thumbnail_service import has_image_attachment_in_raw_json
from app.utils.job_lanes import normalize_job_lane


def utc_now_iso() -> str:
    """Return current UTC timestamp formatted as ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def _escape_like(term: str) -> str:
    """Escape SQL LIKE wildcards so user search terms match literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@dataclass(frozen=True, slots=True)
class MediaFileUpsert:
    """Payload for inserting or updating a scanned media file row."""

    filepath: str
    folder: str
    filename: str
    size_bytes: int
    mtime: float
    duration_us: int
    resolution: str | None
    video_codec: str | None
    audio_summary_json: str
    subtitle_count: int
    container_title: str
    has_global_tags: bool
    has_aac_51: bool
    has_ac3_eac3: bool
    raw_json: str
    scanned_at: str
    video_dynamic_range: str | None = None
    video_dv_profile: str | None = None
    scan_status: str = AppConstants.FILE_SCAN_STATUS_READY
    has_cover_art: bool | None = None


class AppStateRepository:
    """Key-value state storage for scanner timestamps and app metadata."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get(self, key: str) -> str | None:
        """Fetch a single state value by key."""
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT value FROM app_state WHERE key = ?",
                (key,),
            ).fetchone()
        return None if row is None else row["value"]

    def set(self, key: str, value: str | None) -> None:
        """Upsert a state key with the current UTC timestamp."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO app_state (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                """,
                (key, value, now),
            )

    def get_all(self) -> dict[str, str | None]:
        """Return all persisted key-value pairs."""
        with self._db.connect() as conn:
            rows = conn.execute("SELECT key, value FROM app_state").fetchall()
        return {row["key"]: row["value"] for row in rows}


class MediaFileRepository:
    """CRUD and filtered query operations for cached media_files rows."""

    _LIST_COLUMNS: str = """
        id, filepath, folder, filename, size_bytes, mtime, duration_us,
        resolution, video_codec, video_dynamic_range, video_dv_profile, audio_summary_json, subtitle_count,
        container_title, has_global_tags, has_aac_51, has_ac3_eac3, has_cover_art, scan_status,
        verify_status, verify_mode, verify_error_count, verified_at, scanned_at
    """

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def upsert(self, record: MediaFileUpsert) -> int:
        """Insert or update a media file record by unique filepath and return row ID."""
        scan_status = (
            record.scan_status
            if record.scan_status in AppConstants.ALLOWED_FILE_SCAN_STATUSES
            else AppConstants.FILE_SCAN_STATUS_READY
        )
        has_cover = (
            bool(record.has_cover_art)
            if record.has_cover_art is not None
            else has_image_attachment_in_raw_json(record.raw_json)
        )
        tol = AppConstants.MTIME_TOLERANCE_SEC
        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO media_files (
                    filepath, folder, filename, size_bytes, mtime, duration_us,
                    resolution, video_codec, video_dynamic_range, video_dv_profile, audio_summary_json,
                    subtitle_count, container_title, has_global_tags, has_aac_51,
                    has_ac3_eac3, has_cover_art, scan_status, raw_json, scanned_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(filepath) DO UPDATE SET
                    folder = excluded.folder,
                    filename = excluded.filename,
                    size_bytes = excluded.size_bytes,
                    mtime = excluded.mtime,
                    duration_us = excluded.duration_us,
                    resolution = excluded.resolution,
                    video_codec = excluded.video_codec,
                    video_dynamic_range = excluded.video_dynamic_range,
                    video_dv_profile = excluded.video_dv_profile,
                    audio_summary_json = excluded.audio_summary_json,
                    subtitle_count = excluded.subtitle_count,
                    container_title = excluded.container_title,
                    has_global_tags = excluded.has_global_tags,
                    has_aac_51 = excluded.has_aac_51,
                    has_ac3_eac3 = excluded.has_ac3_eac3,
                    has_cover_art = excluded.has_cover_art,
                    scan_status = excluded.scan_status,
                    verify_status = CASE
                        WHEN ABS(media_files.mtime - excluded.mtime) <= ?
                             AND media_files.size_bytes = excluded.size_bytes
                        THEN media_files.verify_status
                        ELSE NULL
                    END,
                    verify_mode = CASE
                        WHEN ABS(media_files.mtime - excluded.mtime) <= ?
                             AND media_files.size_bytes = excluded.size_bytes
                        THEN media_files.verify_mode
                        ELSE NULL
                    END,
                    verify_error_count = CASE
                        WHEN ABS(media_files.mtime - excluded.mtime) <= ?
                             AND media_files.size_bytes = excluded.size_bytes
                        THEN media_files.verify_error_count
                        ELSE NULL
                    END,
                    verified_at = CASE
                        WHEN ABS(media_files.mtime - excluded.mtime) <= ?
                             AND media_files.size_bytes = excluded.size_bytes
                        THEN media_files.verified_at
                        ELSE NULL
                    END,
                    raw_json = excluded.raw_json,
                    scanned_at = excluded.scanned_at
                """,
                (
                    record.filepath,
                    record.folder,
                    record.filename,
                    record.size_bytes,
                    record.mtime,
                    record.duration_us,
                    record.resolution,
                    record.video_codec,
                    record.video_dynamic_range,
                    record.video_dv_profile,
                    record.audio_summary_json,
                    record.subtitle_count,
                    record.container_title,
                    int(record.has_global_tags),
                    int(record.has_aac_51),
                    int(record.has_ac3_eac3),
                    int(has_cover),
                    scan_status,
                    record.raw_json,
                    record.scanned_at,
                    tol,
                    tol,
                    tol,
                    tol,
                ),
            )
            row = conn.execute(
                "SELECT id FROM media_files WHERE filepath = ?",
                (record.filepath,),
            ).fetchone()
        assert row is not None
        return int(row["id"])

    def upsert_scanning_placeholder(
        self,
        *,
        filepath: str,
        folder: str,
        filename: str,
        size_bytes: int,
        mtime: float,
    ) -> tuple[int, bool]:
        """Insert a `scan_status='scanning'` placeholder if `filepath` does not exist yet.

        Returns `(file_id, inserted_new)`. Never overwrites an already-probed `'ready'` row.
        """
        now = utc_now_iso()
        with self._db.connect() as conn:
            existing = conn.execute(
                "SELECT id, scan_status FROM media_files WHERE filepath = ?",
                (filepath,),
            ).fetchone()
            if existing is not None:
                return int(existing["id"]), False

            conn.execute(
                """
                INSERT INTO media_files (
                    filepath, folder, filename, size_bytes, mtime, duration_us,
                    resolution, video_codec, video_dynamic_range, audio_summary_json,
                    subtitle_count, container_title, has_global_tags, has_aac_51,
                    has_ac3_eac3, scan_status, raw_json, scanned_at
                )
                VALUES (?, ?, ?, ?, ?, 0, NULL, NULL, NULL, '[]', 0, '', 0, 0, 0, ?, '{}', ?)
                """,
                (
                    filepath,
                    folder,
                    filename,
                    max(0, int(size_bytes)),
                    float(mtime),
                    AppConstants.FILE_SCAN_STATUS_SCANNING,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT id FROM media_files WHERE filepath = ?",
                (filepath,),
            ).fetchone()
        assert row is not None
        return int(row["id"]), True

    def mark_scan_error(
        self,
        *,
        filepath: str,
        folder: str,
        filename: str,
        size_bytes: int,
        mtime: float,
    ) -> int:
        """Mark a file row as `scan_status='error'` (upserting if absent) so it never stalls."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO media_files (
                    filepath, folder, filename, size_bytes, mtime, duration_us,
                    resolution, video_codec, video_dynamic_range, audio_summary_json,
                    subtitle_count, container_title, has_global_tags, has_aac_51,
                    has_ac3_eac3, scan_status, raw_json, scanned_at
                )
                VALUES (?, ?, ?, ?, ?, 0, NULL, NULL, NULL, '[]', 0, '', 0, 0, 0, ?, '{}', ?)
                ON CONFLICT(filepath) DO UPDATE SET
                    size_bytes = excluded.size_bytes,
                    mtime = excluded.mtime,
                    scan_status = excluded.scan_status,
                    scanned_at = excluded.scanned_at
                """,
                (
                    filepath,
                    folder,
                    filename,
                    max(0, int(size_bytes)),
                    float(mtime),
                    AppConstants.FILE_SCAN_STATUS_ERROR,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT id FROM media_files WHERE filepath = ?",
                (filepath,),
            ).fetchone()
        assert row is not None
        return int(row["id"])

    def get_by_id(self, file_id: int) -> dict[str, Any] | None:
        """Return full media_files row including raw_json by primary key."""
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM media_files WHERE id = ?",
                (file_id,),
            ).fetchone()
        return None if row is None else dict(row)

    def list_by_ids(self, file_ids: Iterable[int]) -> list[dict[str, Any]]:
        """Return full media_files rows (with raw_json) for `file_ids` preserving input order."""
        ordered_ids = list(dict.fromkeys(int(fid) for fid in file_ids))
        if not ordered_ids:
            return []
        placeholders = ", ".join("?" for _ in ordered_ids)
        with self._db.connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM media_files WHERE id IN ({placeholders})",
                ordered_ids,
            ).fetchall()
        by_id = {int(row["id"]): dict(row) for row in rows}
        return [by_id[fid] for fid in ordered_ids if fid in by_id]

    def list_by_folder_scope(
        self,
        display_folder: str,
        *,
        include_subfolders: bool = False,
        limit: int = AppConstants.BATCH_MAX_FILES_PER_REQUEST,
    ) -> list[dict[str, Any]]:
        """Return full media_files rows inside `display_folder` sorted by filename."""
        norm = f"/{display_folder.strip('/')}" if display_folder.strip("/") else "/"
        safe_limit = max(1, min(AppConstants.BATCH_MAX_FILES_PER_REQUEST, int(limit)))
        with self._db.connect() as conn:
            if not include_subfolders:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM media_files
                    WHERE folder = ?
                    ORDER BY filename COLLATE NOCASE ASC, id ASC
                    LIMIT ?
                    """,
                    (norm, safe_limit),
                ).fetchall()
            elif norm == "/":
                rows = conn.execute(
                    """
                    SELECT *
                    FROM media_files
                    ORDER BY folder COLLATE NOCASE ASC, filename COLLATE NOCASE ASC, id ASC
                    LIMIT ?
                    """,
                    (safe_limit,),
                ).fetchall()
            else:
                prefix_pattern = f"{_escape_like(norm)}/%"
                rows = conn.execute(
                    """
                    SELECT *
                    FROM media_files
                    WHERE folder = ? OR folder LIKE ? ESCAPE '\\'
                    ORDER BY folder COLLATE NOCASE ASC, filename COLLATE NOCASE ASC, id ASC
                    LIMIT ?
                    """,
                    (norm, prefix_pattern, safe_limit),
                ).fetchall()
        return [dict(row) for row in rows]

    def get_by_filepath(self, filepath: str) -> dict[str, Any] | None:
        """Return full media_files row including raw_json by unique filepath."""
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM media_files WHERE filepath = ?",
                (filepath,),
            ).fetchone()
        return None if row is None else dict(row)

    def get_scan_index(self) -> dict[str, tuple[float, int, str]]:
        """Return lightweight {filepath: (mtime, size_bytes, scan_status)} index for incremental scans."""
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT filepath, mtime, size_bytes, scan_status FROM media_files"
            ).fetchall()
        return {
            row["filepath"]: (
                float(row["mtime"]),
                int(row["size_bytes"]),
                str(row["scan_status"] or AppConstants.FILE_SCAN_STATUS_READY),
            )
            for row in rows
        }

    def list_all_filepaths(self) -> list[tuple[int, str]]:
        """Return all indexed `(id, filepath)` pairs without reading raw_json."""
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT id, filepath FROM media_files ORDER BY id ASC"
            ).fetchall()
        return [(int(row["id"]), str(row["filepath"])) for row in rows]

    @staticmethod
    def _deactivate_inbox_fingerprints_on_conn(
        conn: sqlite3.Connection, filepaths: Sequence[str]
    ) -> None:
        """Mark prior automation fingerprints inactive when files vanish/move, preserving Activity Log history."""
        cleaned = [str(p) for p in filepaths if p]
        if not cleaned:
            return
        conn.executemany(
            """
            UPDATE inbox_rule_runs
            SET fingerprint_active = 0
            WHERE filepath = ? AND fingerprint_active = 1
            """,
            [(path,) for path in cleaned],
        )

    def delete_by_filepaths(self, filepaths: Iterable[str]) -> int:
        """Delete rows matching the given filepaths and return count deleted."""
        paths = list(filepaths)
        if not paths:
            return 0
        with self._db.connect() as conn:
            cursor = conn.executemany(
                "DELETE FROM media_files WHERE filepath = ?",
                [(path,) for path in paths],
            )
            self._deactivate_inbox_fingerprints_on_conn(conn, paths)
            return int(cursor.rowcount)

    def delete_by_id(self, file_id: int) -> bool:
        """Delete a single row by primary key."""
        with self._db.connect() as conn:
            existing = conn.execute(
                "SELECT filepath FROM media_files WHERE id = ?",
                (file_id,),
            ).fetchone()
            cursor = conn.execute(
                "DELETE FROM media_files WHERE id = ?",
                (file_id,),
            )
            if existing is not None and existing["filepath"]:
                self._deactivate_inbox_fingerprints_on_conn(
                    conn, [str(existing["filepath"])]
                )
            return cursor.rowcount > 0



    def update_file_location(
        self,
        file_id: int,
        *,
        filepath: str,
        folder: str,
        filename: str,
    ) -> dict[str, Any] | None:
        """Update filepath/folder/filename after rename or move without re-probing."""
        with self._db.connect() as conn:
            prev = conn.execute(
                "SELECT filepath FROM media_files WHERE id = ?",
                (file_id,),
            ).fetchone()
            cursor = conn.execute(
                """
                UPDATE media_files
                SET filepath = ?, folder = ?, filename = ?
                WHERE id = ?
                """,
                (filepath, folder, filename, file_id),
            )
            if cursor.rowcount == 0:
                return None
            if prev is not None and prev["filepath"] and str(prev["filepath"]) != filepath:
                self._deactivate_inbox_fingerprints_on_conn(
                    conn, [str(prev["filepath"])]
                )
            row = conn.execute(
                "SELECT * FROM media_files WHERE id = ?",
                (file_id,),
            ).fetchone()
        return None if row is None else dict(row)

    def get_folder_file_counts(self) -> dict[str, int]:
        """Return cumulative media file counts for every folder and its ancestors."""
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT folder, COUNT(*) AS cnt FROM media_files GROUP BY folder"
            ).fetchall()

        counts: dict[str, int] = {}
        for row in rows:
            folder = str(row["folder"] or "/")
            cnt = int(row["cnt"] or 0)
            counts["/"] = counts.get("/", 0) + cnt
            if folder == "/":
                continue
            segments = folder.strip("/").split("/")
            current = ""
            for seg in segments:
                if not seg:
                    continue
                current = f"{current}/{seg}"
                counts[current] = counts.get(current, 0) + cnt
        return counts

    def count_by_folder_prefix(self, display_folder: str) -> int:
        """Return count of indexed media files inside `display_folder` or its descendants."""
        normalized = f"/{display_folder.strip('/')}" if display_folder.strip("/") else "/"
        with self._db.connect() as conn:
            if normalized == "/":
                row = conn.execute("SELECT COUNT(*) AS cnt FROM media_files").fetchone()
            else:
                prefix_pattern = f"{_escape_like(normalized)}/%"
                row = conn.execute(
                    """
                    SELECT COUNT(*) AS cnt
                    FROM media_files
                    WHERE folder = ? OR folder LIKE ? ESCAPE '\\'
                    """,
                    (normalized, prefix_pattern),
                ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def update_folder_prefix(
        self,
        old_display_folder: str,
        new_display_folder: str,
    ) -> list[tuple[int, str]]:
        """Atomically rewrite `folder` and `filepath` for all files under a moved/renamed folder."""
        old_norm = f"/{old_display_folder.strip('/')}"
        new_norm = f"/{new_display_folder.strip('/')}"
        old_rel_prefix = old_norm.lstrip("/")
        new_rel_prefix = new_norm.lstrip("/")
        prefix_pattern = f"{_escape_like(old_norm)}/%"

        updated: list[tuple[int, str]] = []
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, filepath, folder
                FROM media_files
                WHERE folder = ? OR folder LIKE ? ESCAPE '\\'
                """,
                (old_norm, prefix_pattern),
            ).fetchall()

            for row in rows:
                file_id = int(row["id"])
                old_fp = str(row["filepath"])
                old_f = str(row["folder"])
                if old_fp == old_rel_prefix:
                    new_fp = new_rel_prefix
                elif old_fp.startswith(f"{old_rel_prefix}/"):
                    new_fp = f"{new_rel_prefix}{old_fp[len(old_rel_prefix):]}"
                else:
                    new_fp = old_fp

                if old_f == old_norm:
                    new_f = new_norm
                elif old_f.startswith(f"{old_norm}/"):
                    new_f = f"{new_norm}{old_f[len(old_norm):]}"
                else:
                    new_f = old_f

                conn.execute(
                    "UPDATE media_files SET filepath = ?, folder = ? WHERE id = ?",
                    (new_fp, new_f, file_id),
                )
                if old_fp != new_fp:
                    self._deactivate_inbox_fingerprints_on_conn(conn, [old_fp])
                updated.append((file_id, new_fp))
        return updated

    def delete_by_folder_prefix(self, display_folder: str) -> list[tuple[int, str]]:
        """Delete all media rows under `display_folder` and return `(id, filepath)` pairs."""
        norm = f"/{display_folder.strip('/')}"
        prefix_pattern = f"{_escape_like(norm)}/%"
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, filepath
                FROM media_files
                WHERE folder = ? OR folder LIKE ? ESCAPE '\\'
                """,
                (norm, prefix_pattern),
            ).fetchall()
            deleted = [(int(r["id"]), str(r["filepath"])) for r in rows]
            if deleted:
                conn.execute(
                    """
                    DELETE FROM media_files
                    WHERE folder = ? OR folder LIKE ? ESCAPE '\\'
                    """,
                    (norm, prefix_pattern),
                )
                self._deactivate_inbox_fingerprints_on_conn(
                    conn, [fp for _fid, fp in deleted]
                )
        return deleted

    @staticmethod
    def _sql_norm_audio_lang(alias: str = "je") -> str:
        """Return canonical SQLite CASE expression normalizing null, empty, and 'und' to 'und'."""
        raw_expr = (
            f"LOWER(TRIM(COALESCE("
            f"NULLIF(TRIM(COALESCE(json_extract({alias}.value, '$.language'), '')), ''), "
            f"COALESCE(json_extract({alias}.value, '$.lang'), '')"
            f")))"
        )
        return (
            f"CASE WHEN {raw_expr} IN ('', 'und', 'null', 'unknown') "
            f"THEN 'und' ELSE {raw_expr} END"
        )

    @staticmethod
    def _sql_norm_audio_channels(alias: str = "je") -> str:
        """Return canonical SQLite CASE expression normalizing channel_layout / channels to tier keys."""
        layout = f"COALESCE(TRIM(json_extract({alias}.value, '$.channel_layout')), '')"
        ch_int = f"CAST(COALESCE(json_extract({alias}.value, '$.channels'), 0) AS INTEGER)"
        return (
            f"CASE "
            f"WHEN {layout} IN ('7.1', '8ch') OR {ch_int} = 8 THEN '7.1' "
            f"WHEN {layout} IN ('5.1', '6ch') OR {ch_int} = 6 THEN '5.1' "
            f"WHEN {layout} IN ('2.0', '2ch') OR {ch_int} = 2 THEN '2.0' "
            f"WHEN {layout} IN ('1.0', '1ch') OR {ch_int} = 1 THEN '1.0' "
            f"ELSE 'Other' END"
        )

    @staticmethod
    def _build_filter_where(
        *,
        q: str | None = None,
        folder: str | None = None,
        audio_type: str | None = None,
        audio_codec: str | None = None,
        video_codec: str | None = None,
        resolution: str | None = None,
        dynamic_range: str | None = None,
        audio_channels: str | None = None,
        audio_language: str | None = None,
        no_subtitles: bool = False,
        aac51_only: bool = False,
        aac51: bool = False,
        has_metadata: bool = False,
        no_dolby: bool = False,
    ) -> tuple[str, list[Any]]:
        """Build parameterized SQL WHERE clause shared by list and facet queries."""
        clauses: list[str] = []
        params: list[Any] = []

        if q and q.strip():
            pattern = f"%{_escape_like(q.strip())}%"
            clauses.append(
                "(filename LIKE ? ESCAPE '\\' OR folder LIKE ? ESCAPE '\\')"
            )
            params.extend([pattern, pattern])

        if folder and folder.strip():
            clauses.append("folder = ?")
            params.append(folder.strip())

        if audio_type and audio_type.strip():
            clauses.append(
                """
                EXISTS (
                    SELECT 1
                    FROM json_each(media_files.audio_summary_json) AS je
                    WHERE LOWER(TRIM(
                        COALESCE(json_extract(je.value, '$.codec'), '') ||
                        CASE
                            WHEN COALESCE(json_extract(je.value, '$.channel_layout'), '') != ''
                            THEN ' ' || json_extract(je.value, '$.channel_layout')
                            ELSE ''
                        END
                    )) = LOWER(?)
                )
                """
            )
            params.append(audio_type.strip())

        if audio_codec and audio_codec.strip():
            codec_key = audio_codec.strip().upper()
            clauses.append("scan_status = 'ready'")
            if codec_key == "DTS":
                clauses.append(
                    """
                    EXISTS (
                        SELECT 1
                        FROM json_each(media_files.audio_summary_json) AS je
                        WHERE UPPER(COALESCE(json_extract(je.value, '$.codec'), '')) IN ('DTS', 'DTS-HD')
                    )
                    """
                )
            elif codec_key == "OTHER":
                clauses.append(
                    """
                    EXISTS (
                        SELECT 1
                        FROM json_each(media_files.audio_summary_json) AS je
                        WHERE UPPER(COALESCE(json_extract(je.value, '$.codec'), '')) NOT IN ('EAC3', 'AC3', 'AAC', 'DTS', 'DTS-HD', 'TRUEHD')
                          AND COALESCE(json_extract(je.value, '$.codec'), '') != ''
                    )
                    """
                )
            else:
                clauses.append(
                    """
                    EXISTS (
                        SELECT 1
                        FROM json_each(media_files.audio_summary_json) AS je
                        WHERE UPPER(COALESCE(json_extract(je.value, '$.codec'), '')) = ?
                    )
                    """
                )
                params.append(codec_key)

        if video_codec and video_codec.strip():
            vc_key = video_codec.strip().upper()
            clauses.append("scan_status = 'ready'")
            if vc_key == "OTHER":
                known_ph = ", ".join("?" for _ in AppConstants.KNOWN_VIDEO_CODECS)
                clauses.append(
                    f"(COALESCE(TRIM(video_codec), '') = '' OR UPPER(TRIM(video_codec)) NOT IN ({known_ph}))"
                )
                params.extend(c.upper() for c in AppConstants.KNOWN_VIDEO_CODECS)
            else:
                clauses.append("UPPER(COALESCE(TRIM(video_codec), '')) = ?")
                params.append(vc_key)

        if resolution and resolution.strip():
            res_key = resolution.strip().upper()
            clauses.append("scan_status = 'ready'")
            if res_key == "OTHER":
                clauses.append(
                    "(COALESCE(TRIM(resolution), '') = '' OR UPPER(TRIM(resolution)) NOT IN ('2160P', '1080P', '720P', '480P', 'SD'))"
                )
            else:
                clauses.append("UPPER(COALESCE(TRIM(resolution), '')) = ?")
                params.append(res_key)

        if dynamic_range and dynamic_range.strip():
            clauses.append("scan_status = 'ready'")
            clauses.append("UPPER(COALESCE(TRIM(video_dynamic_range), '')) = ?")
            params.append(dynamic_range.strip().upper())

        if audio_channels and audio_channels.strip():
            ch_raw = audio_channels.strip()
            ch_key = "Other" if ch_raw.upper() == "OTHER" else ch_raw
            norm_ch = MediaFileRepository._sql_norm_audio_channels("je")
            clauses.append("scan_status = 'ready'")
            clauses.append(
                f"""
                EXISTS (
                    SELECT 1
                    FROM json_each(media_files.audio_summary_json) AS je
                    WHERE COALESCE(json_extract(je.value, '$.codec'), '') != ''
                      AND ({norm_ch}) = ?
                )
                """
            )
            params.append(ch_key)

        if audio_language is not None and audio_language.strip():
            raw_lang = audio_language.strip().lower()
            lang_key = "und" if raw_lang in ("", "und", "null", "unknown") else raw_lang
            norm_je = MediaFileRepository._sql_norm_audio_lang("je")
            clauses.append("scan_status = 'ready'")
            if lang_key == "other":
                norm_je2 = MediaFileRepository._sql_norm_audio_lang("je2")
                top_limit = int(AppConstants.DASHBOARD_TOP_AUDIO_LANGUAGES_LIMIT)
                clauses.append(
                    f"""
                    EXISTS (
                        SELECT 1
                        FROM json_each(media_files.audio_summary_json) AS je
                        WHERE COALESCE(json_extract(je.value, '$.codec'), '') != ''
                          AND ({norm_je}) != 'und'
                          AND ({norm_je}) NOT IN (
                              SELECT top_lang FROM (
                                  SELECT ({norm_je2}) AS top_lang, COUNT(*) AS cnt
                                  FROM media_files AS mf2, json_each(mf2.audio_summary_json) AS je2
                                  WHERE mf2.scan_status = 'ready'
                                    AND COALESCE(json_extract(je2.value, '$.codec'), '') != ''
                                    AND ({norm_je2}) != 'und'
                                  GROUP BY top_lang
                                  ORDER BY cnt DESC, top_lang ASC
                                  LIMIT {top_limit}
                              )
                          )
                    )
                    """
                )
            else:
                clauses.append(
                    f"""
                    EXISTS (
                        SELECT 1
                        FROM json_each(media_files.audio_summary_json) AS je
                        WHERE COALESCE(json_extract(je.value, '$.codec'), '') != ''
                          AND ({norm_je}) = ?
                    )
                    """
                )
                params.append(lang_key)

        if no_subtitles:
            clauses.append("(scan_status = 'ready' AND COALESCE(subtitle_count, 0) = 0)")

        if aac51_only:
            clauses.append(
                "(scan_status = 'ready' AND has_aac_51 = 1 AND has_ac3_eac3 = 0)"
            )

        if aac51:
            clauses.append("(scan_status = 'ready' AND has_aac_51 = 1)")

        if has_metadata:
            clauses.append(
                "(scan_status = 'ready' AND (COALESCE(container_title, '') != '' OR has_global_tags = 1))"
            )

        if no_dolby:
            clauses.append("(scan_status = 'ready' AND has_ac3_eac3 = 0)")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return where_sql, params

    def list_files(
        self,
        *,
        q: str | None = None,
        folder: str | None = None,
        audio_type: str | None = None,
        audio_codec: str | None = None,
        video_codec: str | None = None,
        resolution: str | None = None,
        dynamic_range: str | None = None,
        audio_channels: str | None = None,
        audio_language: str | None = None,
        no_subtitles: bool = False,
        aac51_only: bool = False,
        aac51: bool = False,
        has_metadata: bool = False,
        no_dolby: bool = False,
        needs_conversion: bool = False,
        playback_profile: PlaybackProfileSpec | None = None,
        sort: str = AppConstants.DEFAULT_SORT_FIELD,
        order: str = AppConstants.DEFAULT_SORT_ORDER,
        page: int = AppConstants.DEFAULT_PAGE,
        limit: int = AppConstants.DEFAULT_PAGE_LIMIT,
    ) -> tuple[list[dict[str, Any]], int]:
        """Query paginated, filtered media files without deserializing raw_json."""
        sort_col = (
            sort
            if sort in AppConstants.ALLOWED_SORT_FIELDS
            else AppConstants.DEFAULT_SORT_FIELD
        )
        sort_dir = (
            order.upper()
            if order.lower() in AppConstants.ALLOWED_SORT_ORDERS
            else AppConstants.DEFAULT_SORT_ORDER.upper()
        )
        safe_page = max(AppConstants.DEFAULT_PAGE, page)
        safe_limit = max(
            AppConstants.MIN_PAGE_LIMIT,
            min(AppConstants.MAX_PAGE_LIMIT, limit),
        )
        offset = (safe_page - 1) * safe_limit

        where_sql, params = self._build_filter_where(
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
        )

        if needs_conversion:
            if playback_profile is None or not playback_profile.configured:
                return [], 0
            ready_where = (
                f"{where_sql} AND scan_status = 'ready'"
                if where_sql
                else "WHERE scan_status = 'ready'"
            )
            with self._db.connect() as conn:
                all_rows = conn.execute(
                    f"""
                    SELECT {self._LIST_COLUMNS}
                    FROM media_files
                    {ready_where}
                    ORDER BY {sort_col} COLLATE NOCASE {sort_dir}, id ASC
                    """,
                    params,
                ).fetchall()
            matched = [
                dict(row)
                for row in all_rows
                if evaluate_file_needs_conversion(
                    decode_audio_summary_json(row["audio_summary_json"]),
                    playback_profile,
                    scan_status=str(row["scan_status"] or AppConstants.FILE_SCAN_STATUS_READY),
                )
            ]
            total = len(matched)
            return matched[offset : offset + safe_limit], total

        with self._db.connect() as conn:
            total_row = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM media_files {where_sql}",
                params,
            ).fetchone()
            total = int(total_row["cnt"]) if total_row is not None else 0

            rows = conn.execute(
                f"""
                SELECT {self._LIST_COLUMNS}
                FROM media_files
                {where_sql}
                ORDER BY {sort_col} COLLATE NOCASE {sort_dir}, id ASC
                LIMIT ? OFFSET ?
                """,
                [*params, safe_limit, offset],
            ).fetchall()

        return [dict(row) for row in rows], total

    def locate_file_position(
        self,
        *,
        filepath: str,
        folder: str,
        q: str | None = None,
        audio_type: str | None = None,
        audio_codec: str | None = None,
        video_codec: str | None = None,
        resolution: str | None = None,
        dynamic_range: str | None = None,
        audio_channels: str | None = None,
        audio_language: str | None = None,
        no_subtitles: bool = False,
        aac51_only: bool = False,
        aac51: bool = False,
        has_metadata: bool = False,
        no_dolby: bool = False,
        sort: str = AppConstants.DEFAULT_SORT_FIELD,
        order: str = AppConstants.DEFAULT_SORT_ORDER,
    ) -> tuple[int, int] | None:
        """Return ``(file_id, zero_based_index)`` for ``filepath`` in a filtered view.

        The index uses the exact same ORDER BY as :meth:`list_files`, so a caller
        can jump straight to the page containing the file instead of walking
        pages until it appears.
        """
        sort_col = (
            sort
            if sort in AppConstants.ALLOWED_SORT_FIELDS
            else AppConstants.DEFAULT_SORT_FIELD
        )
        sort_dir = (
            order.upper()
            if order.lower() in AppConstants.ALLOWED_SORT_ORDERS
            else AppConstants.DEFAULT_SORT_ORDER.upper()
        )
        where_sql, params = self._build_filter_where(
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
        )
        if not where_sql:
            return None
        with self._db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT id, row_index
                FROM (
                    SELECT id, filepath,
                           ROW_NUMBER() OVER (
                               ORDER BY {sort_col} COLLATE NOCASE {sort_dir}, id ASC
                           ) - 1 AS row_index
                    FROM media_files
                    {where_sql}
                )
                WHERE filepath = ?
                """,
                [*params, filepath],
            ).fetchone()
        if row is None:
            return None
        return int(row["id"]), int(row["row_index"])

    def list_folders(
        self,
        *,
        q: str | None = None,
        audio_type: str | None = None,
        audio_codec: str | None = None,
        video_codec: str | None = None,
        resolution: str | None = None,
        dynamic_range: str | None = None,
        audio_channels: str | None = None,
        audio_language: str | None = None,
        no_subtitles: bool = False,
        aac51_only: bool = False,
        aac51: bool = False,
        has_metadata: bool = False,
        no_dolby: bool = False,
        needs_conversion: bool = False,
        playback_profile: PlaybackProfileSpec | None = None,
    ) -> list[str]:
        """Return distinct sorted folder paths matching all non-folder filters."""
        where_sql, params = self._build_filter_where(
            q=q,
            folder=None,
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
        )
        if needs_conversion:
            if playback_profile is None or not playback_profile.configured:
                return []
            ready_where = (
                f"{where_sql} AND scan_status = 'ready'"
                if where_sql
                else "WHERE scan_status = 'ready'"
            )
            with self._db.connect() as conn:
                rows = conn.execute(
                    f"SELECT folder, audio_summary_json, scan_status FROM media_files {ready_where}",
                    params,
                ).fetchall()
            matched_folders = {
                str(row["folder"])
                for row in rows
                if evaluate_file_needs_conversion(
                    decode_audio_summary_json(row["audio_summary_json"]),
                    playback_profile,
                    scan_status=str(row["scan_status"] or AppConstants.FILE_SCAN_STATUS_READY),
                )
            }
            return sorted(matched_folders, key=str.lower)

        with self._db.connect() as conn:
            rows = conn.execute(
                f"SELECT DISTINCT folder FROM media_files {where_sql} ORDER BY folder COLLATE NOCASE ASC",
                params,
            ).fetchall()
        return [str(row["folder"]) for row in rows]

    def list_audio_types(
        self,
        *,
        q: str | None = None,
        folder: str | None = None,
        audio_codec: str | None = None,
        video_codec: str | None = None,
        resolution: str | None = None,
        dynamic_range: str | None = None,
        audio_channels: str | None = None,
        audio_language: str | None = None,
        no_subtitles: bool = False,
        aac51_only: bool = False,
        aac51: bool = False,
        has_metadata: bool = False,
        no_dolby: bool = False,
        needs_conversion: bool = False,
        playback_profile: PlaybackProfileSpec | None = None,
    ) -> list[dict[str, Any]]:
        """Return distinct sorted audio types with file counts matching non-audio filters."""
        where_sql, params = self._build_filter_where(
            q=q,
            folder=folder,
            audio_type=None,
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
        )
        if needs_conversion:
            if playback_profile is None or not playback_profile.configured:
                return []
            ready_where = (
                f"{where_sql} AND scan_status = 'ready'"
                if where_sql
                else "WHERE scan_status = 'ready'"
            )
            with self._db.connect() as conn:
                rows = conn.execute(
                    f"SELECT audio_summary_json, scan_status FROM media_files {ready_where}",
                    params,
                ).fetchall()
            label_counts: dict[str, int] = {}
            for row in rows:
                summary = decode_audio_summary_json(row["audio_summary_json"])
                if not evaluate_file_needs_conversion(
                    summary,
                    playback_profile,
                    scan_status=str(row["scan_status"] or AppConstants.FILE_SCAN_STATUS_READY),
                ):
                    continue
                seen_labels: set[str] = set()
                for entry in summary:
                    codec = str(entry.get("codec") or "").strip()
                    layout = str(entry.get("channel_layout") or "").strip()
                    label = f"{codec} {layout}".strip() if layout else codec
                    if label and label not in seen_labels:
                        seen_labels.add(label)
                        label_counts[label] = label_counts.get(label, 0) + 1
            return [
                {"label": lbl, "count": cnt}
                for lbl, cnt in sorted(
                    label_counts.items(), key=lambda kv: (-kv[1], kv[0].lower())
                )
            ]
        extra_pred = "COALESCE(json_extract(je.value, '$.codec'), '') != ''"
        combined_where = (
            f"{where_sql} AND {extra_pred}" if where_sql else f"WHERE {extra_pred}"
        )
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    TRIM(
                        COALESCE(json_extract(je.value, '$.codec'), '') ||
                        CASE
                            WHEN COALESCE(json_extract(je.value, '$.channel_layout'), '') != ''
                            THEN ' ' || json_extract(je.value, '$.channel_layout')
                            ELSE ''
                        END
                    ) AS label,
                    COUNT(DISTINCT media_files.id) AS cnt
                FROM media_files, json_each(media_files.audio_summary_json) AS je
                {combined_where}
                GROUP BY label COLLATE NOCASE
                HAVING label != ''
                ORDER BY label COLLATE NOCASE ASC
                """,
                params,
            ).fetchall()
        return [
            {"label": str(row["label"]), "count": int(row["cnt"])}
            for row in rows
            if row["label"]
        ]

    def get_needs_conversion_stats(
        self,
        playback_profile: PlaybackProfileSpec | None,
        *,
        q: str | None = None,
        folder: str | None = None,
        audio_type: str | None = None,
        audio_codec: str | None = None,
        video_codec: str | None = None,
        resolution: str | None = None,
        dynamic_range: str | None = None,
        audio_channels: str | None = None,
        audio_language: str | None = None,
        no_subtitles: bool = False,
    ) -> tuple[int, int]:
        """Return `(file_count, total_size_bytes)` of ready media files requiring conversion."""
        if playback_profile is None or not playback_profile.configured:
            return 0, 0
        where_sql, params = self._build_filter_where(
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
        )
        ready_where = (
            f"{where_sql} AND scan_status = 'ready'"
            if where_sql
            else "WHERE scan_status = 'ready'"
        )
        with self._db.connect() as conn:
            rows = conn.execute(
                f"SELECT size_bytes, audio_summary_json, scan_status FROM media_files {ready_where}",
                params,
            ).fetchall()
        count = 0
        total_bytes = 0
        for row in rows:
            if evaluate_file_needs_conversion(
                decode_audio_summary_json(row["audio_summary_json"]),
                playback_profile,
                scan_status=str(row["scan_status"] or AppConstants.FILE_SCAN_STATUS_READY),
            ):
                count += 1
                total_bytes += max(0, int(row["size_bytes"] or 0))
        return count, total_bytes

    def count_needs_conversion(
        self,
        playback_profile: PlaybackProfileSpec | None,
        *,
        q: str | None = None,
        folder: str | None = None,
        audio_type: str | None = None,
        audio_codec: str | None = None,
        video_codec: str | None = None,
        resolution: str | None = None,
        dynamic_range: str | None = None,
        audio_channels: str | None = None,
        audio_language: str | None = None,
        no_subtitles: bool = False,
    ) -> int:
        """Count ready media files requiring conversion under `playback_profile`."""
        count, _ = self.get_needs_conversion_stats(
            playback_profile,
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
        )
        return count

    def get_workflow_facet_counts(
        self,
        *,
        q: str | None = None,
        folder: str | None = None,
        audio_type: str | None = None,
        audio_codec: str | None = None,
        video_codec: str | None = None,
        resolution: str | None = None,
        dynamic_range: str | None = None,
        audio_channels: str | None = None,
        audio_language: str | None = None,
        no_subtitles: bool = False,
        playback_profile: PlaybackProfileSpec | None = None,
    ) -> dict[str, int]:
        """Return cascading workflow chip counts for the current search/folder/audio view."""
        where_sql, params = self._build_filter_where(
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
        )
        with self._db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND has_aac_51 = 1 AND has_ac3_eac3 = 0 THEN 1 ELSE 0 END), 0) AS aac51_only,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND (COALESCE(container_title, '') != '' OR has_global_tags = 1) THEN 1 ELSE 0 END), 0) AS has_metadata,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND has_ac3_eac3 = 0 THEN 1 ELSE 0 END), 0) AS no_dolby
                FROM media_files
                {where_sql}
                """,
                params,
            ).fetchone()

        needs_conv = self.count_needs_conversion(
            playback_profile,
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
        )
        if row is None:
            return {
                "aac51_only": 0,
                "has_metadata": 0,
                "no_dolby": 0,
                "needs_conversion": needs_conv,
            }
        return {
            "aac51_only": int(row["aac51_only"]),
            "has_metadata": int(row["has_metadata"]),
            "no_dolby": int(row["no_dolby"]),
            "needs_conversion": needs_conv,
        }

    def get_dashboard_counts(
        self,
        *,
        playback_profile: PlaybackProfileSpec | None = None,
    ) -> dict[str, int]:
        """Return aggregate Dashboard counts and byte weights in a single SQL query."""
        norm_lang = self._sql_norm_audio_lang("je")
        untagged_pred = f"""
            EXISTS (
                SELECT 1
                FROM json_each(media_files.audio_summary_json) AS je
                WHERE COALESCE(json_extract(je.value, '$.codec'), '') != ''
                  AND ({norm_lang}) = 'und'
            )
        """
        with self._db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT
                    COUNT(*) AS total_files,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND has_aac_51 = 1 AND has_ac3_eac3 = 0 THEN 1 ELSE 0 END), 0) AS aac51_only,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND (COALESCE(container_title, '') != '' OR has_global_tags = 1) THEN 1 ELSE 0 END), 0) AS has_metadata,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND (COALESCE(container_title, '') != '' OR has_global_tags = 1) THEN size_bytes ELSE 0 END), 0) AS has_metadata_bytes,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND {untagged_pred} THEN 1 ELSE 0 END), 0) AS untagged_audio,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND {untagged_pred} THEN size_bytes ELSE 0 END), 0) AS untagged_audio_bytes,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND COALESCE(subtitle_count, 0) = 0 THEN 1 ELSE 0 END), 0) AS no_subtitles,
                    COALESCE(SUM(CASE WHEN scan_status = 'ready' AND COALESCE(subtitle_count, 0) > 0 THEN 1 ELSE 0 END), 0) AS with_subtitles
                FROM media_files
                """
            ).fetchone()

        needs_conv, needs_conv_bytes = self.get_needs_conversion_stats(playback_profile)
        if row is None:
            return {
                "total_files": 0,
                "aac51_only": 0,
                "has_metadata": 0,
                "has_metadata_bytes": 0,
                "needs_conversion": needs_conv,
                "needs_conversion_bytes": needs_conv_bytes,
                "untagged_audio": 0,
                "untagged_audio_bytes": 0,
                "no_subtitles": 0,
                "with_subtitles": 0,
            }

        return {
            "total_files": int(row["total_files"]),
            "aac51_only": int(row["aac51_only"]),
            "has_metadata": int(row["has_metadata"]),
            "has_metadata_bytes": int(row["has_metadata_bytes"]),
            "needs_conversion": needs_conv,
            "needs_conversion_bytes": needs_conv_bytes,
            "untagged_audio": int(row["untagged_audio"]),
            "untagged_audio_bytes": int(row["untagged_audio_bytes"]),
            "no_subtitles": int(row["no_subtitles"]),
            "with_subtitles": int(row["with_subtitles"]),
        }

    def get_dashboard_analytics(self) -> dict[str, Any]:
        """Aggregate container/codec/resolution storage, multi-lens audio tracks, and video pills.

        Strictly excludes `scan_status != 'ready'` rows from codec/channel/language/resolution/HDR metrics.
        """
        norm_ch = self._sql_norm_audio_channels("je")
        norm_lang = self._sql_norm_audio_lang("je")
        with self._db.connect() as conn:
            container_row = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN LOWER(filename) LIKE '%.mkv' THEN size_bytes ELSE 0 END), 0) AS mkv_bytes,
                    COALESCE(SUM(CASE WHEN LOWER(filename) LIKE '%.mkv' THEN 1 ELSE 0 END), 0) AS mkv_count,
                    COALESCE(SUM(CASE WHEN LOWER(filename) LIKE '%.mp4' THEN size_bytes ELSE 0 END), 0) AS mp4_bytes,
                    COALESCE(SUM(CASE WHEN LOWER(filename) LIKE '%.mp4' THEN 1 ELSE 0 END), 0) AS mp4_count,
                    COALESCE(SUM(size_bytes), 0) AS media_bytes
                FROM media_files
                """
            ).fetchone()

            codec_rows = conn.execute(
                """
                SELECT
                    CASE
                        WHEN UPPER(COALESCE(json_extract(je.value, '$.codec'), '')) = 'EAC3' THEN 'EAC3'
                        WHEN UPPER(COALESCE(json_extract(je.value, '$.codec'), '')) = 'AC3' THEN 'AC3'
                        WHEN UPPER(COALESCE(json_extract(je.value, '$.codec'), '')) = 'AAC' THEN 'AAC'
                        WHEN UPPER(COALESCE(json_extract(je.value, '$.codec'), '')) IN ('DTS', 'DTS-HD') THEN 'DTS'
                        WHEN UPPER(COALESCE(json_extract(je.value, '$.codec'), '')) = 'TRUEHD' THEN 'TrueHD'
                        ELSE 'Other'
                    END AS codec_family,
                    COUNT(*) AS cnt
                FROM media_files, json_each(media_files.audio_summary_json) AS je
                WHERE media_files.scan_status = 'ready'
                  AND COALESCE(json_extract(je.value, '$.codec'), '') != ''
                GROUP BY codec_family
                """
            ).fetchall()

            channel_rows = conn.execute(
                f"""
                SELECT
                    ({norm_ch}) AS ch_tier,
                    COUNT(*) AS cnt
                FROM media_files, json_each(media_files.audio_summary_json) AS je
                WHERE media_files.scan_status = 'ready'
                  AND COALESCE(json_extract(je.value, '$.codec'), '') != ''
                GROUP BY ch_tier
                """
            ).fetchall()

            lang_rows = conn.execute(
                f"""
                SELECT
                    ({norm_lang}) AS lang_code,
                    COUNT(*) AS cnt
                FROM media_files, json_each(media_files.audio_summary_json) AS je
                WHERE media_files.scan_status = 'ready'
                  AND COALESCE(json_extract(je.value, '$.codec'), '') != ''
                GROUP BY lang_code
                ORDER BY cnt DESC, lang_code ASC
                """
            ).fetchall()

            res_rows = conn.execute(
                """
                SELECT
                    COALESCE(TRIM(resolution), '') AS resolution,
                    COUNT(*) AS cnt,
                    COALESCE(SUM(size_bytes), 0) AS total_bytes
                FROM media_files
                WHERE scan_status = 'ready'
                GROUP BY COALESCE(TRIM(resolution), '')
                """
            ).fetchall()

            vcodec_rows = conn.execute(
                """
                SELECT
                    COALESCE(TRIM(video_codec), '') AS video_codec,
                    COUNT(*) AS cnt,
                    COALESCE(SUM(size_bytes), 0) AS total_bytes
                FROM media_files
                WHERE scan_status = 'ready'
                GROUP BY COALESCE(TRIM(video_codec), '')
                """
            ).fetchall()

            dr_rows = conn.execute(
                """
                SELECT video_dynamic_range AS dr, COUNT(*) AS cnt
                FROM media_files
                WHERE scan_status = 'ready' AND COALESCE(video_dynamic_range, '') != ''
                GROUP BY video_dynamic_range
                """
            ).fetchall()

        mkv_bytes = int(container_row["mkv_bytes"]) if container_row else 0
        mkv_count = int(container_row["mkv_count"]) if container_row else 0
        mp4_bytes = int(container_row["mp4_bytes"]) if container_row else 0
        mp4_count = int(container_row["mp4_count"]) if container_row else 0
        media_bytes = int(container_row["media_bytes"]) if container_row else 0

        codec_counts: dict[str, int] = {
            str(r["codec_family"]): int(r["cnt"]) for r in codec_rows
        }
        channel_counts: dict[str, int] = {
            str(r["ch_tier"]): int(r["cnt"]) for r in channel_rows
        }
        lang_counts: dict[str, int] = {
            str(r["lang_code"]): int(r["cnt"]) for r in lang_rows
        }
        res_counts: dict[str, int] = {
            str(r["resolution"]): int(r["cnt"])
            for r in res_rows
            if str(r["resolution"])
        }
        res_storage: dict[str, tuple[int, int]] = {
            (str(r["resolution"]) or "Other"): (
                int(r["total_bytes"]),
                int(r["cnt"]),
            )
            for r in res_rows
        }
        vcodec_counts: dict[str, int] = {
            str(r["video_codec"]): int(r["cnt"])
            for r in vcodec_rows
            if str(r["video_codec"])
        }
        vcodec_storage: dict[str, tuple[int, int]] = {
            (str(r["video_codec"]) or "Other"): (
                int(r["total_bytes"]),
                int(r["cnt"]),
            )
            for r in vcodec_rows
        }
        dr_counts: dict[str, int] = {
            str(r["dr"]): int(r["cnt"]) for r in dr_rows
        }

        return {
            "mkv_bytes": mkv_bytes,
            "mkv_count": mkv_count,
            "mp4_bytes": mp4_bytes,
            "mp4_count": mp4_count,
            "media_bytes": media_bytes,
            "codec_counts": codec_counts,
            "channel_counts": channel_counts,
            "lang_counts": lang_counts,
            "res_counts": res_counts,
            "res_storage": res_storage,
            "vcodec_counts": vcodec_counts,
            "vcodec_storage": vcodec_storage,
            "dr_counts": dr_counts,
        }

    def list_direct_file_states(
        self, folder: str
    ) -> dict[str, tuple[int, int, float, str]]:
        """Return `{filepath: (id, size_bytes, mtime, scan_status)}` for files directly inside `folder`."""
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, filepath, size_bytes, mtime, scan_status
                FROM media_files
                WHERE folder = ?
                """,
                (folder,),
            ).fetchall()
        return {
            str(row["filepath"]): (
                int(row["id"]),
                int(row["size_bytes"]),
                float(row["mtime"]),
                str(row["scan_status"] or AppConstants.FILE_SCAN_STATUS_READY),
            )
            for row in rows
        }

    def backfill_video_dynamic_range(
        self, classifier_fn: Any, *, force: bool = False
    ) -> int:
        """Backfill `video_dynamic_range` from cached `raw_json` with zero disk I/O."""
        where_clause = (
            "WHERE COALESCE(video_codec, '') != ''"
            if force
            else "WHERE video_dynamic_range IS NULL AND COALESCE(video_codec, '') != ''"
        )
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT id, raw_json
                FROM media_files
                {where_clause}
                """
            ).fetchall()
            if not rows:
                return 0

            updates: list[tuple[str, int]] = []
            for row in rows:
                dr: str | None = None
                raw_text = str(row["raw_json"] or "{}")
                try:
                    payload = json.loads(raw_text)
                except json.JSONDecodeError:
                    payload = {}
                if isinstance(payload, dict):
                    dr = classifier_fn(payload)
                updates.append(
                    (dr or AppConstants.DYNAMIC_RANGE_SDR, int(row["id"]))
                )

            conn.executemany(
                "UPDATE media_files SET video_dynamic_range = ? WHERE id = ?",
                updates,
            )
        return len(updates)

    def update_deep_probe_metadata(
        self,
        file_id: int,
        *,
        raw_json: str,
        video_dynamic_range: str | None,
        video_dv_profile: str | None,
        audio_summary_json: str,
        expected_mtime: float | None = None,
        expected_size_bytes: int | None = None,
    ) -> bool:
        """Persist lazily computed `ffprobe_deep` metadata back onto an existing row.

        When `expected_mtime` and `expected_size_bytes` are provided, applies an
        optimistic concurrency guard so a slow lazy probe can never overwrite a
        fresher rescan or completed remux.
        """
        where_clauses = ["id = ?", "scan_status = ?"]
        params: list[Any] = [
            raw_json,
            video_dynamic_range,
            video_dv_profile,
            audio_summary_json,
            file_id,
            AppConstants.FILE_SCAN_STATUS_READY,
        ]
        if expected_mtime is not None:
            where_clauses.append("ABS(mtime - ?) <= ?")
            params.extend([float(expected_mtime), AppConstants.MTIME_TOLERANCE_SEC])
        if expected_size_bytes is not None:
            where_clauses.append("size_bytes = ?")
            params.append(int(expected_size_bytes))

        with self._db.connect() as conn:
            cursor = conn.execute(
                f"""
                UPDATE media_files
                SET raw_json = ?,
                    video_dynamic_range = ?,
                    video_dv_profile = ?,
                    audio_summary_json = ?
                WHERE {" AND ".join(where_clauses)}
                """,
                tuple(params),
            )
        return cursor.rowcount > 0

    def update_verify_status(
        self,
        file_id: int,
        *,
        verify_status: str | None,
        verify_mode: str | None,
        verify_error_count: int | None,
        verified_at: str | None,
        expected_mtime: float | None = None,
        expected_size_bytes: int | None = None,
    ) -> bool:
        """Persist integrity verification result with optional optimistic `(mtime, size)` guard."""
        if (
            verify_status is not None
            and verify_status not in AppConstants.ALLOWED_VERIFY_STATUSES
        ):
            raise ValueError(f"Unsupported verify_status: {verify_status!r}")

        where_clauses = ["id = ?"]
        params: list[Any] = [
            verify_status,
            verify_mode,
            verify_error_count,
            verified_at,
            file_id,
        ]
        if expected_mtime is not None:
            where_clauses.append("ABS(mtime - ?) <= ?")
            params.extend([float(expected_mtime), AppConstants.MTIME_TOLERANCE_SEC])
        if expected_size_bytes is not None:
            where_clauses.append("size_bytes = ?")
            params.append(int(expected_size_bytes))

        with self._db.connect() as conn:
            cursor = conn.execute(
                f"""
                UPDATE media_files
                SET verify_status = ?,
                    verify_mode = ?,
                    verify_error_count = ?,
                    verified_at = ?
                WHERE {" AND ".join(where_clauses)}
                """,
                tuple(params),
            )
        return cursor.rowcount > 0

class JobRepository:
    """SQLite persistence and state transitions for queued/running/historical jobs."""

    _JOB_COLUMNS: str = """
        id, filepath, output_filepath, status, config_json, stage, progress,
        warnings_json, error_message, created_at, completed_at,
        created_by_user_id, created_by_name, batch_id, lane
    """

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create_job(
        self,
        *,
        job_id: str,
        filepath: str,
        config_json: str,
        created_by_user_id: int | None = None,
        created_by_name: str = AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME,
        batch_id: str | None = None,
        lane: str = AppConstants.JOB_LANE_MEDIA,
    ) -> dict[str, Any]:
        """Insert a new queued job row and return it."""
        now = utc_now_iso()
        resolved_lane = normalize_job_lane(lane)
        author_name = (
            created_by_name.strip()
            if isinstance(created_by_name, str) and created_by_name.strip()
            else AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME
        )
        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    id, filepath, output_filepath, status, config_json,
                    stage, progress, warnings_json, error_message,
                    created_at, completed_at, created_by_user_id, created_by_name, batch_id, lane
                )
                VALUES (?, ?, NULL, ?, ?, NULL, 0, NULL, NULL, ?, NULL, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    filepath,
                    AppConstants.JOB_STATUS_QUEUED,
                    config_json,
                    now,
                    created_by_user_id,
                    author_name,
                    batch_id,
                    resolved_lane,
                ),
            )
            row = conn.execute(
                f"SELECT {self._JOB_COLUMNS} FROM jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
        assert row is not None
        return dict(row)

    def record_completed_file_op(
        self,
        *,
        job_id: str,
        filepath: str,
        config_json: str,
        stage: str,
        output_filepath: str | None = None,
        created_by_user_id: int | None = None,
        created_by_name: str = AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME,
        batch_id: str | None = None,
        lane: str = AppConstants.JOB_LANE_IO,
    ) -> dict[str, Any]:
        """Insert an already-completed instant file operation audit row (never queued)."""
        now = utc_now_iso()
        resolved_lane = normalize_job_lane(lane)
        author_name = (
            created_by_name.strip()
            if isinstance(created_by_name, str) and created_by_name.strip()
            else AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME
        )
        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    id, filepath, output_filepath, status, config_json,
                    stage, progress, warnings_json, error_message,
                    created_at, completed_at, created_by_user_id, created_by_name, batch_id, lane
                )
                VALUES (?, ?, ?, ?, ?, ?, 100, NULL, NULL, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    filepath,
                    output_filepath,
                    AppConstants.JOB_STATUS_COMPLETED,
                    config_json,
                    stage,
                    now,
                    now,
                    created_by_user_id,
                    author_name,
                    batch_id,
                    resolved_lane,
                ),
            )
            row = conn.execute(
                f"SELECT {self._JOB_COLUMNS} FROM jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
        assert row is not None
        return dict(row)

    def list_active_filepaths(self) -> set[str]:
        """Return set of filepaths that currently have a `queued` or `running` job."""
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT filepath
                FROM jobs
                WHERE status IN (?, ?)
                """,
                (
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                ),
            ).fetchall()
        return {str(row["filepath"]) for row in rows if row["filepath"]}

    def get_by_id(self, job_id: str) -> dict[str, Any] | None:
        """Fetch a single job row by UUID."""
        with self._db.connect() as conn:
            row = conn.execute(
                f"SELECT {self._JOB_COLUMNS} FROM jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
        return None if row is None else dict(row)

    @staticmethod
    def _extract_join_part_filepaths(config_json: str | None) -> list[str]:
        """Return normalized secondary/input filepaths from a persisted Join job config."""
        if not isinstance(config_json, str) or "part_filepaths" not in config_json:
            return []
        try:
            parsed = json.loads(config_json)
        except json.JSONDecodeError:
            return []
        if not isinstance(parsed, dict):
            return []
        jcfg = parsed.get("join_config")
        if not isinstance(jcfg, dict):
            return []
        parts = jcfg.get("part_filepaths")
        if not isinstance(parts, list):
            return []
        return [str(p or "").strip().lstrip("/") for p in parts if str(p or "").strip()]

    def get_active_job_for_filepath(self, filepath: str) -> dict[str, Any] | None:
        """Return an existing queued or running job touching `filepath` (including Join parts)."""
        normalized = str(filepath or "").strip().lstrip("/")
        with self._db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT {self._JOB_COLUMNS}
                FROM jobs
                WHERE filepath = ? AND status IN (?, ?)
                ORDER BY created_at ASC
                LIMIT 1
                """,
                (
                    filepath,
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                ),
            ).fetchone()
            if row is not None:
                return dict(row)

            # Check active/queued multi-part Join jobs whose secondary parts include `filepath`
            join_rows = conn.execute(
                f"""
                SELECT {self._JOB_COLUMNS}
                FROM jobs
                WHERE status IN (?, ?)
                  AND config_json LIKE '%part_filepaths%'
                ORDER BY created_at ASC
                """,
                (
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                ),
            ).fetchall()
        for jrow in join_rows:
            jdict = dict(jrow)
            if normalized in self._extract_join_part_filepaths(jdict.get("config_json")):
                return jdict
        return None

    def get_active_job_in_folder(self, display_folder: str) -> dict[str, Any] | None:
        """Return any queued or running job targeting a file inside `display_folder`."""
        rel_prefix = display_folder.strip("/")
        if not rel_prefix:
            with self._db.connect() as conn:
                row = conn.execute(
                    f"""
                    SELECT {self._JOB_COLUMNS}
                    FROM jobs
                    WHERE status IN (?, ?)
                    LIMIT 1
                    """,
                    (AppConstants.JOB_STATUS_QUEUED, AppConstants.JOB_STATUS_RUNNING),
                ).fetchone()
            return None if row is None else dict(row)

        like_pattern = f"{_escape_like(rel_prefix)}/%"
        folder_prefix_slash = f"{rel_prefix}/"
        with self._db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT {self._JOB_COLUMNS}
                FROM jobs
                WHERE status IN (?, ?)
                  AND (filepath = ? OR filepath LIKE ? ESCAPE '\\')
                ORDER BY created_at ASC
                LIMIT 1
                """,
                (
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                    rel_prefix,
                    like_pattern,
                ),
            ).fetchone()
            if row is not None:
                return dict(row)

            join_rows = conn.execute(
                f"""
                SELECT {self._JOB_COLUMNS}
                FROM jobs
                WHERE status IN (?, ?)
                  AND config_json LIKE '%part_filepaths%'
                ORDER BY created_at ASC
                """,
                (
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                ),
            ).fetchall()
        for jrow in join_rows:
            jdict = dict(jrow)
            for part_rel in self._extract_join_part_filepaths(jdict.get("config_json")):
                if part_rel == rel_prefix or part_rel.startswith(folder_prefix_slash):
                    return jdict
        return None

    def claim_next_queued_job(
        self,
        *,
        lane: str | None = None,
    ) -> dict[str, Any] | None:
        """Atomically claim the oldest queued job (optionally scoped to `lane`) and mark it running."""
        with self._db.connect() as conn:
            if lane is not None:
                resolved_lane = normalize_job_lane(lane)
                row = conn.execute(
                    f"""
                    SELECT {self._JOB_COLUMNS}
                    FROM jobs
                    WHERE status = ? AND lane = ?
                    ORDER BY created_at ASC, rowid ASC
                    LIMIT 1
                    """,
                    (AppConstants.JOB_STATUS_QUEUED, resolved_lane),
                ).fetchone()
            else:
                row = conn.execute(
                    f"""
                    SELECT {self._JOB_COLUMNS}
                    FROM jobs
                    WHERE status = ?
                    ORDER BY created_at ASC, rowid ASC
                    LIMIT 1
                    """,
                    (AppConstants.JOB_STATUS_QUEUED,),
                ).fetchone()
            if row is None:
                return None

            job_id = str(row["id"])
            conn.execute(
                """
                UPDATE jobs
                SET status = ?, progress = 0, stage = NULL
                WHERE id = ? AND status = ?
                """,
                (
                    AppConstants.JOB_STATUS_RUNNING,
                    job_id,
                    AppConstants.JOB_STATUS_QUEUED,
                ),
            )
            updated = conn.execute(
                f"SELECT {self._JOB_COLUMNS} FROM jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
        return None if updated is None else dict(updated)

    def update_progress(
        self,
        job_id: str,
        *,
        stage: str | None,
        progress: int,
    ) -> bool:
        """Persist current stage and percentage for a running job.

        Returns True iff the row was still `running` and updated; terminal jobs
        (`completed`, `failed`, `cancelled`) are never overwritten.
        """
        bounded = max(0, min(100, int(progress)))
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE jobs
                SET stage = ?, progress = ?
                WHERE id = ? AND status = ?
                """,
                (stage, bounded, job_id, AppConstants.JOB_STATUS_RUNNING),
            )
            return cursor.rowcount > 0



    def mark_completed(
        self,
        job_id: str,
        *,
        output_filepath: str,
        warnings: list[str] | None = None,
    ) -> None:
        """Mark a job completed with output path and optional warnings."""
        warnings_json = (
            json.dumps(warnings, separators=(",", ":")) if warnings else None
        )
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                """
                UPDATE jobs
                SET status = ?, output_filepath = ?, progress = 100,
                    warnings_json = ?, error_message = NULL, completed_at = ?
                WHERE id = ?
                """,
                (
                    AppConstants.JOB_STATUS_COMPLETED,
                    output_filepath,
                    warnings_json,
                    now,
                    job_id,
                ),
            )

    def mark_failed(self, job_id: str, *, error_message: str) -> None:
        """Mark a job failed with a persisted error message."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                """
                UPDATE jobs
                SET status = ?, error_message = ?, completed_at = ?
                WHERE id = ?
                """,
                (AppConstants.JOB_STATUS_FAILED, error_message, now, job_id),
            )

    def create_failed_job(
        self,
        *,
        job_id: str,
        filepath: str,
        config_json: str,
        error_message: str,
        stage: str,
        output_filepath: str | None = None,
        created_by_name: str = AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME,
        lane: str = AppConstants.JOB_LANE_MEDIA,
    ) -> dict[str, Any]:
        """Insert a terminal failed job directly into Jobs History (e.g., Automation destination conflict)."""
        now = utc_now_iso()
        resolved_lane = normalize_job_lane(lane)
        author_name = (
            created_by_name.strip()
            if isinstance(created_by_name, str) and created_by_name.strip()
            else AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME
        )
        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    id, filepath, output_filepath, status, config_json,
                    stage, progress, warnings_json, error_message,
                    created_at, completed_at, created_by_user_id, created_by_name, batch_id, lane
                )
                VALUES (?, ?, ?, ?, ?, ?, 0, NULL, ?, ?, ?, NULL, ?, NULL, ?)
                """,
                (
                    job_id,
                    filepath,
                    output_filepath,
                    AppConstants.JOB_STATUS_FAILED,
                    config_json,
                    stage,
                    error_message,
                    now,
                    now,
                    author_name,
                    resolved_lane,
                ),
            )
            row = conn.execute(
                "SELECT * FROM jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
        assert row is not None
        return dict(row)

    def mark_cancelled(
        self,
        job_id: str,
        *,
        error_message: str = AppConstants.CANCELLED_BY_USER_MESSAGE,
    ) -> bool:
        """Mark a queued or running job cancelled; returns True if updated."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE jobs
                SET status = ?, error_message = ?, completed_at = ?
                WHERE id = ? AND status IN (?, ?)
                """,
                (
                    AppConstants.JOB_STATUS_CANCELLED,
                    error_message,
                    now,
                    job_id,
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                ),
            )
            return cursor.rowcount > 0



    def fail_stale_running_jobs(
        self,
        error_message: str = AppConstants.CRASH_RECOVERY_ERROR_MESSAGE,
    ) -> int:
        """Mark any leftover `running` jobs as `failed` after a container restart."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE jobs
                SET status = ?, error_message = ?, completed_at = ?
                WHERE status = ?
                """,
                (
                    AppConstants.JOB_STATUS_FAILED,
                    error_message,
                    now,
                    AppConstants.JOB_STATUS_RUNNING,
                ),
            )
            return int(cursor.rowcount)

    def list_active(self) -> list[dict[str, Any]]:
        """Return all currently running jobs ordered (`media` lane first, then `io`)."""
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT {self._JOB_COLUMNS}
                FROM jobs
                WHERE status = ?
                ORDER BY CASE WHEN lane = ? THEN 0 ELSE 1 END, created_at ASC, rowid ASC
                """,
                (AppConstants.JOB_STATUS_RUNNING, AppConstants.JOB_LANE_MEDIA),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_active(self) -> dict[str, Any] | None:
        """Return the primary currently running job, if any."""
        active_rows = self.list_active()
        return active_rows[0] if active_rows else None

    def list_queued(self) -> list[dict[str, Any]]:
        """Return all queued jobs in FIFO execution order."""
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT {self._JOB_COLUMNS}
                FROM jobs
                WHERE status = ?
                ORDER BY created_at ASC, rowid ASC
                """,
                (AppConstants.JOB_STATUS_QUEUED,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_history(
        self, limit: int = AppConstants.JOB_HISTORY_LIMIT
    ) -> list[dict[str, Any]]:
        """Return completed, failed, and cancelled jobs newest first."""
        safe_limit = max(1, min(AppConstants.MAX_PAGE_LIMIT, limit))
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT {self._JOB_COLUMNS}
                FROM jobs
                WHERE status IN (?, ?, ?)
                ORDER BY COALESCE(completed_at, created_at) DESC, rowid DESC
                LIMIT ?
                """,
                (
                    AppConstants.JOB_STATUS_COMPLETED,
                    AppConstants.JOB_STATUS_FAILED,
                    AppConstants.JOB_STATUS_CANCELLED,
                    safe_limit,
                ),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_history_item(self, job_id: str) -> bool:
        """Delete one terminal job history row (`completed`/`failed`/`cancelled`)."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                DELETE FROM jobs
                WHERE id = ? AND status IN (?, ?, ?)
                """,
                (
                    job_id,
                    AppConstants.JOB_STATUS_COMPLETED,
                    AppConstants.JOB_STATUS_FAILED,
                    AppConstants.JOB_STATUS_CANCELLED,
                ),
            )
            return cursor.rowcount > 0



    def clear_history(self) -> int:
        """Delete all terminal job history rows while preserving queued/running jobs."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                DELETE FROM jobs
                WHERE status IN (?, ?, ?)
                """,
                (
                    AppConstants.JOB_STATUS_COMPLETED,
                    AppConstants.JOB_STATUS_FAILED,
                    AppConstants.JOB_STATUS_CANCELLED,
                ),
            )
            return int(cursor.rowcount)

    def count_terminal_jobs(self) -> int:
        """Return count of completed, failed, and cancelled job rows."""
        with self._db.connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) AS cnt
                FROM jobs
                WHERE status IN (?, ?, ?)
                """,
                (
                    AppConstants.JOB_STATUS_COMPLETED,
                    AppConstants.JOB_STATUS_FAILED,
                    AppConstants.JOB_STATUS_CANCELLED,
                ),
            ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def prune_terminal_jobs_older_than(self, cutoff_iso: str) -> int:
        """Delete terminal job rows older than `cutoff_iso`, never touching active/queued."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                DELETE FROM jobs
                WHERE status IN (?, ?, ?)
                  AND COALESCE(completed_at, created_at) < ?
                """,
                (
                    AppConstants.JOB_STATUS_COMPLETED,
                    AppConstants.JOB_STATUS_FAILED,
                    AppConstants.JOB_STATUS_CANCELLED,
                    cutoff_iso,
                ),
            )
            return int(cursor.rowcount)

    def list_active_and_queued_configs(self) -> list[str]:
        """Return config_json payloads for all queued and running jobs."""
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT config_json
                FROM jobs
                WHERE status IN (?, ?)
                """,
                (
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                ),
            ).fetchall()
        return [str(row["config_json"]) for row in rows if row["config_json"]]

    def list_recent(
        self, limit: int = AppConstants.DEFAULT_RECENT_JOBS_LIMIT
    ) -> list[dict[str, Any]]:
        """Return most recent jobs ordered by creation time descending."""
        safe_limit = max(1, min(AppConstants.MAX_PAGE_LIMIT, limit))
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, filepath, output_filepath, status, stage, progress,
                       error_message, created_at, completed_at, created_by_name, batch_id
                FROM jobs
                ORDER BY created_at DESC, rowid DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
        return [dict(row) for row in rows]


class TemplateRepository:
    """SQLite persistence for user-saved reusable batch/editor templates."""

    _TEMPLATE_COLUMNS: str = """
        id, name, description, rule_json, created_at, updated_at
    """

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def list_templates(self) -> list[dict[str, Any]]:
        """Return all user-created templates ordered by name ascending."""
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT {self._TEMPLATE_COLUMNS}
                FROM job_templates
                ORDER BY name COLLATE NOCASE ASC, id ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_by_id(self, template_id: int) -> dict[str, Any] | None:
        """Fetch one user template by integer primary key."""
        with self._db.connect() as conn:
            row = conn.execute(
                f"SELECT {self._TEMPLATE_COLUMNS} FROM job_templates WHERE id = ?",
                (template_id,),
            ).fetchone()
        return None if row is None else dict(row)

    def create_template(
        self,
        *,
        name: str,
        description: str,
        rule_json: str,
    ) -> dict[str, Any]:
        """Insert a new user template and return the created row."""
        now = utc_now_iso()
        clean_name = name.strip()
        clean_desc = description.strip()
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO job_templates (name, description, rule_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_name, clean_desc, rule_json, now, now),
            )
            row = conn.execute(
                f"SELECT {self._TEMPLATE_COLUMNS} FROM job_templates WHERE id = ?",
                (int(cursor.lastrowid),),
            ).fetchone()
        assert row is not None
        return dict(row)

    def update_template(
        self,
        template_id: int,
        *,
        name: str,
        description: str,
        rule_json: str,
    ) -> dict[str, Any] | None:
        """Update an existing user template and return the updated row, or None."""
        now = utc_now_iso()
        clean_name = name.strip()
        clean_desc = description.strip()
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE job_templates
                SET name = ?, description = ?, rule_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (clean_name, clean_desc, rule_json, now, template_id),
            )
            if cursor.rowcount == 0:
                return None
            row = conn.execute(
                f"SELECT {self._TEMPLATE_COLUMNS} FROM job_templates WHERE id = ?",
                (template_id,),
            ).fetchone()
        return None if row is None else dict(row)

    def delete_template(self, template_id: int) -> bool:
        """Delete a user template by ID; returns True if deleted."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM job_templates WHERE id = ?",
                (template_id,),
            )
            return cursor.rowcount > 0



class AuthRepository:
    """SQLite persistence for local users and hashed session tokens."""

    _USER_COLUMNS: str = """
        id, username, display_name, password_hash, role,
        is_anonymous, preferences_json, created_at
    """

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def get_or_create_anonymous_user(self) -> dict[str, Any]:
        """Return the built-in Anonymous user record, creating it idempotently."""
        with self._db.connect() as conn:
            row = conn.execute(
                f"SELECT {self._USER_COLUMNS} FROM users WHERE is_anonymous = 1 LIMIT 1"
            ).fetchone()
            if row is not None:
                return dict(row)

            now = utc_now_iso()
            conn.execute(
                """
                INSERT OR IGNORE INTO users (
                    username, display_name, password_hash, role,
                    is_anonymous, preferences_json, created_at
                )
                VALUES (?, ?, '', ?, 1, '{}', ?)
                """,
                (
                    AppConstants.AUTH_ANONYMOUS_USERNAME,
                    AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME,
                    AppConstants.AUTH_ROLE_ADMIN,
                    now,
                ),
            )
            created = conn.execute(
                f"SELECT {self._USER_COLUMNS} FROM users WHERE is_anonymous = 1 LIMIT 1"
            ).fetchone()
        assert created is not None
        return dict(created)

    def create_user(
        self,
        *,
        username: str,
        display_name: str,
        password_hash: str,
        role: str = AppConstants.AUTH_ROLE_ADMIN,
        preferences_json: str = "{}",
    ) -> dict[str, Any]:
        """Insert a new non-anonymous local user and return the row."""
        now = utc_now_iso()
        normalized_username = username.strip().lower()
        clean_display = display_name.strip() or normalized_username
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (
                    username, display_name, password_hash, role,
                    is_anonymous, preferences_json, created_at
                )
                VALUES (?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    normalized_username,
                    clean_display,
                    password_hash,
                    role,
                    preferences_json,
                    now,
                ),
            )
            row = conn.execute(
                f"SELECT {self._USER_COLUMNS} FROM users WHERE id = ?",
                (int(cursor.lastrowid),),
            ).fetchone()
        assert row is not None
        return dict(row)

    def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        """Fetch one user by primary key."""
        with self._db.connect() as conn:
            row = conn.execute(
                f"SELECT {self._USER_COLUMNS} FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return None if row is None else dict(row)

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        """Fetch one non-anonymous user by lowercase username."""
        normalized = username.strip().lower()
        if not normalized:
            return None
        with self._db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT {self._USER_COLUMNS}
                FROM users
                WHERE username = ? AND is_anonymous = 0
                LIMIT 1
                """,
                (normalized,),
            ).fetchone()
        return None if row is None else dict(row)

    def list_local_users(self) -> list[dict[str, Any]]:
        """List all non-anonymous local accounts ordered by creation time."""
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT {self._USER_COLUMNS}
                FROM users
                WHERE is_anonymous = 0
                ORDER BY created_at ASC, id ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def count_local_users(self) -> int:
        """Return number of non-anonymous local accounts."""
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM users WHERE is_anonymous = 0"
            ).fetchone()
        return int(row["cnt"]) if row is not None else 0

    def update_password_hash(self, user_id: int, password_hash: str) -> bool:
        """Update a local user's scrypt password hash."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ? AND is_anonymous = 0",
                (password_hash, user_id),
            )
            return cursor.rowcount > 0



    def get_user_preferences_json(self, user_id: int) -> str:
        """Return stored preferences_json for `user_id`, defaulting to '{}'."""
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT preferences_json FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        if row is None or not row["preferences_json"]:
            return "{}"
        return str(row["preferences_json"])

    def set_user_preferences_json(self, user_id: int, preferences_json: str) -> bool:
        """Persist updated preferences_json for `user_id`."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                "UPDATE users SET preferences_json = ? WHERE id = ?",
                (preferences_json, user_id),
            )
            return cursor.rowcount > 0



    def delete_user(self, user_id: int) -> bool:
        """Delete a non-anonymous user (cascading its sessions)."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM users WHERE id = ? AND is_anonymous = 0",
                (user_id,),
            )
            return cursor.rowcount > 0



    def create_session(
        self,
        *,
        token_hash: str,
        user_id: int,
        expires_at: str,
    ) -> None:
        """Store a new hashed session token in SQLite."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (token_hash, user_id, expires_at, created_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (token_hash, user_id, expires_at, now, now),
            )

    def get_session_with_user(self, token_hash: str) -> dict[str, Any] | None:
        """Return joined session + user row for a hashed token, or None."""
        with self._db.connect() as conn:
            row = conn.execute(
                """
                SELECT
                    s.token_hash, s.user_id, s.expires_at, s.created_at AS session_created_at,
                    s.last_seen_at,
                    u.id, u.username, u.display_name, u.password_hash, u.role,
                    u.is_anonymous, u.preferences_json, u.created_at
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token_hash = ? AND u.is_anonymous = 0
                LIMIT 1
                """,
                (token_hash,),
            ).fetchone()
        return None if row is None else dict(row)

    def touch_session(self, token_hash: str, new_expires_at: str) -> None:
        """Extend sliding session expiry and update last_seen_at."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                """
                UPDATE sessions
                SET expires_at = ?, last_seen_at = ?
                WHERE token_hash = ?
                """,
                (new_expires_at, now, token_hash),
            )

    def delete_session(self, token_hash: str) -> None:
        """Revoke a single session token."""
        with self._db.connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))

    def delete_all_sessions(self) -> int:
        """Revoke all active sessions."""
        with self._db.connect() as conn:
            cursor = conn.execute("DELETE FROM sessions")
            return int(cursor.rowcount)

    def delete_expired_sessions(self, now_iso: str) -> int:
        """Prune sessions whose expires_at is in the past."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM sessions WHERE expires_at <= ?",
                (now_iso,),
            )
            return int(cursor.rowcount)

    def create_api_key(
        self,
        *,
        user_id: int,
        name: str,
        key_prefix: str,
        key_hash: str,
    ) -> dict[str, Any]:
        """Store a new hashed API key for a user and return the row with creator name."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO api_keys (user_id, name, key_prefix, key_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, name, key_prefix, key_hash, now),
            )
            row = conn.execute(
                """
                SELECT
                    k.id, k.user_id, k.name, k.key_prefix, k.created_at, k.last_used_at,
                    COALESCE(u.display_name, u.username, 'Admin') AS creator_name
                FROM api_keys k
                LEFT JOIN users u ON u.id = k.user_id
                WHERE k.id = ?
                """,
                (int(cursor.lastrowid),),
            ).fetchone()
        assert row is not None
        return dict(row)

    def list_api_keys(self, user_id: int) -> list[dict[str, Any]]:
        """Return all active API keys for a specific user ordered by creation descending with creator name."""
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    k.id, k.user_id, k.name, k.key_prefix, k.created_at, k.last_used_at,
                    COALESCE(u.display_name, u.username, 'Admin') AS creator_name
                FROM api_keys k
                LEFT JOIN users u ON u.id = k.user_id
                WHERE k.user_id = ?
                ORDER BY k.created_at DESC, k.id DESC
                """,
                (user_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_api_key_with_user(self, key_hash: str) -> dict[str, Any] | None:
        """Return joined api_key + user record for a hashed token."""
        with self._db.connect() as conn:
            row = conn.execute(
                """
                SELECT
                    k.id AS api_key_id, k.name AS api_key_name, k.key_prefix,
                    k.created_at AS api_key_created_at, k.last_used_at,
                    u.id, u.username, u.display_name, u.password_hash, u.role,
                    u.is_anonymous, u.preferences_json, u.created_at
                FROM api_keys k
                JOIN users u ON u.id = k.user_id
                WHERE k.key_hash = ? AND u.is_anonymous = 0
                LIMIT 1
                """,
                (key_hash,),
            ).fetchone()
        return None if row is None else dict(row)

    def touch_api_key(self, api_key_id: int) -> None:
        """Update last_used_at timestamp on successful API key authentication."""
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                "UPDATE api_keys SET last_used_at = ? WHERE id = ?",
                (now, api_key_id),
            )

    def delete_api_key(self, api_key_id: int, user_id: int) -> bool:
        """Delete an API key belonging to a specific user."""
        with self._db.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM api_keys WHERE id = ? AND user_id = ?",
                (api_key_id, user_id),
            )
            return cursor.rowcount > 0


class InboxRuleRepository:
    """SQLite persistence for Watch-Folder Auto-Processing (Inbox Rules) and run ledger."""

    _RULE_COLUMNS = (
        "r.id, r.name, r.folder_path, r.include_subfolders, r.template_id, "
        "r.enabled, r.min_settle_sec, r.min_file_size_mb, r.include_extensions, "
        "r.exclude_globs, r.collision_policy, r.output_mode_override, "
        "r.destination_folder_override, r.delete_original_override, "
        "r.last_triggered_at, r.created_at, r.updated_at, "
        "t.name AS template_name, t.rule_json AS template_rule_json, "
        "t.updated_at AS template_updated_at"
    )

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    @staticmethod
    def _decode_json_list(raw: str | None, default: tuple[str, ...]) -> list[str]:
        if not raw:
            return list(default)
        try:
            parsed = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            return list(default)
        return [str(x) for x in parsed] if isinstance(parsed, list) else list(default)

    @classmethod
    def _hydrate_rule(cls, row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        d = dict(row)
        d["include_subfolders"] = bool(d.get("include_subfolders"))
        d["enabled"] = bool(d.get("enabled"))
        d["include_extensions"] = cls._decode_json_list(
            d.get("include_extensions"), AppConstants.INBOX_DEFAULT_EXTENSIONS
        )
        d["exclude_globs"] = cls._decode_json_list(
            d.get("exclude_globs"), AppConstants.INBOX_DEFAULT_EXCLUDE_GLOBS
        )
        raw_del = d.get("delete_original_override")
        d["delete_original_override"] = None if raw_del is None else bool(raw_del)
        return d

    def list_rules(self, *, enabled_only: bool = False) -> list[dict[str, Any]]:
        where = "WHERE r.enabled = 1" if enabled_only else ""
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT {self._RULE_COLUMNS}
                FROM inbox_rules r
                JOIN job_templates t ON t.id = r.template_id
                {where}
                ORDER BY r.folder_path ASC, r.id ASC
                """
            ).fetchall()
        return [hydrated for r in rows if (hydrated := self._hydrate_rule(r)) is not None]

    def get_by_id(self, rule_id: int) -> dict[str, Any] | None:
        with self._db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT {self._RULE_COLUMNS}
                FROM inbox_rules r
                JOIN job_templates t ON t.id = r.template_id
                WHERE r.id = ?
                """,
                (int(rule_id),),
            ).fetchone()
        return self._hydrate_rule(row)

    def get_by_folder(self, folder_path: str) -> dict[str, Any] | None:
        with self._db.connect() as conn:
            row = conn.execute(
                f"""
                SELECT {self._RULE_COLUMNS}
                FROM inbox_rules r
                JOIN job_templates t ON t.id = r.template_id
                WHERE r.folder_path = ?
                """,
                (folder_path,),
            ).fetchone()
        return self._hydrate_rule(row)

    def list_by_template_id(self, template_id: int) -> list[dict[str, Any]]:
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT {self._RULE_COLUMNS}
                FROM inbox_rules r
                JOIN job_templates t ON t.id = r.template_id
                WHERE r.template_id = ?
                ORDER BY r.folder_path ASC, r.id ASC
                """,
                (int(template_id),),
            ).fetchall()
        return [hydrated for r in rows if (hydrated := self._hydrate_rule(r)) is not None]

    def create_rule(
        self,
        *,
        name: str,
        folder_path: str,
        template_id: int,
        include_subfolders: bool = False,
        enabled: bool = True,
        min_settle_sec: int = AppConstants.INBOX_DEFAULT_SETTLE_SEC,
        min_file_size_mb: int = AppConstants.INBOX_MIN_FILE_SIZE_MB_DEFAULT,
        include_extensions: list[str] | tuple[str, ...] = AppConstants.INBOX_DEFAULT_EXTENSIONS,
        exclude_globs: list[str] | tuple[str, ...] = AppConstants.INBOX_DEFAULT_EXCLUDE_GLOBS,
        collision_policy: str = AppConstants.INBOX_COLLISION_SKIP,
        output_mode_override: str | None = None,
        destination_folder_override: str | None = None,
        delete_original_override: bool | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        del_override_int = (
            None
            if delete_original_override is None
            else (1 if delete_original_override else 0)
        )
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO inbox_rules (
                    name, folder_path, include_subfolders, template_id, enabled,
                    min_settle_sec, min_file_size_mb, include_extensions,
                    exclude_globs, collision_policy, output_mode_override,
                    destination_folder_override, delete_original_override,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    folder_path,
                    1 if include_subfolders else 0,
                    int(template_id),
                    1 if enabled else 0,
                    int(min_settle_sec),
                    int(min_file_size_mb),
                    json.dumps(list(include_extensions)),
                    json.dumps(list(exclude_globs)),
                    collision_policy,
                    output_mode_override,
                    destination_folder_override,
                    del_override_int,
                    now,
                    now,
                ),
            )
            rule_id = int(cursor.lastrowid)
        created = self.get_by_id(rule_id)
        assert created is not None
        return created

    def update_rule(
        self,
        rule_id: int,
        *,
        name: str,
        folder_path: str,
        include_subfolders: bool,
        template_id: int,
        enabled: bool,
        min_settle_sec: int,
        min_file_size_mb: int,
        include_extensions: list[str],
        exclude_globs: list[str],
        collision_policy: str,
        output_mode_override: str | None = None,
        destination_folder_override: str | None = None,
        delete_original_override: bool | None = None,
    ) -> dict[str, Any] | None:
        now = utc_now_iso()
        del_override_int = (
            None
            if delete_original_override is None
            else (1 if delete_original_override else 0)
        )
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE inbox_rules
                SET name = ?,
                    folder_path = ?,
                    include_subfolders = ?,
                    template_id = ?,
                    enabled = ?,
                    min_settle_sec = ?,
                    min_file_size_mb = ?,
                    include_extensions = ?,
                    exclude_globs = ?,
                    collision_policy = ?,
                    output_mode_override = ?,
                    destination_folder_override = ?,
                    delete_original_override = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    name,
                    folder_path,
                    1 if include_subfolders else 0,
                    int(template_id),
                    1 if enabled else 0,
                    int(min_settle_sec),
                    int(min_file_size_mb),
                    json.dumps(list(include_extensions)),
                    json.dumps(list(exclude_globs)),
                    collision_policy,
                    output_mode_override,
                    destination_folder_override,
                    del_override_int,
                    now,
                    int(rule_id),
                ),
            )
            if cursor.rowcount == 0:
                return None
        return self.get_by_id(rule_id)

    def toggle_enabled(self, rule_id: int, enabled: bool) -> dict[str, Any] | None:
        now = utc_now_iso()
        with self._db.connect() as conn:
            cursor = conn.execute(
                "UPDATE inbox_rules SET enabled = ?, updated_at = ? WHERE id = ?",
                (1 if enabled else 0, now, int(rule_id)),
            )
            if cursor.rowcount == 0:
                return None
        return self.get_by_id(rule_id)

    def touch_last_triggered(self, rule_id: int) -> None:
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                "UPDATE inbox_rules SET last_triggered_at = ? WHERE id = ?",
                (now, int(rule_id)),
            )

    def delete_rule(self, rule_id: int) -> bool:
        with self._db.connect() as conn:
            conn.execute("DELETE FROM inbox_rule_runs WHERE rule_id = ?", (int(rule_id),))
            cursor = conn.execute("DELETE FROM inbox_rules WHERE id = ?", (int(rule_id),))
            return cursor.rowcount > 0

    def record_run(
        self,
        *,
        rule_id: int,
        filepath: str,
        filename: str,
        size_bytes: int,
        mtime: float,
        template_updated_at: str,
        outcome: str,
        reason: str | None = None,
        job_id: str | None = None,
    ) -> int:
        now = utc_now_iso()
        with self._db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO inbox_rule_runs (
                    rule_id, filepath, filename, size_bytes, mtime,
                    template_updated_at, outcome, reason, job_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(rule_id),
                    filepath,
                    filename,
                    int(size_bytes),
                    float(mtime),
                    str(template_updated_at or ""),
                    outcome,
                    reason,
                    job_id,
                    now,
                ),
            )
            return int(cursor.lastrowid)

    def record_baseline_files(
        self,
        rule_id: int,
        media_rows: list[dict[str, Any]],
        template_updated_at: str,
    ) -> int:
        """Snapshot currently indexed files as `baseline_ignored` so existing files aren't auto-queued."""
        if not media_rows:
            return 0
        now = utc_now_iso()
        rows_to_insert = [
            (
                int(rule_id),
                str(r["filepath"]),
                str(r["filename"]),
                int(r.get("size_bytes") or 0),
                float(r.get("mtime") or 0.0),
                str(template_updated_at or ""),
                AppConstants.INBOX_OUTCOME_BASELINE,
                "Existing file when rule was created",
                None,
                now,
            )
            for r in media_rows
        ]
        with self._db.connect() as conn:
            conn.executemany(
                """
                INSERT INTO inbox_rule_runs (
                    rule_id, filepath, filename, size_bytes, mtime,
                    template_updated_at, outcome, reason, job_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows_to_insert,
            )
        return len(rows_to_insert)

    def has_recorded_fingerprint(
        self,
        *,
        rule_id: int,
        filepath: str,
        size_bytes: int,
        mtime: float,
        template_updated_at: str,
    ) -> bool:
        """Return True if this exact file content was already recorded (baseline/output/processed).

        Note: `baseline_ignored` and `output_of_rule` match regardless of later template edits
        so editing a template never retroactively triggers pre-existing baseline files or prior
        outputs. Other outcomes (`queued`, `skipped`, `conflict`, `ignored_filter`, `error`)
        match per `template_updated_at`.
        """
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT size_bytes, mtime, template_updated_at, outcome
                FROM inbox_rule_runs
                WHERE rule_id = ? AND filepath = ? AND fingerprint_active = 1
                """,
                (int(rule_id), filepath),
            ).fetchall()
        for r in rows:
            if int(r["size_bytes"]) != int(size_bytes):
                continue
            if abs(float(r["mtime"]) - float(mtime)) > AppConstants.MTIME_TOLERANCE_SEC:
                continue
            outcome = str(r["outcome"])
            if outcome in (
                AppConstants.INBOX_OUTCOME_BASELINE,
                AppConstants.INBOX_OUTCOME_OUTPUT,
            ):
                return True
            if str(r["template_updated_at"] or "") == str(template_updated_at or ""):
                return True
        return False

    def list_runs(
        self,
        rule_id: int,
        *,
        limit: int = AppConstants.INBOX_RUNS_DEFAULT_PAGE_LIMIT,
        include_internal: bool = False,
    ) -> list[dict[str, Any]]:
        """Return recent activity log entries for `rule_id`."""
        filter_clause = (
            ""
            if include_internal
            else "AND outcome NOT IN (?, ?)"
        )
        params: list[Any] = [int(rule_id)]
        if not include_internal:
            params.extend(
                [AppConstants.INBOX_OUTCOME_BASELINE, AppConstants.INBOX_OUTCOME_OUTPUT]
            )
        params.append(max(1, min(int(limit), AppConstants.INBOX_RUN_HISTORY_LIMIT)))
        with self._db.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT id, rule_id, filepath, filename, size_bytes, mtime,
                       template_updated_at, outcome, reason, job_id, created_at
                FROM inbox_rule_runs
                WHERE rule_id = ?
                {filter_clause}
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                tuple(params),
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _empty_stats() -> dict[str, int]:
        return {
            "queued": 0,
            "skipped": 0,
            "conflict": 0,
            "ignored_filter": 0,
            "error": 0,
        }

    def get_rule_stats(self, rule_id: int) -> dict[str, int]:
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT outcome, COUNT(*) AS cnt
                FROM inbox_rule_runs
                WHERE rule_id = ?
                GROUP BY outcome
                """,
                (int(rule_id),),
            ).fetchall()
        counts = {str(r["outcome"]): int(r["cnt"]) for r in rows}
        return {
            "queued": counts.get(AppConstants.INBOX_OUTCOME_QUEUED, 0),
            "skipped": counts.get(AppConstants.INBOX_OUTCOME_SKIPPED, 0),
            "conflict": counts.get(AppConstants.INBOX_OUTCOME_CONFLICT, 0),
            "ignored_filter": counts.get(AppConstants.INBOX_OUTCOME_IGNORED_FILTER, 0),
            "error": counts.get(AppConstants.INBOX_OUTCOME_ERROR, 0),
        }

    def get_all_rule_stats(self) -> dict[int, dict[str, int]]:
        """Return aggregate outcome counts for all Inbox Rules in a single SQL query (no N+1)."""
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT rule_id, outcome, COUNT(*) AS cnt
                FROM inbox_rule_runs
                GROUP BY rule_id, outcome
                """
            ).fetchall()
        result: dict[int, dict[str, int]] = {}
        tracked = {
            AppConstants.INBOX_OUTCOME_QUEUED: "queued",
            AppConstants.INBOX_OUTCOME_SKIPPED: "skipped",
            AppConstants.INBOX_OUTCOME_CONFLICT: "conflict",
            AppConstants.INBOX_OUTCOME_IGNORED_FILTER: "ignored_filter",
            AppConstants.INBOX_OUTCOME_ERROR: "error",
        }
        for r in rows:
            rid = int(r["rule_id"])
            bucket = result.setdefault(rid, self._empty_stats())
            key = tracked.get(str(r["outcome"]))
            if key is not None:
                bucket[key] = int(r["cnt"])
        return result

    def get_latest_visible_runs_by_rule(self) -> dict[int, dict[str, Any]]:
        """Return the most recent visible (non-internal) activity entry per rule in a single query."""
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT r.rule_id, r.filename, r.outcome, r.created_at
                FROM inbox_rule_runs r
                INNER JOIN (
                    SELECT rule_id, MAX(id) AS max_id
                    FROM inbox_rule_runs
                    WHERE outcome NOT IN (?, ?)
                    GROUP BY rule_id
                ) latest ON latest.max_id = r.id
                """,
                (AppConstants.INBOX_OUTCOME_BASELINE, AppConstants.INBOX_OUTCOME_OUTPUT),
            ).fetchall()
        return {int(r["rule_id"]): dict(r) for r in rows}

    def get_rule_id_for_job(self, job_id: str | None) -> int | None:
        """Return the originating `rule_id` for an automation-queued `job_id`, or None for manual jobs."""
        if not job_id:
            return None
        with self._db.connect() as conn:
            row = conn.execute(
                """
                SELECT rule_id
                FROM inbox_rule_runs
                WHERE job_id = ? AND outcome = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (str(job_id), AppConstants.INBOX_OUTCOME_QUEUED),
            ).fetchone()
        return int(row["rule_id"]) if row is not None else None

    def rewrite_folder_prefix(
        self,
        old_display_folder: str,
        new_display_folder: str,
    ) -> int:
        """Update `folder_path` and `destination_folder_override` when a watched/dest folder is renamed/moved."""
        old_norm = f"/{old_display_folder.strip('/')}"
        new_norm = f"/{new_display_folder.strip('/')}"
        if old_norm == "/" or old_norm == new_norm:
            return 0

        def _rewrite_one(path: str) -> str:
            if path == old_norm:
                return new_norm
            if path.startswith(f"{old_norm}/"):
                return f"{new_norm}{path[len(old_norm):]}"
            return path

        now = utc_now_iso()
        changed = 0
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT id, folder_path, destination_folder_override FROM inbox_rules"
            ).fetchall()
            existing_folders = {str(r["folder_path"]) for r in rows}
            for r in rows:
                rid = int(r["id"])
                old_fp = str(r["folder_path"])
                old_dest = r["destination_folder_override"]
                new_fp = _rewrite_one(old_fp)
                new_dest = _rewrite_one(str(old_dest)) if old_dest else old_dest
                if new_fp == old_fp and new_dest == old_dest:
                    continue
                if new_fp != old_fp and new_fp in existing_folders:
                    # Skip folder_path rewrite if another rule already owns the target folder
                    new_fp = old_fp
                if new_fp == old_fp and new_dest == old_dest:
                    continue
                conn.execute(
                    """
                    UPDATE inbox_rules
                    SET folder_path = ?, destination_folder_override = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (new_fp, new_dest, now, rid),
                )
                if new_fp != old_fp:
                    existing_folders.discard(old_fp)
                    existing_folders.add(new_fp)
                changed += 1
        return changed

    def list_untracked_ready_media_for_rule(
        self,
        *,
        rule_id: int,
        folder_path: str,
        include_subfolders: bool,
        template_updated_at: str,
        limit: int = AppConstants.INBOX_RECONCILE_MAX_FILES_PER_RULE,
    ) -> list[dict[str, Any]]:
        """Return ready `media_files` in rule scope with NO active fingerprint and NO active job.

        Used by startup & periodic reconciliation sweeps to recover stranded files after
        restarts, crashes, offline drops, or OS watcher queue overflows without touching
        baselined, already-processed, or active-job files.
        """
        norm = f"/{folder_path.strip('/')}" if folder_path.strip("/") else "/"
        if norm == "/":
            return []
        safe_limit = max(1, int(limit))
        with self._db.connect() as conn:
            if not include_subfolders:
                media_rows = conn.execute(
                    """
                    SELECT m.*
                    FROM media_files m
                    WHERE m.folder = ?
                      AND COALESCE(m.scan_status, ?) = ?
                      AND m.filepath NOT IN (
                          SELECT filepath FROM jobs WHERE status IN (?, ?)
                      )
                    ORDER BY m.mtime ASC, m.id ASC
                    LIMIT ?
                    """,
                    (
                        norm,
                        AppConstants.FILE_SCAN_STATUS_READY,
                        AppConstants.FILE_SCAN_STATUS_READY,
                        AppConstants.JOB_STATUS_QUEUED,
                        AppConstants.JOB_STATUS_RUNNING,
                        safe_limit,
                    ),
                ).fetchall()
            else:
                escaped = norm.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                media_rows = conn.execute(
                    """
                    SELECT m.*
                    FROM media_files m
                    WHERE (m.folder = ? OR m.folder LIKE ? ESCAPE '\\')
                      AND COALESCE(m.scan_status, ?) = ?
                      AND m.filepath NOT IN (
                          SELECT filepath FROM jobs WHERE status IN (?, ?)
                      )
                    ORDER BY m.mtime ASC, m.id ASC
                    LIMIT ?
                    """,
                    (
                        norm,
                        f"{escaped}/%",
                        AppConstants.FILE_SCAN_STATUS_READY,
                        AppConstants.FILE_SCAN_STATUS_READY,
                        AppConstants.JOB_STATUS_QUEUED,
                        AppConstants.JOB_STATUS_RUNNING,
                        safe_limit,
                    ),
                ).fetchall()

            if not media_rows:
                return []

            fp_rows = conn.execute(
                """
                SELECT filepath, size_bytes, mtime, template_updated_at, outcome
                FROM inbox_rule_runs
                WHERE rule_id = ? AND fingerprint_active = 1
                """,
                (int(rule_id),),
            ).fetchall()

        fingerprints_by_path: dict[str, list[dict[str, Any]]] = {}
        for r in fp_rows:
            fingerprints_by_path.setdefault(str(r["filepath"]), []).append(dict(r))

        untracked: list[dict[str, Any]] = []
        tpl_ts = str(template_updated_at or "")
        for m in media_rows:
            m_dict = dict(m)
            rel_fp = str(m_dict["filepath"])
            size_now = int(m_dict.get("size_bytes") or 0)
            mtime_now = float(m_dict.get("mtime") or 0.0)
            matched = False
            for fp in fingerprints_by_path.get(rel_fp, ()):
                if int(fp["size_bytes"]) != size_now:
                    continue
                if abs(float(fp["mtime"]) - mtime_now) > AppConstants.MTIME_TOLERANCE_SEC:
                    continue
                outcome = str(fp["outcome"])
                if outcome in (
                    AppConstants.INBOX_OUTCOME_BASELINE,
                    AppConstants.INBOX_OUTCOME_OUTPUT,
                ):
                    matched = True
                    break
                if str(fp.get("template_updated_at") or "") == tpl_ts:
                    matched = True
                    break
            if not matched:
                untracked.append(m_dict)
        return untracked

    def prune_old_runs(
        self,
        rule_id: int,
        *,
        keep_latest: int = AppConstants.INBOX_RUN_HISTORY_LIMIT,
    ) -> int:
        """Safely prune stale run rows WITHOUT evicting active fingerprints (Guardrail #1).

        Never deletes:
        - Any `baseline_ignored` or `output_of_rule` row whose filepath is still in `media_files`.
        - The latest run row per `(rule_id, filepath)` for any filepath still in `media_files`.
        - Any row linked to a currently `queued` or `running` job (preserves origin_rule_id lineage
          under 200+ file backlogs).

        Prunes ONLY:
        1. Superseded older non-protected rows for the same `(rule_id, filepath)`.
        2. Excess rows for filepaths no longer in `media_files` beyond `keep_latest`.
        """
        deleted = 0
        with self._db.connect() as conn:
            # 1. Remove superseded older rows for the same (rule_id, filepath) while preserving
            #    baseline_ignored / output_of_rule, active jobs, and the newest row per file.
            c1 = conn.execute(
                """
                DELETE FROM inbox_rule_runs
                WHERE rule_id = ?
                  AND outcome NOT IN (?, ?)
                  AND (
                      job_id IS NULL
                      OR job_id NOT IN (
                          SELECT id FROM jobs WHERE status IN (?, ?)
                      )
                  )
                  AND id NOT IN (
                      SELECT MAX(id)
                      FROM inbox_rule_runs
                      WHERE rule_id = ?
                      GROUP BY filepath
                  )
                """,
                (
                    int(rule_id),
                    AppConstants.INBOX_OUTCOME_BASELINE,
                    AppConstants.INBOX_OUTCOME_OUTPUT,
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                    int(rule_id),
                ),
            )
            deleted += int(c1.rowcount)

            # 2. Remove excess rows ONLY for filepaths that no longer exist in media_files
            #    and are NOT linked to an active/queued job
            c2 = conn.execute(
                """
                DELETE FROM inbox_rule_runs
                WHERE rule_id = ?
                  AND filepath NOT IN (SELECT filepath FROM media_files)
                  AND (
                      job_id IS NULL
                      OR job_id NOT IN (
                          SELECT id FROM jobs WHERE status IN (?, ?)
                      )
                  )
                  AND id NOT IN (
                      SELECT id
                      FROM inbox_rule_runs
                      WHERE rule_id = ?
                      ORDER BY created_at DESC, id DESC
                      LIMIT ?
                  )
                """,
                (
                    int(rule_id),
                    AppConstants.JOB_STATUS_QUEUED,
                    AppConstants.JOB_STATUS_RUNNING,
                    int(rule_id),
                    max(1, int(keep_latest)),
                ),
            )
            deleted += int(c2.rowcount)
        return deleted


class MediaUploadRepository:
    """SQLite persistence for resumable single/multi-file Library upload sessions."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create_session(
        self,
        *,
        session_id: str,
        folder_path: str,
        filename: str,
        temp_rel_path: str,
        total_size: int,
        file_mtime: int,
        conflict_policy: str,
        created_by_user_id: int | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self._db.connect() as conn:
            conn.execute(
                """
                INSERT INTO media_upload_sessions (
                    session_id, folder_path, filename, temp_rel_path,
                    total_size, file_mtime, bytes_received, conflict_policy,
                    created_by_user_id, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    folder_path,
                    filename,
                    temp_rel_path,
                    int(total_size),
                    int(file_mtime),
                    conflict_policy,
                    created_by_user_id,
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT * FROM media_upload_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        assert row is not None
        return dict(row)

    def get_by_id(self, session_id: str) -> dict[str, Any] | None:
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM media_upload_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        return dict(row) if row is not None else None

    def find_resumable(
        self,
        *,
        folder_path: str,
        filename: str,
        total_size: int,
        file_mtime: int,
        created_by_user_id: int | None,
    ) -> dict[str, Any] | None:
        """Find the newest unfinished session matching `(folder, filename, size, mtime, user)`."""
        with self._db.connect() as conn:
            if created_by_user_id is None:
                row = conn.execute(
                    """
                    SELECT *
                    FROM media_upload_sessions
                    WHERE folder_path = ?
                      AND filename = ?
                      AND total_size = ?
                      AND file_mtime = ?
                      AND created_by_user_id IS NULL
                    ORDER BY updated_at DESC
                    LIMIT 1
                    """,
                    (folder_path, filename, int(total_size), int(file_mtime)),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT *
                    FROM media_upload_sessions
                    WHERE folder_path = ?
                      AND filename = ?
                      AND total_size = ?
                      AND file_mtime = ?
                      AND created_by_user_id = ?
                    ORDER BY updated_at DESC
                    LIMIT 1
                    """,
                    (
                        folder_path,
                        filename,
                        int(total_size),
                        int(file_mtime),
                        int(created_by_user_id),
                    ),
                ).fetchone()
        return dict(row) if row is not None else None

    def list_pending(
        self,
        *,
        created_by_user_id: int | None = None,
        limit: int = AppConstants.MEDIA_UPLOAD_MAX_PENDING_LIST,
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), AppConstants.MEDIA_UPLOAD_MAX_PENDING_LIST))
        with self._db.connect() as conn:
            if created_by_user_id is None:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM media_upload_sessions
                    WHERE created_by_user_id IS NULL
                    ORDER BY updated_at DESC
                    LIMIT ?
                    """,
                    (safe_limit,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM media_upload_sessions
                    WHERE created_by_user_id = ?
                    ORDER BY updated_at DESC
                    LIMIT ?
                    """,
                    (int(created_by_user_id), safe_limit),
                ).fetchall()
        return [dict(r) for r in rows]

    def update_bytes_received(
        self,
        session_id: str,
        bytes_received: int,
        *,
        conflict_policy: str | None = None,
    ) -> None:
        now = utc_now_iso()
        with self._db.connect() as conn:
            if conflict_policy is not None:
                conn.execute(
                    """
                    UPDATE media_upload_sessions
                    SET bytes_received = ?, conflict_policy = ?, updated_at = ?
                    WHERE session_id = ?
                    """,
                    (int(bytes_received), conflict_policy, now, session_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE media_upload_sessions
                    SET bytes_received = ?, updated_at = ?
                    WHERE session_id = ?
                    """,
                    (int(bytes_received), now, session_id),
                )

    def delete_session(self, session_id: str) -> bool:
        with self._db.connect() as conn:
            cur = conn.execute(
                "DELETE FROM media_upload_sessions WHERE session_id = ?",
                (session_id,),
            )
        return int(cur.rowcount) > 0

    def list_expired(self, cutoff_iso: str) -> list[dict[str, Any]]:
        with self._db.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM media_upload_sessions
                WHERE updated_at < ?
                """,
                (cutoff_iso,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_all_temp_paths(self) -> set[str]:
        with self._db.connect() as conn:
            rows = conn.execute(
                "SELECT temp_rel_path FROM media_upload_sessions"
            ).fetchall()
        return {str(r["temp_rel_path"]) for r in rows if r["temp_rel_path"]}



def decode_warnings_json(raw_json: str | None) -> list[str]:
    """Safely deserialize persisted job warnings JSON."""
    if not raw_json:
        return []
    try:
        parsed = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError):
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def decode_audio_summary_json(raw_json: str | None) -> list[dict[str, Any]]:
    """Safely deserialize denormalized audio_summary_json."""
    if not raw_json:
        return []
    try:
        parsed = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError):
        return []
    return parsed if isinstance(parsed, list) else []
