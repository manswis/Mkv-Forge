"""Pydantic schemas for MKV Forge API responses and requests."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.config import AppConstants
from app.utils.language_tags import (
    normalize_bcp47_language_tag,
    validate_optional_language_tag,
)


def _normalize_audio_language_code(value: object) -> str:
    """Normalize None, empty strings, and 'und' variants consistently to 'und'."""
    if value is None:
        return AppConstants.DEFAULT_LANGUAGE
    cleaned = str(value).strip().lower()
    if cleaned in ("", "und", "null", "unknown"):
        return AppConstants.DEFAULT_LANGUAGE
    return cleaned


class ToolCheckStatus(BaseModel):
    """Availability and version report for an external CLI binary."""

    model_config = ConfigDict(frozen=True)

    available: bool
    version: str | None = None
    error: str | None = None


class DataDirCheckStatus(BaseModel):
    """Write-access verification report for the application data directory."""

    model_config = ConfigDict(frozen=True)

    path: str
    writable: bool
    error: str | None = None


class HealthToolsReport(BaseModel):
    """Grouped health status for required media engines."""

    model_config = ConfigDict(frozen=True)

    mkvmerge: ToolCheckStatus
    ffmpeg: ToolCheckStatus
    ffprobe: ToolCheckStatus


class HealthResponse(BaseModel):
    """Payload returned by GET /api/health."""

    model_config = ConfigDict(frozen=True)

    status: Literal["ok", "degraded"]
    app: str
    version: str
    tools: HealthToolsReport
    data_dir: DataDirCheckStatus


class AudioTrackSummary(BaseModel):
    """Compact audio badge summary stored denormalized in media_files."""

    model_config = ConfigDict(frozen=True)

    codec: str
    channels: int | None = None
    channel_layout: str | None = None
    language: str = "und"
    object_audio: str | None = None

    @field_validator("language", mode="before")
    @classmethod
    def _coerce_language(cls, value: object) -> str:
        return _normalize_audio_language_code(value)


class ParsedTrackInfo(BaseModel):
    """Detailed per-track metadata parsed from mkvmerge -J for the editor."""

    model_config = ConfigDict(frozen=True)

    id: int
    type: str
    codec: str
    codec_id: str | None = None
    language: str = "und"
    language_ietf: str | None = None
    track_name: str = ""
    default_track: bool = False
    forced_track: bool = False
    flag_original: bool = False
    flag_commentary: bool = False
    flag_hearing_impaired: bool = False
    flag_visual_impaired: bool = False
    audio_channels: int | None = None
    audio_sampling_frequency: int | None = None
    audio_index: int | None = None
    subtitle_index: int | None = None
    subtitle_format_kind: Literal["srt", "styled_text", "bitmap", "unknown"] | None = None
    pixel_dimensions: str | None = None
    minimum_timestamp_ns: int = 0
    sync_delay_ms: int = 0
    size_bytes: int | None = None


class MediaFileListItem(BaseModel):
    """Fast denormalized item returned by GET /api/files."""

    model_config = ConfigDict(frozen=True)

    id: int
    filepath: str
    folder: str
    filename: str
    size_bytes: int
    mtime: float
    duration_us: int
    resolution: str | None = None
    video_codec: str | None = None
    video_dynamic_range: str | None = None
    video_dv_profile: str | None = None
    audio_summary: list[AudioTrackSummary] = Field(default_factory=list)
    subtitle_count: int = 0
    container_title: str = ""
    has_global_tags: bool = False
    has_metadata: bool = False
    has_aac_51: bool = False
    has_ac3_eac3: bool = False
    has_cover_art: bool = False
    needs_conversion: bool = False
    scan_status: Literal["ready", "scanning", "error"] = AppConstants.FILE_SCAN_STATUS_READY  # type: ignore[assignment]
    verify_status: Literal["ok", "corrupt"] | None = None
    verify_mode: Literal["quick", "deep"] | None = None
    verify_error_count: int | None = None
    verified_at: str | None = None
    scanned_at: str


class AudioTypeFacet(BaseModel):
    """Cascading sound-type filter chip with matching file count."""

    model_config = ConfigDict(frozen=True)

    label: str
    count: int


class LibraryFacets(BaseModel):
    """Cascading filter counts matching the active search/filter view."""

    model_config = ConfigDict(frozen=True)

    aac51_only: int = 0
    has_metadata: int = 0
    no_dolby: int = 0
    needs_conversion: int = 0
    audio_types: list[AudioTypeFacet] = Field(default_factory=list)


class FolderTreeEntry(BaseModel):
    """One directory entry returned by GET/POST /api/folders."""

    model_config = ConfigDict(frozen=True)

    name: str
    path: str
    has_children: bool = False


class FolderTrackFileEntry(BaseModel):
    """One importable external audio, subtitle, or attachment file inside a storage folder."""

    model_config = ConfigDict(frozen=True)

    name: str
    path: str
    size_bytes: int
    kind: Literal["audio", "subtitles", "attachment"]


class FolderListResponse(BaseModel):
    """Immediate subdirectories (and optional external track/attachment files) inside STORAGE_DIR."""

    model_config = ConfigDict(frozen=True)

    path: str
    entries: list[FolderTreeEntry] = Field(default_factory=list)
    files: list[FolderTrackFileEntry] = Field(default_factory=list)


class StagedUploadResponse(BaseModel):
    """Response returned by POST /api/uploads/track."""

    model_config = ConfigDict(frozen=True)

    upload_id: str
    kind: Literal["audio", "subtitles", "attachment"]
    original_filename: str
    size_bytes: int


class FolderCreateRequest(BaseModel):
    """Request payload for POST /api/folders."""

    model_config = ConfigDict(frozen=True)

    parent: str = "/"
    name: str


class OtherFileEntry(BaseModel):
    """Lightweight non-indexed file discovered via os.scandir in Folder View."""

    model_config = ConfigDict(frozen=True)

    name: str
    filepath: str
    folder: str
    size_bytes: int
    mtime: float
    ext: str
    has_thumbnail_candidate: bool = False


class MediaFileListResponse(BaseModel):
    """Paginated response returned by GET /api/files."""

    model_config = ConfigDict(frozen=True)

    items: list[MediaFileListItem]
    total: int
    page: int
    limit: int
    total_pages: int
    folders: list[str]
    focus_file_id: int | None = None
    focus_index: int | None = None
    audio_types: list[str] = Field(default_factory=list)
    facets: LibraryFacets = Field(default_factory=LibraryFacets)
    subfolders: list[FolderTreeEntry] = Field(default_factory=list)
    other_files: list[OtherFileEntry] = Field(default_factory=list)
    folder_counts: dict[str, int] = Field(default_factory=dict)
    folder_exists: bool = True


class AttachmentInfo(BaseModel):
    """Embedded container attachment (fonts, cover art, logos, XML, etc.)."""

    model_config = ConfigDict(frozen=True)

    id: int
    file_name: str
    content_type: str
    size_bytes: int = 0
    description: str = ""
    uid: str | None = None


class TagKeyValueInfo(BaseModel):
    """Single key-value tag entry extracted from container or track metadata."""

    model_config = ConfigDict(frozen=True)

    scope: str
    key: str
    value: str


class MediaFileDetailResponse(MediaFileListItem):
    """Full parsed track and container metadata returned by GET /api/files/{id}."""

    has_track_tags: bool = False
    global_tags_count: int = 0
    track_tags_count: int = 0
    attachments_count: int = 0
    chapters_count: int = 0
    attachments: list[AttachmentInfo] = Field(default_factory=list)
    tag_entries: list[TagKeyValueInfo] = Field(default_factory=list)
    tracks: list[ParsedTrackInfo] = Field(default_factory=list)


class ContainerInfoSummary(BaseModel):
    """Comprehensive container-level metadata extracted from mkvmerge -J."""

    model_config = ConfigDict(frozen=True)

    container_type: str = "Unknown"
    title: str = ""
    duration_us: int = 0
    size_bytes: int = 0
    overall_bitrate_bps: int | None = None
    muxing_application: str | None = None
    writing_application: str | None = None
    date_utc: str | None = None
    segment_uid: str | None = None
    chapters_count: int = 0
    attachments_count: int = 0
    global_tags_count: int = 0
    track_tags_count: int = 0


class DetailedTrackInfo(BaseModel):
    """Complete per-track inspection metadata for the File Info popup modal."""

    model_config = ConfigDict(frozen=True)

    id: int
    type: str
    codec: str
    codec_id: str | None = None
    language: str = "und"
    language_ietf: str | None = None
    track_name: str = ""
    uid: str | None = None
    default_track: bool = False
    forced_track: bool = False
    enabled_track: bool = True
    flag_original: bool = False
    flag_commentary: bool = False
    flag_hearing_impaired: bool = False
    flag_visual_impaired: bool = False
    bitrate_bps: int | None = None
    frame_count: int | None = None
    sync_delay_ms: int = 0
    size_bytes: int | None = None
    # Video-specific
    pixel_dimensions: str | None = None
    display_dimensions: str | None = None
    frame_rate: str | None = None
    dynamic_range: str | None = None
    color_primaries: str | None = None
    color_transfer: str | None = None
    color_matrix: str | None = None
    bit_depth: int | None = None
    video_profile: str | None = None
    video_level: str | None = None
    chroma_subsampling: str | None = None
    is_vfr: bool = False
    dv_profile: int | None = None
    dv_compat_id: int | None = None
    dv_el_present: bool = False
    dv_label: str | None = None
    dv_detail: str | None = None
    hdr10_plus: bool = False
    # Audio-specific
    audio_index: int | None = None
    audio_channels: int | None = None
    channel_layout: str | None = None
    audio_sampling_frequency: int | None = None
    audio_bits_per_sample: int | None = None
    audio_profile: str | None = None
    object_audio: str | None = None
    compatible: bool | None = None
    # Subtitle-specific
    subtitle_index: int | None = None
    subtitle_format_kind: Literal["srt", "styled_text", "bitmap", "unknown"] | None = None
    text_subtitles: bool | None = None
    encoding: str | None = None


class MediaDiagnosticItem(BaseModel):
    """Actionable compatibility or cleanup suggestion surfaced in File Info."""

    model_config = ConfigDict(frozen=True)

    severity: Literal["fix", "cleanup", "info", "error"]
    category: Literal["audio", "video", "metadata", "container"]
    badge: str
    title: str
    detail: str
    suggestion: str
    track_id: int | None = None


class SidecarSubtitleInfo(BaseModel):
    """Sidecar subtitle file discovered on disk next to a media file."""

    model_config = ConfigDict(frozen=True)

    name: str
    filepath: str
    ext: str
    size_bytes: int = 0
    language_hint: str | None = None
    forced: bool = False
    hearing_impaired: bool = False


class MediaFileInfoResponse(BaseModel):
    """Comprehensive read-only file metadata returned by GET /api/files/{id}/info."""

    model_config = ConfigDict(frozen=True)

    id: int
    filepath: str
    folder: str
    filename: str
    scanned_at: str
    resolution: str | None = None
    video_codec: str | None = None
    video_dynamic_range: str | None = None
    video_dv_profile: str | None = None
    verify_status: Literal["ok", "corrupt"] | None = None
    verify_mode: Literal["quick", "deep"] | None = None
    verify_error_count: int | None = None
    verified_at: str | None = None
    needs_fix: bool = False
    playback_profile_label: str | None = None
    diagnostics: list[MediaDiagnosticItem] = Field(default_factory=list)
    container: ContainerInfoSummary
    video_tracks: list[DetailedTrackInfo] = Field(default_factory=list)
    audio_tracks: list[DetailedTrackInfo] = Field(default_factory=list)
    subtitle_tracks: list[DetailedTrackInfo] = Field(default_factory=list)
    sidecar_subtitles: list[SidecarSubtitleInfo] = Field(default_factory=list)
    other_tracks: list[DetailedTrackInfo] = Field(default_factory=list)
    attachments: list[AttachmentInfo] = Field(default_factory=list)
    tag_entries: list[TagKeyValueInfo] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ScanProgressPayload(BaseModel):
    """Structured progress snapshot emitted by POST /api/scan and SSE stream."""

    model_config = ConfigDict(frozen=True)

    scanned: int = 0
    total: int = 0
    skipped: int = 0
    errors: int = 0
    current_file: str | None = None
    status: Literal["idle", "running", "completed", "failed"] = "idle"
    error_message: str | None = None


class RecentJobItem(BaseModel):
    """Compact recent job item displayed on the Dashboard."""

    model_config = ConfigDict(frozen=True)

    id: str
    filepath: str
    output_filepath: str | None = None
    status: str
    stage: str | None = None
    progress: int = 0
    error_message: str | None = None
    created_at: str
    completed_at: str | None = None
    created_by_name: str = AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME
    batch_id: str | None = None


class DashboardStats(BaseModel):
    """Top-level aggregate counts for the Dashboard stat cards."""

    model_config = ConfigDict(frozen=True)

    total_files: int
    aac51_only: int
    has_metadata: int
    has_metadata_bytes: int = 0
    needs_conversion: int = 0
    needs_conversion_bytes: int = 0
    untagged_audio: int = 0
    untagged_audio_bytes: int = 0
    no_subtitles: int = 0
    with_subtitles: int = 0
    playback_profile_configured: bool = False
    playback_profile_preset: str = AppConstants.DEFAULT_PLAYBACK_PROFILE_PRESET
    playback_profile_label: str = "Not Configured"
    last_scan_at: str | None = None
    last_scan_status: str | None = None


class WatcherStatus(BaseModel):
    """Live filesystem watcher configuration and active state."""

    model_config = ConfigDict(frozen=True)

    mode: Literal["off", "watch", "poll"]
    active: bool
    debounce_sec: float
    scan_interval_min: int


class LibraryChangedEvent(BaseModel):
    """Coalesced SSE notification emitted when the watcher updates SQLite."""

    model_config = ConfigDict(frozen=True)

    action: Literal["added", "updated", "deleted", "metadata", "batch"]
    count: int = 1
    filepaths: list[str] = Field(default_factory=list)
    file_ids: list[int] = Field(default_factory=list)


class UserSettings(BaseModel):
    """Persistent user-configurable UI, workflow, and maintenance preferences."""

    model_config = ConfigDict(frozen=True)

    # Appearance & Localization (Phase 12)
    theme_mode: Literal["dark", "light", "system"] = AppConstants.DEFAULT_THEME_MODE  # type: ignore[assignment]
    accent_color: Literal["blue", "indigo", "emerald", "violet", "rose", "amber"] = AppConstants.DEFAULT_ACCENT_COLOR  # type: ignore[assignment]
    font_scale: int = Field(
        default=AppConstants.DEFAULT_FONT_SCALE,
        ge=AppConstants.MIN_FONT_SCALE,
        le=AppConstants.MAX_FONT_SCALE,
    )
    language: Literal["en"] = AppConstants.DEFAULT_UI_LANGUAGE  # type: ignore[assignment]

    # Library & Display
    show_video_details: bool = AppConstants.DEFAULT_SHOW_VIDEO_DETAILS
    show_grid_thumbnails: bool = AppConstants.DEFAULT_SHOW_GRID_THUMBNAILS
    show_media_files_only: bool = AppConstants.DEFAULT_SHOW_MEDIA_FILES_ONLY
    visible_media_extensions: str = Field(
        default=AppConstants.DEFAULT_VISIBLE_MEDIA_EXTENSIONS,
        max_length=AppConstants.MAX_VISIBLE_EXTENSIONS_LEN,
    )
    default_library_view: Literal["dir", "list"] = AppConstants.DEFAULT_LIBRARY_VIEW  # type: ignore[assignment]
    default_folder_layout: Literal["list", "grid"] = AppConstants.DEFAULT_FOLDER_LAYOUT  # type: ignore[assignment]
    page_limit: Literal[25, 50, 100] = AppConstants.DEFAULT_SETTINGS_PAGE_LIMIT  # type: ignore[assignment]

    # Uploads & Transfers (Per-User Preferences)
    upload_max_concurrent: Literal[1, 2, 4, 6, 7, 8] = AppConstants.DEFAULT_UPLOAD_MAX_CONCURRENT  # type: ignore[assignment]
    upload_chunk_size_mb: Literal[8, 16, 32] = AppConstants.DEFAULT_UPLOAD_CHUNK_SIZE_MB  # type: ignore[assignment]
    upload_conflict_policy: Literal["auto_rename", "skip", "overwrite"] = AppConstants.DEFAULT_UPLOAD_CONFLICT_POLICY  # type: ignore[assignment]
    upload_auto_open_drawer: bool = AppConstants.DEFAULT_UPLOAD_AUTO_OPEN_DRAWER
    upload_keep_screen_awake: bool = AppConstants.DEFAULT_UPLOAD_KEEP_SCREEN_AWAKE

    # Processing & Editor Defaults
    default_output_mode: Literal["keep_both", "replace", "save_as"] = AppConstants.DEFAULT_SETTINGS_OUTPUT_MODE  # type: ignore[assignment]
    default_audio_codec: Literal["auto", "eac3", "ac3", "aac", "opus", "flac"] = (
        AppConstants.DEFAULT_AUDIO_CODEC  # type: ignore[assignment]
    )
    default_audio_quality: Literal["high", "balanced", "compact"] = (
        AppConstants.DEFAULT_AUDIO_QUALITY  # type: ignore[assignment]
    )
    default_dolby_codec: Literal["eac3", "ac3"] = AppConstants.DEFAULT_SETTINGS_DOLBY_CODEC  # type: ignore[assignment]
    default_dolby_bitrate: Literal["640k", "448k", "384k"] = AppConstants.DEFAULT_SETTINGS_DOLBY_BITRATE  # type: ignore[assignment]
    default_strip_global_tags: bool = AppConstants.DEFAULT_STRIP_GLOBAL_TAGS
    default_remove_all_metadata: bool = AppConstants.DEFAULT_REMOVE_ALL_METADATA
    confirm_cancel_job: bool = AppConstants.DEFAULT_CONFIRM_CANCEL_JOB
    confirm_delete_file: bool = AppConstants.DEFAULT_CONFIRM_DELETE_FILE
    preferred_language: str = Field(
        default=AppConstants.DEFAULT_PREFERRED_LANGUAGE,
        min_length=2,
        max_length=16,
    )
    smart_fill_track_format: Literal["detailed", "compact", "lang_codec"] = (
        AppConstants.DEFAULT_SMART_FILL_TRACK_FORMAT  # type: ignore[assignment]
    )

    # Processing & Performance (System-Wide in app_state)
    processing_priority_mode: Literal["auto", "half_cores", "low_priority"] = (
        AppConstants.DEFAULT_PROCESSING_PRIORITY_MODE  # type: ignore[assignment]
    )
    stage1_scratch_mode: Literal[
        "source", "tmp", "data", "storage_folder", "custom"
    ] = AppConstants.DEFAULT_STAGE1_SCRATCH_MODE  # type: ignore[assignment]
    stage1_scratch_storage_folder: str | None = Field(
        default=None,
        max_length=AppConstants.MAX_SCRATCH_STORAGE_FOLDER_LEN,
    )

    # Scheduled Auto-Cleanup
    auto_cleanup_enabled: bool = AppConstants.DEFAULT_AUTO_CLEANUP_ENABLED
    auto_cleanup_interval_days: Literal[1, 7, 30] = AppConstants.DEFAULT_AUTO_CLEANUP_INTERVAL_DAYS  # type: ignore[assignment]
    job_history_retention_days: Literal[0, 7, 30, 90] = AppConstants.DEFAULT_JOB_HISTORY_RETENTION_DAYS  # type: ignore[assignment]
    auto_cleanup_temp: bool = AppConstants.DEFAULT_AUTO_CLEANUP_TEMP
    auto_cleanup_jobs: bool = AppConstants.DEFAULT_AUTO_CLEANUP_JOBS
    auto_cleanup_optimize_db: bool = AppConstants.DEFAULT_AUTO_CLEANUP_OPTIMIZE_DB

    # Global Playback Profile (Phase 15 — household-wide in app_state)
    playback_profile_preset: Literal[
        "neutral",
        "dolby_arc",
        "optical_legacy",
        "earc_avr",
        "streaming_clients",
        "stereo_mobile",
        "custom",
    ] = AppConstants.DEFAULT_PLAYBACK_PROFILE_PRESET  # type: ignore[assignment]
    playback_supported_codecs: list[str] = Field(default_factory=list)
    playback_max_channels: Literal[2, 6, 8] = AppConstants.DEFAULT_PLAYBACK_MAX_CHANNELS  # type: ignore[assignment]
    playback_preferred_codec: Literal["eac3", "ac3", "aac", "opus", "flac"] = AppConstants.DEFAULT_PLAYBACK_PREFERRED_CODEC  # type: ignore[assignment]


class UserSettingsUpdate(BaseModel):
    """Partial update payload for PATCH /api/settings."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    theme_mode: Literal["dark", "light", "system"] | None = None
    accent_color: Literal["blue", "indigo", "emerald", "violet", "rose", "amber"] | None = None
    font_scale: int | None = Field(
        default=None,
        ge=AppConstants.MIN_FONT_SCALE,
        le=AppConstants.MAX_FONT_SCALE,
    )
    language: Literal["en"] | None = None
    show_video_details: bool | None = None
    show_grid_thumbnails: bool | None = None
    show_media_files_only: bool | None = None
    visible_media_extensions: str | None = Field(
        default=None,
        max_length=AppConstants.MAX_VISIBLE_EXTENSIONS_LEN,
    )
    default_library_view: Literal["dir", "list"] | None = None
    default_folder_layout: Literal["list", "grid"] | None = None
    page_limit: Literal[25, 50, 100] | None = None
    upload_max_concurrent: Literal[1, 2, 4, 6, 7, 8] | None = None
    upload_chunk_size_mb: Literal[8, 16, 32] | None = None
    upload_conflict_policy: Literal["auto_rename", "skip", "overwrite"] | None = None
    upload_auto_open_drawer: bool | None = None
    upload_keep_screen_awake: bool | None = None
    default_output_mode: Literal["keep_both", "replace", "save_as"] | None = None
    default_audio_codec: Literal["auto", "eac3", "ac3", "aac", "opus", "flac"] | None = None
    default_audio_quality: Literal["high", "balanced", "compact"] | None = None
    default_dolby_codec: Literal["eac3", "ac3"] | None = None
    default_dolby_bitrate: Literal["640k", "448k", "384k"] | None = None
    default_strip_global_tags: bool | None = None
    default_remove_all_metadata: bool | None = None
    confirm_cancel_job: bool | None = None
    confirm_delete_file: bool | None = None
    preferred_language: str | None = Field(default=None, min_length=2, max_length=16)
    smart_fill_track_format: Literal["detailed", "compact", "lang_codec"] | None = None
    processing_priority_mode: Literal["auto", "half_cores", "low_priority"] | None = None
    stage1_scratch_mode: Literal[
        "source", "tmp", "data", "storage_folder", "custom"
    ] | None = None
    stage1_scratch_storage_folder: str | None = Field(
        default=None,
        max_length=AppConstants.MAX_SCRATCH_STORAGE_FOLDER_LEN,
    )
    auto_cleanup_enabled: bool | None = None
    auto_cleanup_interval_days: Literal[1, 7, 30] | None = None
    job_history_retention_days: Literal[0, 7, 30, 90] | None = None
    auto_cleanup_temp: bool | None = None
    auto_cleanup_jobs: bool | None = None
    auto_cleanup_optimize_db: bool | None = None
    playback_profile_preset: (
        Literal[
            "neutral",
            "dolby_arc",
            "optical_legacy",
            "earc_avr",
            "streaming_clients",
            "stereo_mobile",
            "custom",
        ]
        | None
    ) = None
    playback_supported_codecs: list[str] | None = None
    playback_max_channels: Literal[2, 6, 8] | None = None
    playback_preferred_codec: Literal["eac3", "ac3", "aac", "opus", "flac"] | None = None


class ScratchLocationInfo(BaseModel):
    """Live mount, free-space, and writability diagnostics for one Stage 1 scratch option."""

    model_config = ConfigDict(frozen=True)

    id: Literal["source", "tmp", "data", "storage_folder", "custom"]
    path: str | None = None
    configured: bool = True
    exists: bool = False
    writable: bool = False
    free_bytes: int | None = None
    is_tmpfs: bool = False
    same_device_as_storage: bool | None = None


class ProcessingRuntimeInfo(BaseModel):
    """Read-only host capabilities and resolved scratch paths for Settings UI."""

    model_config = ConfigDict(frozen=True)

    cpu_count: int = 1
    half_cores_threads: int = 1
    low_priority_threads: int = 1
    ionice_available: bool = False
    storage_dir_path: str = ""
    tmp_scratch_path: str
    data_scratch_path: str
    storage_folder_scratch_path: str | None = None
    custom_scratch_path: str | None = None
    scratch_locations: dict[str, ScratchLocationInfo] = Field(default_factory=dict)


class MaintenanceStatusResponse(BaseModel):
    """Read-only diagnostics returned by GET /api/maintenance/status."""

    model_config = ConfigDict(frozen=True)

    db_size_bytes: int = 0
    wal_size_bytes: int = 0
    reclaimable_bytes: int = 0
    indexed_files_count: int = 0
    terminal_jobs_count: int = 0
    orphaned_uploads_count: int = 0
    orphaned_uploads_bytes: int = 0
    stray_temp_files_count: int = 0
    stray_temp_files_bytes: int = 0
    last_auto_cleanup_at: str | None = None
    busy: bool = False
    busy_reason: str | None = None


class MaintenanceActionResponse(BaseModel):
    """Outcome payload for one maintenance action."""

    model_config = ConfigDict(frozen=True)

    action: str
    removed_count: int = 0
    bytes_before: int = 0
    bytes_after: int = 0
    bytes_reclaimed: int = 0
    duration_ms: float = 0.0
    message: str


class MaintenanceRunAllResponse(BaseModel):
    """Aggregated outcome payload for POST /api/maintenance/run-all."""

    model_config = ConfigDict(frozen=True)

    clean_temp: MaintenanceActionResponse
    prune_missing: MaintenanceActionResponse
    prune_jobs: MaintenanceActionResponse
    optimize_db: MaintenanceActionResponse
    total_bytes_reclaimed: int = 0
    total_duration_ms: float = 0.0


class FactoryResetRequest(BaseModel):
    """Confirmation payload for POST /api/maintenance/factory-reset."""

    model_config = ConfigDict(frozen=True)

    password: str | None = None
    confirm_text: str | None = None


class FactoryResetResponse(BaseModel):
    """Outcome payload after physically rebuilding SQLite and clearing app state."""

    model_config = ConfigDict(frozen=True)

    status: Literal["reset"] = "reset"
    removed_db_files: int = 0
    removed_uploads: int = 0
    duration_ms: float = 0.0
    message: str


class StorageBreakdown(BaseModel):
    """Drive capacity and container size breakdown for the Dashboard storage donut."""

    model_config = ConfigDict(frozen=True)

    disk_total_bytes: int = 0
    disk_used_bytes: int = 0
    disk_free_bytes: int = 0
    mkv_bytes: int = 0
    mkv_count: int = 0
    mp4_bytes: int = 0
    mp4_count: int = 0
    media_bytes: int = 0
    other_used_bytes: int = 0


class StorageSlice(BaseModel):
    """One storage breakdown slice (by video codec or resolution) with byte size and file count."""

    model_config = ConfigDict(frozen=True)

    key: str
    label: str
    size_bytes: int = 0
    file_count: int = 0
    percent: float = 0.0


class AudioCodecSlice(BaseModel):
    """One audio slice for the Dashboard audio donut (codecs, channels, or languages)."""

    model_config = ConfigDict(frozen=True)

    key: str
    label: str
    count: int = 0
    percent: float = 0.0


class ResolutionCountItem(BaseModel):
    """Compact resolution, video codec, or dynamic-range count pill for the Dashboard."""

    model_config = ConfigDict(frozen=True)

    label: str
    count: int = 0


class DashboardAnalytics(BaseModel):
    """Storage, multi-lens audio track distribution, and video resolution/codec/HDR analytics."""

    model_config = ConfigDict(frozen=True)

    storage: StorageBreakdown = Field(default_factory=StorageBreakdown)
    storage_by_codec: list[StorageSlice] = Field(default_factory=list)
    storage_by_resolution: list[StorageSlice] = Field(default_factory=list)
    total_audio_tracks: int = 0
    audio_codecs: list[AudioCodecSlice] = Field(default_factory=list)
    audio_channels: list[AudioCodecSlice] = Field(default_factory=list)
    audio_languages: list[AudioCodecSlice] = Field(default_factory=list)
    top_codec_label: str = ""
    top_codec_percent: float = 0.0
    resolutions: list[ResolutionCountItem] = Field(default_factory=list)
    video_codecs: list[ResolutionCountItem] = Field(default_factory=list)
    dynamic_ranges: list[ResolutionCountItem] = Field(default_factory=list)


class DashboardResponse(BaseModel):
    """Payload returned by GET /api/dashboard."""

    model_config = ConfigDict(frozen=True)

    app_name: str = AppConstants.APP_NAME
    app_version: str = AppConstants.APP_VERSION
    user_settings: UserSettings = Field(default_factory=UserSettings)
    stats: DashboardStats
    analytics: DashboardAnalytics = Field(default_factory=DashboardAnalytics)
    scan_running: bool
    watcher: WatcherStatus | None = None
    recent_activity: list[RecentJobItem] = Field(default_factory=list)


class ChapterEntry(BaseModel):
    """Single flat chapter marker with millisecond start time and title."""

    model_config = ConfigDict(frozen=True)

    start_ms: int = Field(..., ge=0)
    title: str = Field(default="", max_length=AppConstants.CHAPTER_MAX_TITLE_LEN)

    @field_validator("title", mode="before")
    @classmethod
    def _normalize_chapter_title(cls, value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip()


class ChaptersReadResponse(BaseModel):
    """Response returned by GET /api/files/{file_id}/chapters."""

    model_config = ConfigDict(frozen=True)

    file_id: int
    duration_us: int = 0
    chapters: list[ChapterEntry] = Field(default_factory=list)
    has_complex_chapters: bool = False


class ChaptersParseRequest(BaseModel):
    """Request payload for POST /api/files/{file_id}/chapters/parse."""

    model_config = ConfigDict(frozen=True)

    raw_text: str = Field(..., max_length=AppConstants.CHAPTER_PARSE_MAX_BYTES)
    filename: str | None = None


class ChaptersParseResponse(BaseModel):
    """Parsed chapters response returned by POST /api/files/{file_id}/chapters/parse."""

    model_config = ConfigDict(frozen=True)

    detected_format: Literal["matroska_xml", "ogg_text", "plain_text"]
    chapters: list[ChapterEntry] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class AddAttachmentConfig(BaseModel):
    """New or replacement cover art / font attachment to embed via mkvpropedit or mkvmerge."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1, max_length=64)
    source: Literal["storage", "upload"]
    path: str | None = None
    upload_id: str | None = None
    attachment_name: str = Field(
        min_length=1,
        max_length=AppConstants.MAX_ATTACHMENT_NAME_LEN,
    )
    mime_type: str = Field(min_length=3, max_length=80)
    description: str = Field(
        default="",
        max_length=AppConstants.MAX_ATTACHMENT_DESCRIPTION_LEN,
    )

    @field_validator("attachment_name")
    @classmethod
    def _validate_attachment_name(cls, value: str) -> str:
        cleaned = str(value or "").strip()
        if (
            not cleaned
            or "/" in cleaned
            or "\\" in cleaned
            or "\x00" in cleaned
            or cleaned in (".", "..")
            or cleaned.startswith(".")
        ):
            raise ValueError(f"Invalid attachment_name: {value!r}")
        return cleaned

    @field_validator("mime_type")
    @classmethod
    def _validate_mime_type(cls, value: str) -> str:
        cleaned = str(value or "").strip().lower()
        if cleaned not in AppConstants.ALLOWED_ATTACHMENT_MIME_TYPES:
            raise ValueError(
                f"Unsupported attachment MIME type {value!r}. "
                f"Allowed: {', '.join(sorted(AppConstants.ALLOWED_ATTACHMENT_MIME_TYPES))}"
            )
        return cleaned

    @model_validator(mode="after")
    def _validate_source_locator(self) -> "AddAttachmentConfig":
        if self.source == AppConstants.EXTERNAL_TRACK_SOURCE_STORAGE:
            if not self.path or not self.path.strip():
                raise ValueError("path is required when attachment source is 'storage'")
        elif self.source == AppConstants.EXTERNAL_TRACK_SOURCE_UPLOAD:
            if not self.upload_id or not self.upload_id.strip():
                raise ValueError("upload_id is required when attachment source is 'upload'")
        return self


class ContainerMetadataConfig(BaseModel):
    """Container-level title, chapter, attachment, and stripping options for mkvpropedit / mkvmerge."""

    model_config = ConfigDict(frozen=True)

    title: str | None = None
    strip_global_tags: bool = False
    strip_track_tags: bool = False
    strip_attachments: bool = False
    keep_attachment_ids: list[int] | None = None
    add_attachments: list[AddAttachmentConfig] = Field(
        default_factory=list,
        max_length=AppConstants.MAX_ADD_ATTACHMENTS_PER_JOB,
    )
    strip_chapters: bool = False
    chapters_action: Literal["keep", "replace", "clear"] = (
        AppConstants.CHAPTER_ACTION_KEEP  # type: ignore[assignment]
    )
    chapters: list[ChapterEntry] | None = None

    @model_validator(mode="before")
    @classmethod
    def _sync_legacy_strip_chapters(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        strip_flag = bool(normalized.get("strip_chapters", False))
        action = normalized.get("chapters_action")
        if action is None:
            if strip_flag:
                normalized["chapters_action"] = AppConstants.CHAPTER_ACTION_CLEAR
            else:
                normalized["chapters_action"] = AppConstants.CHAPTER_ACTION_KEEP
        elif action == AppConstants.CHAPTER_ACTION_CLEAR:
            normalized["strip_chapters"] = True
        return normalized

    @model_validator(mode="after")
    def _validate_chapter_config(self) -> "ContainerMetadataConfig":
        if self.chapters_action == AppConstants.CHAPTER_ACTION_REPLACE:
            if self.strip_chapters:
                raise ValueError(
                    "strip_chapters cannot be True when chapters_action is 'replace'"
                )
            if not self.chapters:
                raise ValueError(
                    "chapters must contain at least one entry when chapters_action is 'replace'"
                )
            if len(self.chapters) > AppConstants.CHAPTER_MAX_COUNT:
                raise ValueError(
                    f"At most {AppConstants.CHAPTER_MAX_COUNT} chapters are supported "
                    f"(got {len(self.chapters)})"
                )
        elif self.chapters_action == AppConstants.CHAPTER_ACTION_CLEAR:
            if self.chapters:
                raise ValueError(
                    "chapters must be empty or omitted when chapters_action is 'clear'"
                )
        else:
            if self.strip_chapters:
                raise ValueError(
                    "strip_chapters cannot be True when chapters_action is 'keep'"
                )
            if self.chapters:
                raise ValueError(
                    "chapters must be omitted when chapters_action is 'keep'"
                )
        return self


class AudioConversionConfig(BaseModel):
    """Stage 1 FFmpeg capability-driven audio conversion settings."""

    model_config = ConfigDict(frozen=True)

    enabled: bool = False
    source_track_id: int | None = None
    source_audio_index: int = Field(default=0, ge=0)
    source_channels: int | None = Field(default=None, ge=1)
    source_codec: str | None = None
    source_minimum_timestamp_ns: int = 0
    target_codec: Literal["eac3", "ac3", "aac", "opus", "flac"] = "eac3"
    target_channels: int | None = Field(
        default=None,
        ge=AppConstants.MIN_AUDIO_CHANNELS,
        le=AppConstants.MAX_AUDIO_CHANNELS,
    )
    bitrate: str | None = "640k"
    audio_dynamics: Literal["original", "dialogue_boost", "night_mode"] = (
        AppConstants.DEFAULT_AUDIO_DYNAMICS  # type: ignore[assignment]
    )
    track_title: str = "Converted Audio"
    language: str = "eng"
    set_as_default: bool = True
    drop_source_track: bool = False

    @field_validator("language")
    @classmethod
    def _validate_audio_language(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            return AppConstants.DEFAULT_LANGUAGE
        return normalize_bcp47_language_tag(cleaned)

    @model_validator(mode="after")
    def _validate_audio_matrix_constraints(self) -> "AudioConversionConfig":
        if not self.enabled:
            return self
        max_channels = AppConstants.AUDIO_CODEC_MAX_CHANNELS.get(
            self.target_codec, AppConstants.MAX_DOLBY_CHANNELS
        )
        if self.target_channels is not None:
            if self.target_channels > max_channels:
                raise ValueError(
                    f"Codec {self.target_codec!r} supports at most {max_channels} channels "
                    f"(got {self.target_channels})"
                )
            if (
                self.source_channels is not None
                and self.target_channels > self.source_channels
            ):
                raise ValueError(
                    f"Cannot upmix audio from {self.source_channels} to {self.target_channels} channels"
                )
        if self.target_codec in AppConstants.LOSSLESS_TARGET_CODECS:
            if self.audio_dynamics != AppConstants.AUDIO_DYNAMICS_ORIGINAL:
                raise ValueError(
                    f"Audio dynamics filter ({self.audio_dynamics!r}) is not supported for lossless codec {self.target_codec!r}"
                )
        else:
            allowed_rates = AppConstants.AUDIO_CODEC_ALLOWED_BITRATES.get(
                self.target_codec, frozenset()
            )
            if not self.bitrate or self.bitrate not in allowed_rates:
                raise ValueError(
                    f"Unsupported bitrate {self.bitrate!r} for target codec {self.target_codec!r}"
                )
        return self


class TrackEditConfig(BaseModel):
    """Per-track selection, naming, language, and flag settings for Stage 2."""

    model_config = ConfigDict(frozen=True)

    id: int = Field(ge=0)
    type: Literal["video", "audio", "subtitles"]
    enabled: bool = True
    track_name: str | None = None
    language: str | None = None
    default_track: bool = False
    forced_track: bool = False
    flag_original: bool | None = None
    flag_commentary: bool | None = None
    flag_hearing_impaired: bool | None = None
    flag_visual_impaired: bool | None = None
    convert_to_srt: bool = False

    @field_validator("language")
    @classmethod
    def _validate_track_language(cls, value: str | None) -> str | None:
        return validate_optional_language_tag(value)

    @model_validator(mode="after")
    def _validate_subtitle_conversion(self) -> "TrackEditConfig":
        if self.convert_to_srt:
            if self.type != "subtitles":
                raise ValueError(
                    "convert_to_srt is only supported for subtitle tracks"
                )
            if not self.enabled:
                raise ValueError(
                    "convert_to_srt cannot be enabled on a disabled subtitle track"
                )
        return self


class ExternalTrackConfig(BaseModel):
    """External audio or subtitle track imported from /storage or staged upload."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1, max_length=64)
    kind: Literal["audio", "subtitles"]
    source: Literal["storage", "upload"]
    path: str | None = None
    upload_id: str | None = None
    original_filename: str = ""
    track_name: str | None = None
    language: str | None = AppConstants.DEFAULT_LANGUAGE
    default_track: bool = False
    forced_track: bool = False
    sync_delay_ms: int = Field(
        default=0,
        ge=AppConstants.MIN_SYNC_DELAY_MS,
        le=AppConstants.MAX_SYNC_DELAY_MS,
    )
    order_index: int | None = Field(default=None, ge=0)
    convert_to_srt: bool = False

    @field_validator("language")
    @classmethod
    def _validate_external_language(cls, value: str | None) -> str | None:
        return validate_optional_language_tag(value)

    @model_validator(mode="after")
    def _validate_source_locator(self) -> "ExternalTrackConfig":
        if self.source == AppConstants.EXTERNAL_TRACK_SOURCE_STORAGE:
            if not self.path or not self.path.strip():
                raise ValueError("path is required when external track source is 'storage'")
        elif self.source == AppConstants.EXTERNAL_TRACK_SOURCE_UPLOAD:
            if not self.upload_id or not self.upload_id.strip():
                raise ValueError("upload_id is required when external track source is 'upload'")
        if self.convert_to_srt and self.kind != AppConstants.EXTERNAL_TRACK_KIND_SUBTITLES:
            raise ValueError("convert_to_srt is only supported for external subtitle tracks")
        return self


def _validate_safe_mkv_filename(raw_name: str, field_label: str = "filename") -> str:
    """Validate a single `.mkv` output filename (no path separators, hidden prefix, or temp markers)."""
    cleaned = str(raw_name or "").strip()
    if not cleaned:
        raise ValueError(f"{field_label} must not be empty")
    if "/" in cleaned or "\\" in cleaned or "\x00" in cleaned:
        raise ValueError(f"{field_label} must not contain path separators")
    if cleaned in (".", "..") or cleaned.startswith("."):
        raise ValueError(f"{field_label} must not start with '.'")
    lower = cleaned.lower()
    if AppConstants.TEMP_MARKER in lower or lower.endswith(AppConstants.TEMP_REMUX_SUFFIX):
        raise ValueError(f"{field_label} must not use reserved temp markers")
    if not lower.endswith(AppConstants.EXT_MKV):
        raise ValueError(f"{field_label} must end with {AppConstants.EXT_MKV}")
    return cleaned


class SplitSegmentSpec(BaseModel):
    """One segment produced by timeline cut points in a Split / Trim operation."""

    model_config = ConfigDict(frozen=True)

    start_ms: int = Field(ge=0)
    end_ms: int | None = Field(default=None, ge=1)
    keep: bool = True
    filename: str = Field(min_length=1, max_length=255)

    @model_validator(mode="after")
    def _validate_segment(self) -> "SplitSegmentSpec":
        if self.end_ms is not None and self.end_ms <= self.start_ms:
            raise ValueError("Segment end_ms must be strictly greater than start_ms")
        if self.keep:
            _validate_safe_mkv_filename(self.filename, "Segment filename")
        return self


class SplitJobConfig(BaseModel):
    """Lossless MKV Split / Trim specification (timeline cuts or size-based split)."""

    model_config = ConfigDict(frozen=True)

    mode: Literal["timeline", "size"] = AppConstants.SPLIT_MODE_TIMELINE  # type: ignore[assignment]
    destination_folder: str = "/"
    delete_original: bool = False
    cut_points_ms: list[int] = Field(
        default_factory=list,
        max_length=AppConstants.SPLIT_MAX_CUTS,
    )
    segments: list[SplitSegmentSpec] = Field(
        default_factory=list,
        max_length=AppConstants.SPLIT_MAX_PARTS_GUARD,
    )
    merge_kept_segments: bool = False
    merged_output_filename: str | None = None
    chapter_split_numbers: list[int] | None = None
    split_all_chapters: bool = False
    max_size_mb: int | None = Field(
        default=None,
        ge=AppConstants.SPLIT_MIN_SIZE_MB,
        le=AppConstants.SPLIT_MAX_SIZE_MB,
    )
    base_filename: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _validate_split_config(self) -> "SplitJobConfig":
        if self.mode == AppConstants.SPLIT_MODE_SIZE:
            if self.max_size_mb is None:
                raise ValueError("max_size_mb is required when split mode is 'size'")
            base = str(self.base_filename or "").strip()
            if not base or "/" in base or "\\" in base or "\x00" in base or base.startswith("."):
                raise ValueError("base_filename must be a valid non-empty filename stem")
            if AppConstants.TEMP_MARKER in base.lower():
                raise ValueError("base_filename must not contain reserved temp markers")
            return self

        # Timeline mode
        if not self.cut_points_ms:
            raise ValueError("At least one cut point is required for timeline split/trim")
        prev = 0
        for cut in self.cut_points_ms:
            if cut <= prev:
                raise ValueError("cut_points_ms must be strictly ascending positive integers")
            prev = cut
        if len(self.segments) != len(self.cut_points_ms) + 1:
            raise ValueError("segments count must equal len(cut_points_ms) + 1")
        # Enforce strict contiguity between cut_points_ms and segment bounds
        for idx, seg in enumerate(self.segments):
            expected_start = 0 if idx == 0 else self.cut_points_ms[idx - 1]
            expected_end = (
                self.cut_points_ms[idx] if idx < len(self.cut_points_ms) else None
            )
            if seg.start_ms != expected_start or seg.end_ms != expected_end:
                raise ValueError(
                    f"Segment #{idx + 1} bounds ({seg.start_ms}..{seg.end_ms}) "
                    f"must align contiguously with cut_points_ms ({expected_start}..{expected_end})"
                )
        kept = [seg for seg in self.segments if seg.keep]
        if not kept:
            raise ValueError("At least one segment must be kept")
        if self.merge_kept_segments and len(kept) >= 2:
            if not self.merged_output_filename:
                raise ValueError(
                    "merged_output_filename is required when merge_kept_segments is enabled"
                )
            _validate_safe_mkv_filename(
                self.merged_output_filename, "merged_output_filename"
            )
        else:
            seen_names: set[str] = set()
            for seg in kept:
                lower_name = seg.filename.strip().lower()
                if lower_name in seen_names:
                    raise ValueError(f"Duplicate output segment filename: {seg.filename!r}")
                seen_names.add(lower_name)
        return self


class JoinJobConfig(BaseModel):
    """Lossless multi-part MKV Join / Append specification."""

    model_config = ConfigDict(frozen=True)

    part_filepaths: list[str] = Field(
        min_length=AppConstants.JOIN_MIN_FILES,
        max_length=AppConstants.JOIN_MAX_FILES,
    )
    destination_folder: str = "/"
    output_filename: str = Field(min_length=1, max_length=255)
    generate_boundary_chapters: bool = True
    delete_originals: bool = False

    @model_validator(mode="after")
    def _validate_join_config(self) -> "JoinJobConfig":
        _validate_safe_mkv_filename(self.output_filename, "output_filename")
        normalized = [p.strip().lstrip("/") for p in self.part_filepaths]
        if any(not p for p in normalized):
            raise ValueError("All part_filepaths must be non-empty")
        if len(set(normalized)) != len(normalized):
            raise ValueError("part_filepaths must not contain duplicate files")
        return self


class JobConfig(BaseModel):
    """Full remux, copy, integrity verification, sidecar export, split, or join specification."""

    model_config = ConfigDict(frozen=True)

    operation: Literal["remux", "copy", "verify", "export_subtitles", "split", "join"] = AppConstants.JOB_OP_REMUX  # type: ignore[assignment]
    copy_destination_folder: str | None = None
    verify_mode: Literal["quick", "deep"] = AppConstants.VERIFY_MODE_QUICK  # type: ignore[assignment]
    export_subtitle_track_ids: list[int] = Field(default_factory=list)
    split_config: SplitJobConfig | None = None
    join_config: JoinJobConfig | None = None
    container: ContainerMetadataConfig = Field(default_factory=ContainerMetadataConfig)
    audio_conversion: AudioConversionConfig = Field(
        default_factory=AudioConversionConfig
    )
    tracks: list[TrackEditConfig] = Field(default_factory=list)
    external_tracks: list[ExternalTrackConfig] = Field(
        default_factory=list,
        max_length=AppConstants.MAX_EXTERNAL_TRACKS_PER_JOB,
    )
    output_mode: Literal["replace", "keep_both", "save_as"] = "replace"
    output_path: str | None = None
    delete_original: bool = False
    prefer_instant_edit: bool = True
    automation_rule_id: int | None = None

    @model_validator(mode="after")
    def _validate_save_as_output_path(self) -> "JobConfig":
        if self.operation == AppConstants.JOB_OP_COPY:
            if (
                self.copy_destination_folder is None
                or not self.copy_destination_folder.strip()
            ):
                raise ValueError(
                    "copy_destination_folder is required when operation is 'copy'"
                )
            return self
        if self.operation in (AppConstants.JOB_OP_VERIFY, AppConstants.JOB_OP_EXPORT_SUBTITLES):
            return self
        if self.operation == AppConstants.JOB_OP_SPLIT:
            if self.split_config is None:
                raise ValueError("split_config is required when operation is 'split'")
            return self
        if self.operation == AppConstants.JOB_OP_JOIN:
            if self.join_config is None:
                raise ValueError("join_config is required when operation is 'join'")
            return self
        if self.output_mode == "save_as":
            if self.output_path is None or not self.output_path.strip():
                raise ValueError(
                    "output_path is required when output_mode is 'save_as'"
                )
        return self


class JobCreateRequest(BaseModel):
    """Request payload for POST /api/jobs (accepts file_id or relative filepath)."""

    model_config = ConfigDict(frozen=True)

    file_id: int | None = Field(default=None, ge=1)
    filepath: str | None = None
    config: JobConfig

    @model_validator(mode="after")
    def _validate_target_present(self) -> "JobCreateRequest":
        has_filepath = self.filepath is not None and self.filepath.strip() != ""
        if self.file_id is None and not has_filepath:
            raise ValueError("Either file_id or filepath must be provided")
        return self


class JobChangeItem(BaseModel):
    """Structured human-readable summary chip for one change applied by a job."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["added", "removed", "changed", "output"]
    label: str


class JobItemResponse(BaseModel):
    """Serialized job record returned by GET/POST/DELETE /api/jobs."""

    model_config = ConfigDict(frozen=True)

    id: str
    filepath: str
    output_filepath: str | None = None
    output_mode: str | None = None
    status: str
    stage: str | None = None
    progress: int = 0
    changes: list[JobChangeItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    error_message: str | None = None
    created_at: str
    completed_at: str | None = None
    created_by_name: str = AppConstants.AUTH_ANONYMOUS_DISPLAY_NAME
    batch_id: str | None = None
    lane: Literal["media", "io"] = AppConstants.JOB_LANE_MEDIA


class JobHistoryDeleteResponse(BaseModel):
    """Response returned when deleting one or all terminal job history entries."""

    model_config = ConfigDict(frozen=True)

    deleted: int
    id: str | None = None


class JobListResponse(BaseModel):
    """Structured active, queued, and historical job lists from GET /api/jobs."""

    model_config = ConfigDict(frozen=True)

    active: JobItemResponse | None = None
    active_jobs: list[JobItemResponse] = Field(default_factory=list)
    queued: list[JobItemResponse] = Field(default_factory=list)
    history: list[JobItemResponse] = Field(default_factory=list)


class FileRenameRequest(BaseModel):
    """Request payload for POST /api/files/{id}/rename."""

    model_config = ConfigDict(frozen=True)

    new_name: str


class OtherFileRenameRequest(BaseModel):
    """Request payload for POST /api/files/other/rename."""

    model_config = ConfigDict(frozen=True)

    filepath: str
    new_name: str


class OtherFileMoveRequest(BaseModel):
    """Request payload for POST /api/files/other/move."""

    model_config = ConfigDict(frozen=True)

    filepath: str
    destination_folder: str


class OtherFileDeleteRequest(BaseModel):
    """Request payload for POST /api/files/other/delete."""

    model_config = ConfigDict(frozen=True)

    filepath: str


class OtherFileOpResponse(BaseModel):
    """Outcome payload for rename/move/delete on non-indexed files."""

    model_config = ConfigDict(frozen=True)

    old_filepath: str
    new_filepath: str | None = None
    promoted_to_media: bool = False


class FilesMoveRequest(BaseModel):
    """Request payload for POST /api/files/move (single or multi-select)."""

    model_config = ConfigDict(frozen=True)

    file_ids: list[int] = Field(min_length=1)
    destination_folder: str


class FilesCopyRequest(BaseModel):
    """Request payload for POST /api/files/copy (single or multi-select)."""

    model_config = ConfigDict(frozen=True)

    file_ids: list[int] = Field(min_length=1)
    destination_folder: str


class FilesVerifyRequest(BaseModel):
    """Request payload for POST /api/files/verify (single or multi-select)."""

    model_config = ConfigDict(frozen=True)

    file_ids: list[int] = Field(
        min_length=1,
        max_length=AppConstants.VERIFY_MAX_FILES_PER_BATCH,
    )
    mode: Literal["quick", "deep"] = AppConstants.VERIFY_MODE_QUICK  # type: ignore[assignment]


class BatchCopyEnqueueResponse(BaseModel):
    """Aggregated outcome for POST /api/files/copy background job enqueueing."""

    model_config = ConfigDict(frozen=True)

    enqueued: int
    failed: int
    batch_id: str | None = None
    jobs: list[JobItemResponse] = Field(default_factory=list)
    results: list[BatchFileOpItemResult] = Field(default_factory=list)


class FilesDeleteRequest(BaseModel):
    """Request payload for POST /api/files/delete (single or multi-select)."""

    model_config = ConfigDict(frozen=True)

    file_ids: list[int] = Field(min_length=1)


class BatchFileOpItemResult(BaseModel):
    """Per-file outcome inside a batch move or delete operation."""

    model_config = ConfigDict(frozen=True)

    file_id: int
    filepath: str | None = None
    new_filepath: str | None = None
    ok: bool
    status_code: int
    error: str | None = None


class BatchFileOpResponse(BaseModel):
    """Aggregated outcome for batch file move or delete endpoints."""

    model_config = ConfigDict(frozen=True)

    succeeded: int
    failed: int
    results: list[BatchFileOpItemResult] = Field(default_factory=list)


class FolderRenameRequest(BaseModel):
    """Request payload for POST /api/folders/rename."""

    model_config = ConfigDict(frozen=True)

    path: str
    new_name: str


class FolderMoveRequest(BaseModel):
    """Request payload for POST /api/folders/move."""

    model_config = ConfigDict(frozen=True)

    path: str
    destination_folder: str


class FolderDeleteRequest(BaseModel):
    """Request payload for POST /api/folders/delete."""

    model_config = ConfigDict(frozen=True)

    path: str
    recursive: bool = False


class FolderOpResponse(BaseModel):
    """Outcome for folder rename, move, or delete operations."""

    model_config = ConfigDict(frozen=True)

    old_path: str
    new_path: str | None = None
    affected_files: int = 0


class ActiveJobSnapshot(BaseModel):
    """Lightweight per-lane active job state embedded in SSE reconnect snapshots."""

    model_config = ConfigDict(frozen=True)

    job_id: str
    filepath: str
    lane: Literal["media", "io"] = AppConstants.JOB_LANE_MEDIA
    stage: str | None = None
    stage_label: str | None = None
    percent: int = 0
    speed: str | None = None
    eta: str | None = None
    status: str = AppConstants.JOB_STATUS_RUNNING
    recent_logs: list[str] = Field(default_factory=list)


class JobProgressEvent(BaseModel):
    """Real-time SSE event broadcast on GET /api/jobs/stream."""

    model_config = ConfigDict(frozen=True)

    job_id: str | None = None
    filepath: str | None = None
    lane: Literal["media", "io"] = AppConstants.JOB_LANE_MEDIA
    stage: str | None = None
    stage_label: str | None = None
    percent: int = 0
    speed: str | None = None
    eta: str | None = None
    log_line: str | None = None
    recent_logs: list[str] | None = None
    active_jobs: list[ActiveJobSnapshot] | None = None
    status: str = "idle"
    warnings: list[str] = Field(default_factory=list)
    error_message: str | None = None


# ---------------------------------------------------------------------------
# Phase 13: Local Accounts, Sessions & Onboarding Schemas
# ---------------------------------------------------------------------------


class AuthUserSummary(BaseModel):
    """Public user profile returned by auth endpoints (never exposes password hashes)."""

    model_config = ConfigDict(frozen=True)

    id: int
    username: str
    display_name: str
    role: str = AppConstants.AUTH_ROLE_ADMIN
    is_anonymous: bool = False
    created_at: str


class AuthStatusResponse(BaseModel):
    """Current authentication mode, onboarding flag, and resolved user."""

    model_config = ConfigDict(frozen=True)

    auth_mode: Literal["unconfigured", "anonymous", "local"]
    authenticated: bool
    needs_setup: bool
    user: AuthUserSummary | None = None
    storage_path: str | None = None
    storage_writable: bool = True


class AuthSetupRequest(BaseModel):
    """First-run onboarding or upgrade-from-anonymous payload."""

    model_config = ConfigDict(frozen=True)

    mode: Literal["anonymous", "local"]
    username: str | None = None
    display_name: str | None = None
    password: str | None = None


class AuthLoginRequest(BaseModel):
    """Local username/password sign-in payload."""

    model_config = ConfigDict(frozen=True)

    username: str = Field(min_length=1, max_length=AppConstants.AUTH_MAX_USERNAME_LEN)
    password: str = Field(min_length=1, max_length=AppConstants.AUTH_MAX_PASSWORD_LEN)


class AuthUserCreateRequest(BaseModel):
    """Create a peer local account."""

    model_config = ConfigDict(frozen=True)

    username: str = Field(
        min_length=AppConstants.AUTH_MIN_USERNAME_LEN,
        max_length=AppConstants.AUTH_MAX_USERNAME_LEN,
    )
    display_name: str | None = Field(
        default=None, max_length=AppConstants.AUTH_MAX_DISPLAY_NAME_LEN
    )
    password: str = Field(
        min_length=AppConstants.AUTH_MIN_PASSWORD_LEN,
        max_length=AppConstants.AUTH_MAX_PASSWORD_LEN,
    )


class AuthPasswordChangeRequest(BaseModel):
    """Change current user's password."""

    model_config = ConfigDict(frozen=True)

    current_password: str = Field(
        min_length=1, max_length=AppConstants.AUTH_MAX_PASSWORD_LEN
    )
    new_password: str = Field(
        min_length=AppConstants.AUTH_MIN_PASSWORD_LEN,
        max_length=AppConstants.AUTH_MAX_PASSWORD_LEN,
    )


class AuthDisableRequest(BaseModel):
    """Switch from local auth back to anonymous passwordless mode."""

    model_config = ConfigDict(frozen=True)

    password: str = Field(min_length=1, max_length=AppConstants.AUTH_MAX_PASSWORD_LEN)


class AuthUsersListResponse(BaseModel):
    """List of local user accounts."""

    model_config = ConfigDict(frozen=True)

    users: list[AuthUserSummary] = Field(default_factory=list)


class ApiKeySummary(BaseModel):
    """Public metadata for an active API key (never exposes full key or hash)."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    key_prefix: str
    created_at: str
    creator_name: str = ""
    last_used_at: str | None = None


class ApiKeyCreateRequest(BaseModel):
    """Payload to create a new API key."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        default="Default",
        min_length=1,
        max_length=AppConstants.AUTH_API_KEY_MAX_NAME_LEN,
    )


class ApiKeyCreateResponse(BaseModel):
    """Response returned upon API key creation containing the raw token once."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    key: str
    key_prefix: str
    created_at: str
    creator_name: str = ""


class ApiKeysListResponse(BaseModel):
    """List of active API keys for the current user."""

    model_config = ConfigDict(frozen=True)

    api_keys: list[ApiKeySummary] = Field(default_factory=list)


class TestMediaGenerateRequest(BaseModel):
    """Request payload for POST /api/tools/generate-test-media."""

    __test__ = False
    model_config = ConfigDict(frozen=True)

    output_mode: Literal["video", "audio"] = AppConstants.TEST_MEDIA_OUTPUT_VIDEO
    codec: Literal["eac3", "ac3", "aac", "opus", "flac", "pcm"] = (
        AppConstants.TARGET_CODEC_EAC3
    )
    layout: Literal["1.0", "2.0", "2.1", "5.1", "7.1"] = "5.1"
    container: str | None = None
    bitrate: str | None = None
    signal_type: Literal["tones", "pink_noise"] = AppConstants.TEST_MEDIA_SIGNAL_TONES
    tone_duration_sec: float = Field(
        default=AppConstants.TEST_MEDIA_SLOT_DURATION_SEC,
        ge=AppConstants.TEST_MEDIA_MIN_SLOT_DURATION_SEC,
        le=AppConstants.TEST_MEDIA_MAX_SLOT_DURATION_SEC,
    )
    gap_duration_sec: float = Field(
        default=AppConstants.TEST_MEDIA_GAP_DURATION_SEC,
        ge=AppConstants.TEST_MEDIA_MIN_GAP_DURATION_SEC,
        le=AppConstants.TEST_MEDIA_MAX_GAP_DURATION_SEC,
    )
    include_subtitles: bool = AppConstants.TEST_MEDIA_DEFAULT_INCLUDE_SUBTITLES
    destination_dir: str = AppConstants.TEST_MEDIA_DEFAULT_DESTINATION_DIR
    filename: str | None = None


class TestMediaGenerateResponse(BaseModel):
    """Response payload returned after generating a speaker test file."""

    __test__ = False
    model_config = ConfigDict(frozen=True)

    filepath: str
    filename: str
    folder: str
    size_bytes: int
    duration_sec: float
    codec: str
    layout: str
    channels: int
    output_mode: str
    container: str
    file_id: int | None = None
    warnings: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Phase 18: Rule-Based Batch Processing & Reusable Templates Schemas
# ---------------------------------------------------------------------------


class BatchContainerRule(BaseModel):
    """Declarative container & track-naming cleanup rule for batch jobs and templates."""

    model_config = ConfigDict(frozen=True)

    title_action: Literal["clear", "keep"] = AppConstants.BATCH_TITLE_ACTION_CLEAR  # type: ignore[assignment]
    strip_global_tags: bool = True
    strip_track_tags: bool = True
    strip_attachments: bool = False
    strip_chapters: bool = False
    clear_track_names: bool = False
    smart_fill_track_names: bool = False
    rebuild_container: bool = False


class BatchAudioRule(BaseModel):
    """Declarative audio selection & conversion rule across mixed files."""

    model_config = ConfigDict(frozen=True)

    enabled: bool = True
    source_language_mode: Literal["preferred", "first_audio", "custom"] = (
        AppConstants.BATCH_AUDIO_LANG_MODE_PREFERRED  # type: ignore[assignment]
    )
    custom_source_language: str = Field(
        default=AppConstants.DEFAULT_PREFERRED_LANGUAGE,
        min_length=2,
        max_length=16,
    )
    match_condition: Literal[
        "incompatible_or_non_dolby",
        "aac_51_only",
        "any_non_target",
    ] = AppConstants.BATCH_MATCH_INCOMPATIBLE_OR_NON_DOLBY  # type: ignore[assignment]
    target_codec: Literal["eac3", "ac3", "aac", "opus", "flac"] = (
        AppConstants.TARGET_CODEC_EAC3  # type: ignore[assignment]
    )
    target_channels: int | None = Field(
        default=None,
        ge=AppConstants.MIN_AUDIO_CHANNELS,
        le=AppConstants.MAX_AUDIO_CHANNELS,
    )
    bitrate: str | None = AppConstants.DEFAULT_BITRATE
    accept_existing_dolby: bool = True
    set_as_default: bool = True
    drop_source_track: bool = False


class BatchTrackFilterRule(BaseModel):
    """Declarative language retagging and track filtering rule."""

    model_config = ConfigDict(frozen=True)

    retag_und_audio_to_preferred: bool = False
    retag_und_target_language: str = Field(
        default=AppConstants.DEFAULT_LANGUAGE,
        min_length=2,
        max_length=AppConstants.BCP47_MAX_TAG_LEN,
    )
    preferred_language: str = Field(
        default=AppConstants.DEFAULT_PREFERRED_LANGUAGE,
        min_length=2,
        max_length=AppConstants.BCP47_MAX_TAG_LEN,
    )
    keep_audio_mode: Literal["all", "preferred_only"] = (
        AppConstants.BATCH_KEEP_TRACKS_ALL  # type: ignore[assignment]
    )
    keep_audio_languages: list[str] = Field(default_factory=list)
    keep_subtitle_mode: Literal["all", "preferred_only", "none"] = (
        AppConstants.BATCH_KEEP_TRACKS_ALL  # type: ignore[assignment]
    )
    keep_subtitle_languages: list[str] = Field(default_factory=list)
    convert_styled_subs_to_srt: bool = False

    @field_validator("retag_und_target_language")
    @classmethod
    def _validate_retag_target_language(cls, value: str) -> str:
        return normalize_bcp47_language_tag(value)


class BatchRenameRule(BaseModel):
    """Declarative batch filename pattern rule (with smart episode extraction)."""

    model_config = ConfigDict(frozen=True)

    enabled: bool = False
    pattern: str = Field(
        default="",
        max_length=AppConstants.BATCH_RENAME_MAX_PATTERN_LEN,
    )
    start_number: int = Field(
        default=AppConstants.BATCH_RENAME_START_DEFAULT,
        ge=AppConstants.BATCH_RENAME_MIN_START,
        le=AppConstants.BATCH_RENAME_MAX_START,
    )


class BatchFileOverride(BaseModel):
    """Per-file user chip & filename overrides applied on top of a declarative `BatchRuleSpec`."""

    model_config = ConfigDict(frozen=True)

    audio_convert_enabled: bool | None = None
    retag_und_enabled: bool | None = None
    track_enabled: dict[int, bool] = Field(default_factory=dict)
    clear_title: bool | None = None
    strip_global_tags: bool | None = None
    strip_track_tags: bool | None = None
    strip_attachments: bool | None = None
    strip_chapters: bool | None = None
    clear_track_names: bool | None = None
    smart_fill_track_names: bool | None = None
    rebuild_container: bool | None = None
    output_filename: str | None = Field(
        default=None,
        max_length=AppConstants.BATCH_RENAME_MAX_FILENAME_LEN,
    )


class BatchFileChip(BaseModel):
    """Interactive per-file chip rendered in the Batch Dry-Run Preview list."""

    model_config = ConfigDict(frozen=True)

    chip_id: str
    category: Literal["video", "audio", "subtitle", "tag"]
    label: str
    detail: str | None = None
    diff_from: str | None = None
    diff_to: str | None = None
    selected: bool
    default_selected: bool
    overridden: bool = False
    override_key: str
    track_id: int | None = None
    disabled: bool = False
    disabled_reason: str | None = None


class BatchRuleSpec(BaseModel):
    """Unified file-agnostic rule specification for Batch Processing and Templates."""

    model_config = ConfigDict(frozen=True)

    container: BatchContainerRule = Field(default_factory=BatchContainerRule)
    audio: BatchAudioRule = Field(default_factory=BatchAudioRule)
    track_filter: BatchTrackFilterRule = Field(default_factory=BatchTrackFilterRule)
    rename: BatchRenameRule = Field(default_factory=BatchRenameRule)
    output_mode: Literal["keep_both", "replace", "save_as"] = (
        AppConstants.DEFAULT_SETTINGS_OUTPUT_MODE  # type: ignore[assignment]
    )
    destination_folder: str | None = None
    delete_original: bool = False


class BatchPreviewRequest(BaseModel):
    """Dry-run batch evaluation request (by explicit file_ids or folder path)."""

    model_config = ConfigDict(frozen=True)

    file_ids: list[int] | None = Field(
        default=None,
        max_length=AppConstants.BATCH_MAX_FILES_PER_REQUEST,
    )
    folder: str | None = None
    include_subfolders: bool = False
    rule: BatchRuleSpec = Field(default_factory=BatchRuleSpec)
    file_overrides: dict[int, BatchFileOverride] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validate_scope(self) -> "BatchPreviewRequest":
        has_ids = bool(self.file_ids and len(self.file_ids) > 0)
        has_folder = bool(self.folder and self.folder.strip())
        if not has_ids and not has_folder:
            raise ValueError("Either file_ids or folder must be provided")
        return self


class BatchFilePlan(BaseModel):
    """Compiled per-file execution plan produced by `batch_compiler.py`."""

    model_config = ConfigDict(frozen=True)

    file_id: int
    filepath: str
    filename: str
    folder: str
    size_bytes: int
    action: Literal[
        "enqueue",
        "skip_already_compliant",
        "skip_active_job",
        "skip_not_ready",
        "skip_warning",
    ]
    stage_plan: Literal["transcode_and_remux", "remux_only", "none"]
    reason: str
    source_audio_summary: str | None = None
    output_filename: str | None = None
    output_rel_path: str | None = None
    is_renamed: bool = False
    collision_error: str | None = None
    changes: list[JobChangeItem] = Field(default_factory=list)
    chips: list[BatchFileChip] = Field(default_factory=list)
    has_overrides: bool = False
    warnings: list[str] = Field(default_factory=list)
    job_config: JobConfig | None = None


class BatchInventorySummary(BaseModel):
    """Selection X-Ray heterogeneity summary across the selected media files."""

    model_config = ConfigDict(frozen=True)

    total_files: int = 0
    total_bytes: int = 0
    aac_51_count: int = 0
    dolby_count: int = 0
    other_audio_count: int = 0
    has_metadata_count: int = 0
    untagged_audio_count: int = 0
    detected_majority_audio_language: str = AppConstants.DEFAULT_LANGUAGE
    detected_audio_languages: list[str] = Field(default_factory=list)


class BatchPreviewResponse(BaseModel):
    """Complete Dry-Run Batch Preview matrix with disk-space check."""

    model_config = ConfigDict(frozen=True)

    batch_scope_label: str
    inventory: BatchInventorySummary
    items: list[BatchFilePlan] = Field(default_factory=list)
    enqueue_count: int = 0
    transcode_count: int = 0
    remux_only_count: int = 0
    skip_compliant_count: int = 0
    skip_active_job_count: int = 0
    skip_other_count: int = 0
    collision_count: int = 0
    disk_free_bytes: int = 0
    disk_required_bytes: int = 0
    disk_space_ok: bool = True
    disk_space_warning: str | None = None


class BatchEnqueueRequest(BaseModel):
    """Payload for POST /api/jobs/batch to enqueue compiled jobs."""

    model_config = ConfigDict(frozen=True)

    file_ids: list[int] = Field(
        min_length=1,
        max_length=AppConstants.BATCH_MAX_FILES_PER_REQUEST,
    )
    excluded_file_ids: list[int] = Field(
        default_factory=list,
        max_length=AppConstants.BATCH_MAX_FILES_PER_REQUEST,
    )
    rule: BatchRuleSpec = Field(default_factory=BatchRuleSpec)
    file_overrides: dict[int, BatchFileOverride] = Field(default_factory=dict)


class BatchEnqueueResponse(BaseModel):
    """Outcome payload returned by POST /api/jobs/batch."""

    model_config = ConfigDict(frozen=True)

    batch_id: str
    enqueued_count: int
    skipped_count: int
    enqueued_jobs: list[JobItemResponse] = Field(default_factory=list)
    skipped_items: list[BatchFilePlan] = Field(default_factory=list)


class JobTemplateResponse(BaseModel):
    """Reusable batch/editor template (built-in or user-saved)."""

    model_config = ConfigDict(frozen=True)

    id: str
    template_id: int | None = None
    name: str
    description: str = ""
    is_builtin: bool = False
    rule: BatchRuleSpec
    created_at: str | None = None
    updated_at: str | None = None


class JobTemplateListResponse(BaseModel):
    """List of built-in starter templates and user-saved templates."""

    model_config = ConfigDict(frozen=True)

    templates: list[JobTemplateResponse] = Field(default_factory=list)


class JobTemplateUpsertRequest(BaseModel):
    """Create or update a user-saved batch/editor template."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        min_length=AppConstants.TEMPLATE_MIN_NAME_LEN,
        max_length=AppConstants.TEMPLATE_MAX_NAME_LEN,
    )
    description: str = Field(
        default="",
        max_length=AppConstants.TEMPLATE_MAX_DESCRIPTION_LEN,
    )
    rule: BatchRuleSpec

    @model_validator(mode="after")
    def _validate_template_save_as_destination(self) -> "JobTemplateUpsertRequest":
        if self.rule.output_mode == AppConstants.OUTPUT_MODE_SAVE_AS:
            raw_dest = (self.rule.destination_folder or "").strip().replace("\\", "/")
            if not raw_dest:
                raise ValueError(
                    "Destination folder is required when template output mode is 'save_as'."
                )
            segments = [s.strip() for s in raw_dest.split("/") if s.strip() and s.strip() != "."]
            if any(s == ".." for s in segments):
                raise ValueError("Template destination folder must not contain '..' traversal segments.")
            norm_dest = "/" if not segments else "/" + "/".join(segments)
            updated_rule = self.rule.model_copy(update={"destination_folder": norm_dest})
            object.__setattr__(self, "rule", updated_rule)
        else:
            if self.rule.destination_folder is not None or self.rule.delete_original:
                updated_rule = self.rule.model_copy(
                    update={"destination_folder": None, "delete_original": False}
                )
                object.__setattr__(self, "rule", updated_rule)
        return self


class SubtitleExportRequest(BaseModel):
    """Request payload for POST /api/files/{file_id}/subtitles/export."""

    model_config = ConfigDict(frozen=True)

    track_ids: list[int] = Field(
        min_length=1,
        max_length=AppConstants.SUBTITLE_MAX_EXPORT_TRACKS,
    )

    @model_validator(mode="after")
    def _validate_unique_non_negative_ids(self) -> "SubtitleExportRequest":
        seen: set[int] = set()
        for tid in self.track_ids:
            if tid < 0:
                raise ValueError("Subtitle track IDs must be non-negative integers")
            if tid in seen:
                raise ValueError(f"Duplicate subtitle track ID: {tid}")
            seen.add(tid)
        return self


class SubtitleExportResponse(BaseModel):
    """Response payload for POST /api/files/{file_id}/subtitles/export."""

    model_config = ConfigDict(frozen=True)

    job: JobItemResponse
    track_ids: list[int]
    planned_filenames: list[str]


class CliPreviewStage(BaseModel):
    """One read-only CLI command stage returned by POST /api/jobs/preview-command."""

    model_config = ConfigDict(frozen=True)

    label: str
    tool: str
    command: str
    argv: list[str] = Field(default_factory=list)


class JobCommandPreviewResponse(BaseModel):
    """Exact shell-escaped CLI command preview generated from backend argv builders."""

    model_config = ConfigDict(frozen=True)

    mode: Literal["instant_edit", "remux", "two_stage"]
    instant_edit_eligible: bool
    instant_edit_skip_reason: str | None = None
    stages: list[CliPreviewStage] = Field(default_factory=list)


class SplitPreviewRequest(BaseModel):
    """Request payload for POST /api/files/{file_id}/split/preview and /split."""

    model_config = ConfigDict(frozen=True)

    split_config: SplitJobConfig


class SplitPreviewResponse(BaseModel):
    """Read-only preview for MKV Split / Trim."""

    model_config = ConfigDict(frozen=True)

    mode: Literal["timeline", "size"]
    destination_folder: str
    planned_outputs: list[str] = Field(default_factory=list)
    estimated_parts_count: int = 0
    collisions: list[str] = Field(default_factory=list)
    disk_space_ok: bool = True
    disk_space_warning: str | None = None
    command: str
    argv: list[str] = Field(default_factory=list)


class SplitEnqueueResponse(BaseModel):
    """Response payload for POST /api/files/{file_id}/split."""

    model_config = ConfigDict(frozen=True)

    job: JobItemResponse
    planned_outputs: list[str] = Field(default_factory=list)


class JoinPartTrackSignature(BaseModel):
    """Compact media compatibility summary for one part in a Join / Append operation."""

    model_config = ConfigDict(frozen=True)

    file_id: int
    filepath: str
    filename: str
    size_bytes: int = 0
    duration_us: int = 0
    resolution: str | None = None
    video_codec: str | None = None
    video_dynamic_range: str | None = None
    video_bit_depth: int | None = None
    video_count: int = 0
    audio_summary: str = ""
    audio_count: int = 0
    subtitle_count: int = 0


class JoinCompatibilityIssue(BaseModel):
    """One compatibility error (blocking) or warning (non-blocking) for Join / Append."""

    model_config = ConfigDict(frozen=True)

    severity: Literal["error", "warning"]
    part_index: int | None = None
    filename: str | None = None
    message: str


class JoinPreviewRequest(BaseModel):
    """Request payload for POST /api/files/join/preview and POST /api/files/join."""

    model_config = ConfigDict(frozen=True)

    file_ids: list[int] = Field(
        min_length=AppConstants.JOIN_MIN_FILES,
        max_length=AppConstants.JOIN_MAX_FILES,
    )
    destination_folder: str = "/"
    output_filename: str = Field(min_length=1, max_length=255)
    generate_boundary_chapters: bool = True
    delete_originals: bool = False

    @model_validator(mode="after")
    def _validate_unique_ids(self) -> "JoinPreviewRequest":
        _validate_safe_mkv_filename(self.output_filename, "output_filename")
        if len(set(self.file_ids)) != len(self.file_ids):
            raise ValueError("file_ids must not contain duplicate files")
        return self


class JoinPreviewResponse(BaseModel):
    """Read-only compatibility, output path, disk check, and CLI preview for Join / Append."""

    model_config = ConfigDict(frozen=True)

    status: Literal["compatible", "warning", "incompatible"]
    can_join: bool
    parts: list[JoinPartTrackSignature] = Field(default_factory=list)
    issues: list[JoinCompatibilityIssue] = Field(default_factory=list)
    destination_folder: str
    output_rel_filepath: str
    collision_exists: bool = False
    total_size_bytes: int = 0
    total_duration_us: int = 0
    disk_space_ok: bool = True
    disk_space_warning: str | None = None
    command: str
    argv: list[str] = Field(default_factory=list)


class JoinEnqueueResponse(BaseModel):
    """Response payload for POST /api/files/join."""

    model_config = ConfigDict(frozen=True)

    job: JobItemResponse
    output_rel_filepath: str
    part_count: int


# ---------------------------------------------------------------------------
# Watch-Folder Auto-Processing (Inbox Rules) Schemas
# ---------------------------------------------------------------------------
def normalize_inbox_folder_path(raw_folder: str) -> str:
    """Normalize and validate an Inbox Rule folder path, rejecting storage root `/` (Guardrail #4)."""
    cleaned = str(raw_folder or "").strip().replace("\\", "/")
    if not cleaned or "\x00" in cleaned:
        raise ValueError("folder_path must be a dedicated subfolder inside storage (e.g. /downloads)")
    segments = [seg.strip() for seg in cleaned.split("/") if seg.strip()]
    if not segments:
        raise ValueError("Storage root '/' cannot be used as an inbox folder; choose a dedicated subfolder (e.g. /downloads)")
    for seg in segments:
        if seg in (".", ".."):
            raise ValueError("folder_path must not contain relative traversal segments")
    return "/" + "/".join(segments)


class InboxRuleUpsertRequest(BaseModel):
    """Request payload for POST /api/inbox-rules and PUT /api/inbox-rules/{id}."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(min_length=1, max_length=120)
    folder_path: str = Field(min_length=1, max_length=512)
    include_subfolders: bool = False
    template_id: int = Field(ge=1)
    enabled: bool = True
    min_settle_sec: int = Field(
        default=AppConstants.INBOX_DEFAULT_SETTLE_SEC,
        ge=AppConstants.INBOX_MIN_SETTLE_SEC,
        le=AppConstants.INBOX_MAX_SETTLE_SEC,
    )
    min_file_size_mb: int = Field(
        default=AppConstants.INBOX_MIN_FILE_SIZE_MB_DEFAULT,
        ge=0,
        le=AppConstants.INBOX_MAX_FILE_SIZE_MB_LIMIT,
    )
    include_extensions: list[str] = Field(
        default_factory=lambda: list(AppConstants.INBOX_DEFAULT_EXTENSIONS)
    )
    exclude_globs: list[str] = Field(
        default_factory=lambda: list(AppConstants.INBOX_DEFAULT_EXCLUDE_GLOBS),
        max_length=AppConstants.INBOX_MAX_EXCLUDE_GLOBS,
    )
    collision_policy: Literal["skip", "auto_rename"] = (
        AppConstants.INBOX_COLLISION_SKIP  # type: ignore[assignment]
    )
    output_mode_override: Literal["replace", "keep_both", "save_as"] | None = None
    destination_folder_override: str | None = Field(default=None, max_length=512)
    delete_original_override: bool | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Rule name must not be empty")
        return cleaned

    @field_validator("folder_path")
    @classmethod
    def _validate_folder_path(cls, v: str) -> str:
        return normalize_inbox_folder_path(v)

    @field_validator("include_extensions")
    @classmethod
    def _validate_extensions(cls, v: list[str]) -> list[str]:
        normalized: list[str] = []
        for raw in v:
            ext = str(raw or "").strip().lower().lstrip(".")
            if not ext:
                continue
            if ext not in AppConstants.INBOX_ALLOWED_EXTENSIONS:
                raise ValueError(
                    f"Unsupported extension {raw!r}; allowed: {sorted(AppConstants.INBOX_ALLOWED_EXTENSIONS)}"
                )
            if ext not in normalized:
                normalized.append(ext)
        if not normalized:
            raise ValueError("At least one media extension (mkv or mp4) must be selected")
        return normalized

    @field_validator("exclude_globs")
    @classmethod
    def _validate_exclude_globs(cls, v: list[str]) -> list[str]:
        cleaned: list[str] = []
        for raw in v:
            pat = str(raw or "").strip()
            if pat and pat not in cleaned:
                cleaned.append(pat[:120])
        return cleaned

    @model_validator(mode="after")
    def _validate_output_override(self) -> "InboxRuleUpsertRequest":
        mode = self.output_mode_override
        if mode == AppConstants.OUTPUT_MODE_SAVE_AS:
            raw_dest = (self.destination_folder_override or "").strip().replace("\\", "/")
            if not raw_dest:
                raise ValueError(
                    "Destination folder is required when output mode override is 'save_as'."
                )
            segments = [s.strip() for s in raw_dest.split("/") if s.strip() and s.strip() != "."]
            if any(s == ".." for s in segments):
                raise ValueError("Destination folder must not contain '..' traversal segments.")
            norm_dest = "/" if not segments else "/" + "/".join(segments)
            object.__setattr__(self, "destination_folder_override", norm_dest)
            object.__setattr__(
                self, "delete_original_override", bool(self.delete_original_override)
            )
        else:
            object.__setattr__(self, "destination_folder_override", None)
            object.__setattr__(self, "delete_original_override", None)
        return self


class InboxRuleToggleRequest(BaseModel):
    """Request payload for PATCH /api/inbox-rules/{id}/toggle."""

    model_config = ConfigDict(frozen=True)

    enabled: bool


class InboxRuleRunNowRequest(BaseModel):
    """Optional request payload for POST /api/inbox-rules/{id}/run-now."""

    model_config = ConfigDict(frozen=True)

    excluded_file_ids: list[int] = Field(default_factory=list)


class InboxRuleStats(BaseModel):
    """Aggregate activity counters for one Inbox Rule."""

    model_config = ConfigDict(frozen=True)

    queued: int = 0
    skipped: int = 0
    conflict: int = 0
    ignored_filter: int = 0
    error: int = 0


class InboxRuleResponse(BaseModel):
    """Serialized Inbox Rule returned by API endpoints."""

    model_config = ConfigDict(frozen=True)

    id: int
    name: str
    folder_path: str
    include_subfolders: bool
    template_id: int
    template_name: str
    template_output_mode: str = AppConstants.DEFAULT_SETTINGS_OUTPUT_MODE
    template_destination_folder: str | None = None
    template_delete_original: bool = False
    output_mode_override: Literal["replace", "keep_both", "save_as"] | None = None
    destination_folder_override: str | None = None
    delete_original_override: bool | None = None
    effective_output_mode: str = AppConstants.DEFAULT_SETTINGS_OUTPUT_MODE
    effective_destination_folder: str | None = None
    effective_delete_original: bool = False
    folder_exists: bool = True
    last_run_filename: str | None = None
    last_run_outcome: str | None = None
    last_run_at: str | None = None
    enabled: bool
    min_settle_sec: int
    min_file_size_mb: int
    include_extensions: list[str]
    exclude_globs: list[str]
    collision_policy: Literal["skip", "auto_rename"]
    last_triggered_at: str | None = None
    created_at: str
    updated_at: str
    stats: InboxRuleStats = Field(default_factory=InboxRuleStats)


class InboxRuleListResponse(BaseModel):
    """Response payload for GET /api/inbox-rules."""

    model_config = ConfigDict(frozen=True)

    rules: list[InboxRuleResponse] = Field(default_factory=list)
    watch_mode: Literal["off", "watch", "poll"] = AppConstants.DEFAULT_WATCH_MODE  # type: ignore[assignment]
    watcher_active: bool = False


class InboxRuleRunItem(BaseModel):
    """One activity log entry for an Inbox Rule."""

    model_config = ConfigDict(frozen=True)

    id: int
    rule_id: int
    filepath: str
    filename: str
    size_bytes: int
    outcome: str
    reason: str | None = None
    job_id: str | None = None
    created_at: str


class InboxRuleRunsResponse(BaseModel):
    """Response payload for GET /api/inbox-rules/{id}/runs."""

    model_config = ConfigDict(frozen=True)

    rule_id: int
    runs: list[InboxRuleRunItem] = Field(default_factory=list)


class InboxRuleDryRunResponse(BaseModel):
    """Dry-run evaluation of an Inbox Rule against currently indexed files in its folder."""

    model_config = ConfigDict(frozen=True)

    rule_id: int
    filtered_out_count: int = 0
    filtered_out_files: list[str] = Field(default_factory=list)
    preview: BatchPreviewResponse


class InboxRuleRunNowResponse(BaseModel):
    """Response payload for POST /api/inbox-rules/{id}/run-now."""

    model_config = ConfigDict(frozen=True)

    rule_id: int
    enqueued_count: int = 0
    skipped_count: int = 0
    conflict_count: int = 0
    filtered_out_count: int = 0
    jobs: list[JobItemResponse] = Field(default_factory=list)


class EngineProcessMetric(BaseModel):
    """Aggregated CPU and RSS usage for one active spawned media engine binary."""

    model_config = ConfigDict(frozen=True)

    name: str
    count: int = 1
    cpu_percent: float = 0.0
    ram_bytes: int = 0


class ScratchDiskMetric(BaseModel):
    """Disk headroom for MKV Forge's effective Stage-1 scratch/temp directory."""

    model_config = ConfigDict(frozen=True)

    path_label: str
    free_bytes: int = 0
    total_bytes: int = 0
    used_percent: float = 0.0
    is_separate_mount: bool = False
    is_low: bool = False
    should_display: bool = False


class SystemMetricsResponse(BaseModel):
    """Live Host Total vs. MKV Forge (app + spawned children) telemetry snapshot."""

    model_config = ConfigDict(frozen=True)

    status: Literal["idle", "busy"] = "idle"
    platform: str = "other"
    cpu_cores: float = 1.0
    app_cpu_percent: float = 0.0
    host_cpu_percent: float = 0.0
    app_ram_bytes: int = 0
    app_ram_percent: float = 0.0
    host_ram_used_bytes: int = 0
    host_ram_total_bytes: int = 0
    host_ram_percent: float = 0.0
    engines: list[EngineProcessMetric] = Field(default_factory=list)
    active_jobs_count: int = 0
    queued_jobs_count: int = 0
    scan_running: bool = False
    scratch: ScratchDiskMetric | None = None
    sampled_at: str


class MediaUploadInitRequest(BaseModel):
    """Request payload for POST /api/uploads/media/init."""

    model_config = ConfigDict(frozen=True)

    folder_path: str = "/"
    filename: str = Field(..., min_length=1, max_length=255)
    total_size: int = Field(..., ge=0)
    file_mtime: int = Field(default=0, ge=0)
    conflict_policy: Literal["auto_rename", "skip", "overwrite"] = "auto_rename"


class MediaUploadInitResponse(BaseModel):
    """Response payload for POST /api/uploads/media/init."""

    model_config = ConfigDict(frozen=True)

    session_id: str | None = None
    folder_path: str
    filename: str
    total_size: int
    bytes_received: int = 0
    chunk_size: int = AppConstants.MEDIA_UPLOAD_CHUNK_SIZE_BYTES
    conflict_policy: Literal["auto_rename", "skip", "overwrite"] = "auto_rename"
    resumed: bool = False
    already_exists: bool = False
    existing_filepath: str | None = None


class MediaUploadStatusResponse(BaseModel):
    """Response payload for GET /api/uploads/media/{id} and PUT /chunk."""

    model_config = ConfigDict(frozen=True)

    session_id: str
    folder_path: str
    filename: str
    total_size: int
    bytes_received: int
    chunk_size: int = AppConstants.MEDIA_UPLOAD_CHUNK_SIZE_BYTES
    conflict_policy: Literal["auto_rename", "skip", "overwrite"] = "auto_rename"


class MediaUploadCompleteResponse(BaseModel):
    """Response payload for POST /api/uploads/media/{id}/complete."""

    model_config = ConfigDict(frozen=True)

    session_id: str
    filepath: str
    folder_path: str
    filename: str
    size_bytes: int
    is_media: bool = False
    file_id: int | None = None
    renamed: bool = False


class MediaUploadPendingItem(BaseModel):
    """One active (another device) or interrupted server upload session."""

    model_config = ConfigDict(frozen=True)

    session_id: str
    folder_path: str
    filename: str
    total_size: int
    file_mtime: int
    bytes_received: int
    conflict_policy: str
    updated_at: str
    is_active: bool = False


class MediaUploadPendingListResponse(BaseModel):
    """Response payload for GET /api/uploads/media/pending."""

    model_config = ConfigDict(frozen=True)

    sessions: list[MediaUploadPendingItem] = Field(default_factory=list)




