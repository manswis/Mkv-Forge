"""Exhaustive unit, real-FFmpeg, API, and frontend JS tests for Subtitle Conversion & Sidecar Export."""

from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from pydantic import ValidationError

from app.config import AppConstants, Settings
from app.db.repositories import (
    JobRepository,
    MediaFileRepository,
    MediaFileUpsert,
    utc_now_iso,
)
from app.models.schemas import (
    BatchRuleSpec,
    BatchTrackFilterRule,
    ExternalTrackConfig,
    JobConfig,
    SubtitleExportRequest,
    TrackEditConfig,
)
from app.services.batch_compiler import compile_batch_rule_for_file
from app.services.job_summary import summarize_job_changes
from app.services.library_events import LibraryEventBroker
from app.services.media_info_extractor import extract_media_file_info
from app.services.mkv_builder import build_mkvmerge_command
from app.services.mkv_runner import execute_two_stage_pipeline
from app.services.mkvpropedit_runner import can_use_instant_header_edit
from app.services.probe_parser import parse_mkvmerge_json
from app.services.folder_service import search_storage_other_files
from app.services.subtitle_service import (
    SubtitleConflictError,
    SubtitleConversionError,
    SubtitleExtractSpec,
    build_mkvextract_tracks_command,
    build_multi_subtitle_extract_command,
    build_sidecar_srt_path,
    can_use_mkvextract_for_subtitles,
    classify_subtitle_track,
    convert_external_subtitle_to_srt,
    decode_subtitle_bytes_to_utf8_text,
    discover_sidecar_subtitles_sync,
    execute_subtitle_export,
    extract_embedded_subtitles_to_srt,
    find_conflicting_media_replace_job,
    format_sidecar_language_tag,
    is_convertible_external_subtitle,
    is_text_subtitle_kind,
    normalize_external_subtitle_to_utf8_sync,
    parse_mkvextract_progress_line,
    resolve_exportable_subtitle_tracks,
    sanitize_srt_text,
)
from app.services.upload_service import UploadService

HAS_FFMPEG = shutil.which("ffmpeg") is not None
HAS_MKVMERGE = shutil.which("mkvmerge") is not None
INDEX_HTML_PATH = Path(__file__).resolve().parents[2] / "app" / "static" / "index.html"
JS_DIR = Path(__file__).resolve().parents[2] / "app" / "static" / "js"


def _sample_ass_content(*, include_drawing_only_cue: bool = True, text_line: str = r"{\an8\pos(320,40)}Hello {\i1}world{\i0}\Ncafé line") -> str:
    drawing = (
        "Dialogue: 0,0:00:02.00,0:00:03.00,Default,,0,0,0,,{\\p1}m 0 0 l 100 0 100 100 0 100{\\p0}\n"
        if include_drawing_only_cue
        else ""
    )
    return (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1920\n"
        "PlayResY: 1080\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Default,Arial,48,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,2,10,10,10,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        f"Dialogue: 0,0:00:00.20,0:00:01.50,Default,,0,0,0,,{text_line}\n"
        f"{drawing}"
    )


def _sample_vtt_content() -> str:
    return (
        "WEBVTT\n\n"
        "00:00:00.200 --> 00:00:01.500 align:center\n"
        "<v Alice><c.yellow>Bonjour café</c></v>\n"
    )


def _sample_raw_probe_with_subtitles() -> dict:
    return {
        "container": {"type": "Matroska", "properties": {"duration": 5_000_000_000}},
        "tracks": [
            {
                "id": 0,
                "type": "video",
                "codec": "HEVC",
                "properties": {
                    "codec_id": "V_MPEGH/ISO/HEVC",
                    "pixel_dimensions": "1920x1080",
                    "language": "und",
                    "default_track": True,
                },
            },
            {
                "id": 1,
                "type": "audio",
                "codec": "E-AC-3",
                "properties": {
                    "codec_id": "A_EAC3",
                    "audio_channels": 6,
                    "language": "eng",
                    "default_track": True,
                },
            },
            {
                "id": 2,
                "type": "subtitles",
                "codec": "SubStationAlpha",
                "properties": {
                    "codec_id": "S_TEXT/ASS",
                    "language": "eng",
                    "track_name": "English Styled",
                    "default_track": True,
                    "forced_track": False,
                    "flag_hearing_impaired": False,
                    "text_subtitles": True,
                },
            },
            {
                "id": 3,
                "type": "subtitles",
                "codec": "SubRip/SRT",
                "properties": {
                    "codec_id": "S_TEXT/UTF8",
                    "language": "hin",
                    "track_name": "Hindi Forced",
                    "default_track": False,
                    "forced_track": True,
                    "flag_hearing_impaired": False,
                    "text_subtitles": True,
                },
            },
            {
                "id": 4,
                "type": "subtitles",
                "codec": "HDMV PGS",
                "properties": {
                    "codec_id": "S_HDMV/PGS",
                    "language": "eng",
                    "track_name": "English PGS",
                    "default_track": False,
                    "forced_track": False,
                    "text_subtitles": False,
                },
            },
            {
                "id": 5,
                "type": "subtitles",
                "codec": "WebVTT",
                "properties": {
                    "codec_id": "S_TEXT/WEBVTT",
                    "language": "eng",
                    "language_ietf": "en",
                    "track_name": "English SDH",
                    "default_track": False,
                    "forced_track": False,
                    "flag_hearing_impaired": True,
                    "text_subtitles": True,
                },
            },
        ],
        "global_tags": [],
        "track_tags": [],
        "attachments": [],
        "chapters": [],
    }


def _seed_media_row(
    repo: MediaFileRepository,
    storage_dir: Path,
    *,
    rel_filepath: str = "Movie.mkv",
    raw_probe: dict | None = None,
) -> int:
    disk_path = storage_dir / rel_filepath
    disk_path.parent.mkdir(parents=True, exist_ok=True)
    if not disk_path.exists():
        disk_path.write_bytes(b"\x1a\x45\xdf\xa3" + b"\x00" * 512)
    payload = raw_probe if raw_probe is not None else _sample_raw_probe_with_subtitles()
    return repo.upsert(
        MediaFileUpsert(
            filepath=rel_filepath,
            folder="/",
            filename=Path(rel_filepath).name,
            size_bytes=disk_path.stat().st_size,
            mtime=disk_path.stat().st_mtime,
            duration_us=5_000_000,
            resolution="1080p",
            video_codec="HEVC",
            audio_summary_json=json.dumps(
                [{"codec": "EAC3", "channels": 6, "channel_layout": "5.1", "language": "eng"}]
            ),
            subtitle_count=4,
            container_title="",
            has_global_tags=False,
            has_aac_51=False,
            has_ac3_eac3=True,
            raw_json=json.dumps(payload),
            scanned_at=utc_now_iso(),
        )
    )


class TestSubtitlePureClassificationSanitizerAndNaming:
    """Pure unit tests covering positive, negative, and boundary cases."""

    def test_classify_subtitle_track_all_formats(self) -> None:
        assert classify_subtitle_track("SubRip/SRT", "S_TEXT/UTF8", True) == "srt"
        assert classify_subtitle_track("SubStationAlpha", "S_TEXT/ASS", True) == "styled_text"
        assert classify_subtitle_track("SubStationAlpha", "S_TEXT/SSA", True) == "styled_text"
        assert classify_subtitle_track("WebVTT", "S_TEXT/WEBVTT", True) == "styled_text"
        assert classify_subtitle_track("Timed Text", "tx3g", True) == "styled_text"
        assert classify_subtitle_track("mov_text", "mov_text", None) == "styled_text"
        assert classify_subtitle_track("HDMV PGS", "S_HDMV/PGS", False) == "bitmap"
        assert classify_subtitle_track("VobSub", "S_VOBSUB", False) == "bitmap"
        assert classify_subtitle_track("DVD Subtitle", "dvd_subtitle", None) == "bitmap"
        assert classify_subtitle_track("Unknown", None, False) == "bitmap"
        assert classify_subtitle_track("Unknown", None, None) == "unknown"

        assert is_text_subtitle_kind("srt") is True
        assert is_text_subtitle_kind("styled_text") is True
        assert is_text_subtitle_kind("bitmap") is False
        assert is_text_subtitle_kind("unknown") is False
        assert is_text_subtitle_kind(None) is False

        assert is_convertible_external_subtitle("movie.ass") is True
        assert is_convertible_external_subtitle("MOVIE.SSA") is True
        assert is_convertible_external_subtitle("subs.vtt") is True
        assert is_convertible_external_subtitle("subs.srt") is False
        assert is_convertible_external_subtitle("subs.sup") is False

    def test_probe_parser_and_media_info_populate_subtitle_index_and_kind(self) -> None:
        raw = _sample_raw_probe_with_subtitles()
        probe = parse_mkvmerge_json(raw)
        subs = [t for t in probe.tracks if t.type == "subtitles"]
        assert [(s.id, s.subtitle_index, s.subtitle_format_kind) for s in subs] == [
            (2, 0, "styled_text"),
            (3, 1, "srt"),
            (4, 2, "bitmap"),
            (5, 3, "styled_text"),
        ]

        row = {
            "id": 1,
            "filepath": "Movie.mkv",
            "folder": "/",
            "filename": "Movie.mkv",
            "size_bytes": 1000,
            "mtime": 10.0,
            "duration_us": 5_000_000,
            "scanned_at": utc_now_iso(),
        }
        info = extract_media_file_info(row, raw)
        assert [
            (s.id, s.subtitle_index, s.subtitle_format_kind) for s in info.subtitle_tracks
        ] == [
            (2, 0, "styled_text"),
            (3, 1, "srt"),
            (4, 2, "bitmap"),
            (5, 3, "styled_text"),
        ]

    def test_sanitize_srt_text_strips_ass_vtt_and_drops_drawing_cues(self) -> None:
        raw = (
            "\ufeff1\r\n"
            "00:00:00,200 --> 00:00:01,500 X1:10 Y1:20\r\n"
            r"{\an8\pos(320,40)}<i>Hello</i> {laughter}\N<font color='#fff'><c.y>World\h!</c></font>"
            "\r\n\r\n"
            "2\r\n"
            "00:00:02,000 --> 00:00:03,000\r\n"
            r"{\p1}m 0 0 l 100 0 100 100{\p0}"
            "\r\n\r\n"
            "3\r\n"
            "00:00:04,000 --> 00:00:05,500\r\n"
            "<v Speaker>Line two</v>\r\n"
        )
        cleaned, count = sanitize_srt_text(raw)
        assert count == 2
        assert "{\\an8" not in cleaned
        assert "{\\p1" not in cleaned
        assert "<font" not in cleaned
        assert "<c.y>" not in cleaned
        assert "<v Speaker>" not in cleaned
        assert "<i>Hello</i> {laughter}" in cleaned
        assert "World !" in cleaned
        assert "\r" not in cleaned
        assert not cleaned.startswith("\ufeff")
        # Re-indexed sequentially: 1 and 2 (cue 2 drawing dropped!)
        assert cleaned.startswith("1\n00:00:00,200 --> 00:00:01,500\n")
        assert "\n\n2\n00:00:04,000 --> 00:00:05,500\nLine two\n" in cleaned

    def test_sanitize_srt_text_returns_zero_cues_for_empty_or_drawing_only(self) -> None:
        assert sanitize_srt_text("") == ("", 0)
        assert sanitize_srt_text("   \n\n") == ("", 0)
        drawing_only = "1\n00:00:01,000 --> 00:00:02,000\n{\\p1}m 0 0 l 50 50{\\p0}\n"
        assert sanitize_srt_text(drawing_only) == ("", 0)

    def test_decode_and_normalize_utf16_utf8bom_and_latin1(self, tmp_path: Path) -> None:
        # UTF-16 LE BOM
        utf16_file = tmp_path / "sub_utf16.ass"
        utf16_file.write_bytes(_sample_ass_content().encode("utf-16"))
        out_path, tmp_copy = normalize_external_subtitle_to_utf8_sync(utf16_file, tmp_path)
        assert tmp_copy is not None and out_path == tmp_copy
        assert "café" in out_path.read_text(encoding="utf-8")

        # Latin-1 / CP1252 without BOM
        latin_file = tmp_path / "sub_latin.vtt"
        latin_file.write_bytes("WEBVTT\n\n00:00:00.100 --> 00:00:01.000\ncafé — naïve\n".encode("cp1252"))
        out_latin, tmp_latin = normalize_external_subtitle_to_utf8_sync(latin_file, tmp_path)
        assert tmp_latin is not None
        assert "café — naïve" in out_latin.read_text(encoding="utf-8")

        # Clean UTF-8 passes through without creating a temp copy
        utf8_file = tmp_path / "clean.vtt"
        utf8_file.write_text(_sample_vtt_content(), encoding="utf-8")
        out_utf8, tmp_utf8 = normalize_external_subtitle_to_utf8_sync(utf8_file, tmp_path)
        assert tmp_utf8 is None and out_utf8 == utf8_file

        # Empty file rejected
        with pytest.raises(SubtitleConversionError, match="empty"):
            decode_subtitle_bytes_to_utf8_text(b"", filename="empty.ass")

    def test_sidecar_naming_and_safe_collision_autoincrement(self, tmp_path: Path) -> None:
        media = tmp_path / "Dune 2021.mkv"
        media.write_bytes(b"x")

        assert format_sidecar_language_tag("eng") == "en"
        assert format_sidecar_language_tag("hin") == "hi"
        assert format_sidecar_language_tag("por", "pt-BR") == "pt-BR"
        assert format_sidecar_language_tag("und") is None

        p1 = build_sidecar_srt_path(media, language="eng")
        assert p1.name == "Dune 2021.en.srt"

        # Existing on-disk file auto-increments instead of overwriting
        p1.write_text("existing", encoding="utf-8")
        p2 = build_sidecar_srt_path(media, language="eng")
        assert p2.name == "Dune 2021.en.2.srt"

        # Intra-batch reserved_paths avoids collisions between two English tracks
        reserved = {p2}
        p3 = build_sidecar_srt_path(media, language="eng", reserved_paths=reserved)
        assert p3.name == "Dune 2021.en.3.srt"

        # Forced & SDH tags + undetermined language
        assert build_sidecar_srt_path(media, language="hin", forced=True).name == "Dune 2021.hi.forced.srt"
        assert build_sidecar_srt_path(media, language="eng", hearing_impaired=True).name == "Dune 2021.en.sdh.srt"
        assert build_sidecar_srt_path(media, language="und").name == "Dune 2021.srt"

    def test_single_pass_multi_output_ffmpeg_command_shape(self, tmp_path: Path) -> None:
        media = tmp_path / "Movie.mkv"
        specs = [
            SubtitleExtractSpec(track_id=2, subtitle_index=0, temp_output_path=tmp_path / "t2.srt"),
            SubtitleExtractSpec(track_id=5, subtitle_index=3, temp_output_path=tmp_path / "t5.srt"),
        ]
        argv = build_multi_subtitle_extract_command(media, specs)
        assert argv.count("-i") == 1
        assert argv.count("-map") == 2
        assert "0:s:0" in argv and "0:s:3" in argv
        assert str(tmp_path / "t2.srt") in argv
        assert str(tmp_path / "t5.srt") in argv
        with pytest.raises(ValueError):
            build_multi_subtitle_extract_command(media, [])

    async def test_library_broker_isolates_metadata_from_concurrent_watcher_disk_events(
        self,
    ) -> None:
        """Regression guard: watcher creating Movie.en.srt must NEVER promote metadata into a batch disk warning for Movie.mkv."""
        broker = LibraryEventBroker(coalesce_sec=1.0)
        received = []
        q: asyncio.Queue = asyncio.Queue(maxsize=10)
        broker._subscribers.add(q)

        broker.record_change(
            action=AppConstants.LIBRARY_EVENT_ACTION_METADATA,
            filepath="movies/Movie.mkv",
            file_id=42,
        )
        broker.record_change(
            action="updated",
            filepath="movies/Movie.en.srt",
        )
        broker.flush_now()

        while not q.empty():
            received.append(q.get_nowait())

        assert len(received) == 2
        disk_ev = next(e for e in received if e.action != AppConstants.LIBRARY_EVENT_ACTION_METADATA)
        meta_ev = next(e for e in received if e.action == AppConstants.LIBRARY_EVENT_ACTION_METADATA)
        assert disk_ev.action == "updated"
        assert disk_ev.filepaths == ["movies/Movie.en.srt"]
        assert disk_ev.file_ids == []
        assert meta_ev.filepaths == ["movies/Movie.mkv"]
        assert meta_ev.file_ids == [42]


class TestSubtitleSchemasBuilderSummaryAndBatch:
    """Tests for schema validation, mkvmerge builder, mkvpropedit bypass, summary, and batch."""

    def test_schema_validators_block_invalid_convert_to_srt_combinations(self) -> None:
        with pytest.raises(ValidationError):
            TrackEditConfig(id=1, type="audio", enabled=True, convert_to_srt=True)
        with pytest.raises(ValidationError):
            TrackEditConfig(id=2, type="subtitles", enabled=False, convert_to_srt=True)
        with pytest.raises(ValidationError):
            ExternalTrackConfig(
                id="ext-1", kind="audio", source="storage", path="a.ac3", convert_to_srt=True
            )
        with pytest.raises(ValidationError):
            SubtitleExportRequest(track_ids=[])
        with pytest.raises(ValidationError):
            SubtitleExportRequest(track_ids=[2, 2])
        with pytest.raises(ValidationError):
            SubtitleExportRequest(track_ids=[-1])

    def test_mkv_builder_replaces_embedded_sub_in_exact_track_order_and_bypasses_propedit(
        self, tmp_path: Path
    ) -> None:
        src = tmp_path / "Movie.mkv"
        out_tmp = tmp_path / "Movie.mkv.mkvforge.tmp"
        sub2_srt = tmp_path / "Movie.track2.mkvforge.sub.srt"
        config = JobConfig(
            tracks=[
                TrackEditConfig(id=0, type="video", enabled=True),
                TrackEditConfig(id=1, type="audio", enabled=True, default_track=True),
                TrackEditConfig(
                    id=2,
                    type="subtitles",
                    enabled=True,
                    track_name="English Clean",
                    language="eng",
                    default_track=True,
                    forced_track=False,
                    flag_hearing_impaired=True,
                    convert_to_srt=True,
                ),
                TrackEditConfig(id=3, type="subtitles", enabled=True, language="hin"),
            ],
        )

        # mkvpropedit MUST be bypassed when convert_to_srt is set
        propedit_ok, reason = can_use_instant_header_edit(
            src, config, source_tracks=parse_mkvmerge_json(_sample_raw_probe_with_subtitles()).tracks[:4], binary_available=True
        )
        assert propedit_ok is False
        assert reason is not None and "subtitle" in reason.lower()

        argv = build_mkvmerge_command(
            src,
            out_tmp,
            config,
            converted_subtitle_tracks=[(config.tracks[2], sub2_srt)],
        )
        # Source file is index 0; converted track #2 SRT is index 1
        assert "--subtitle-tracks" in argv
        sub_idx = argv.index("--subtitle-tracks")
        assert argv[sub_idx + 1] == "3"  # Track 2 excluded from source!
        assert "--hearing-impaired-flag" in argv
        assert "0:yes" in argv
        assert str(sub2_srt) in argv
        # Exact original order preserved: video(0:0), audio(0:1), converted sub2(1:0), sub3(0:3)
        order_idx = argv.index("--track-order")
        assert argv[order_idx + 1] == "0:0,0:1,1:0,0:3"

        # Mismatched converted_subtitle_tracks raises ValueError
        with pytest.raises(ValueError, match="converted_subtitle_tracks"):
            build_mkvmerge_command(src, out_tmp, config, converted_subtitle_tracks=[])

        # Architect guard: converted default subtitle demotes any duplicate default on kept source subtitle
        double_def_cfg = JobConfig(
            tracks=[
                TrackEditConfig(id=0, type="video", enabled=True),
                TrackEditConfig(id=2, type="subtitles", enabled=True, default_track=True, convert_to_srt=True),
                TrackEditConfig(id=3, type="subtitles", enabled=True, default_track=True, convert_to_srt=False),
            ]
        )
        dd_argv = build_mkvmerge_command(
            src, out_tmp, double_def_cfg, converted_subtitle_tracks=[(double_def_cfg.tracks[1], sub2_srt)]
        )
        assert "3:no" in dd_argv  # Kept source sub #3 demoted because converted sub #2 owns default!
        assert "0:yes" in dd_argv

    def test_job_summary_formats_export_and_converted_subtitles(self) -> None:
        op, changes = summarize_job_changes(
            json.dumps({"operation": "export_subtitles", "export_subtitle_track_ids": [2, 5]}),
            filepath="Movie.mkv",
            output_filepath="Movie.en.srt",
        )
        assert op == AppConstants.JOB_OP_EXPORT_SUBTITLES
        assert any("Exported 2 subtitles" in c.label and "Movie.en.srt" in c.label for c in changes)

        remux_cfg = JobConfig(
            tracks=[
                TrackEditConfig(id=0, type="video", enabled=True),
                TrackEditConfig(id=2, type="subtitles", enabled=True, convert_to_srt=True),
            ],
            external_tracks=[
                ExternalTrackConfig(
                    id="ext-1",
                    kind="subtitles",
                    source="storage",
                    path="sub.ass",
                    original_filename="sub.ass",
                    language="eng",
                    convert_to_srt=True,
                )
            ],
        )
        _, remux_changes = summarize_job_changes(
            remux_cfg.model_dump_json(), filepath="Movie.mkv"
        )
        assert any("Converted 1 subtitle → SRT" in c.label for c in remux_changes)
        assert any("Imported Sub" in c.label and "→ SRT" in c.label for c in remux_changes)

    def test_batch_compiler_converts_styled_subs_only_and_skips_srt_and_pgs(self) -> None:
        raw = _sample_raw_probe_with_subtitles()
        row = {
            "id": 10,
            "filepath": "Show/E01.mkv",
            "folder": "/Show",
            "filename": "E01.mkv",
            "size_bytes": 1000,
            "mtime": 1.0,
            "duration_us": 5_000_000,
            "resolution": "1080p",
            "video_codec": "HEVC",
            "audio_summary_json": json.dumps(
                [{"codec": "EAC3", "channels": 6, "channel_layout": "5.1", "language": "eng"}]
            ),
            "subtitle_count": 4,
            "container_title": "",
            "has_global_tags": 0,
            "has_aac_51": 0,
            "has_ac3_eac3": 1,
            "raw_json": json.dumps(raw),
            "scanned_at": utc_now_iso(),
        }
        rule = BatchRuleSpec(
            container={"title_action": "keep", "strip_global_tags": False, "strip_track_tags": False, "strip_attachments": False, "smart_fill_track_names": False},
            audio={"enabled": False},
            track_filter=BatchTrackFilterRule(convert_styled_subs_to_srt=True),
        )
        plan = compile_batch_rule_for_file(row, rule, active_job_filepaths=set())
        job_cfg = plan.job_config
        assert plan.action == AppConstants.BATCH_PLAN_ACTION_ENQUEUE
        assert job_cfg is not None
        conv_by_id = {t.id: t.convert_to_srt for t in job_cfg.tracks if t.type == "subtitles"}
        assert conv_by_id == {
            2: True,   # ASS -> convert
            3: False,  # Already SRT -> untouched
            4: False,  # Bitmap PGS -> untouched
            5: True,   # WebVTT -> convert
        }
        chips_by_id = {c.chip_id: c for c in plan.chips}
        assert chips_by_id["sub_track:2"].diff_to == "SRT"
        assert chips_by_id["sub_track:5"].diff_to == "SRT"
        assert chips_by_id["sub_track:3"].diff_to is None
        assert chips_by_id["sub_track:4"].diff_to is None


@pytest.mark.skipif(not HAS_FFMPEG, reason="Requires ffmpeg")
class TestSubtitleRealFFmpegEndToEnd:
    """Real FFmpeg end-to-end verification of all 3 guardrails."""

    async def test_external_utf16_ass_latin1_vtt_and_drawing_only_guard(
        self, tmp_path: Path
    ) -> None:
        # 1. UTF-16 LE ASS with override tags + drawing cue -> clean UTF-8 SRT
        ass_path = tmp_path / "styled_utf16.ass"
        ass_path.write_bytes(_sample_ass_content(include_drawing_only_cue=True).encode("utf-16"))
        out_srt = tmp_path / "out_ass.srt"
        cues = await convert_external_subtitle_to_srt(ass_path, out_srt)
        assert cues == 1
        text = out_srt.read_text(encoding="utf-8")
        assert "Hello" in text and "café line" in text
        assert "{\\an8" not in text and "{\\p1" not in text

        # 2. Latin-1 VTT -> clean UTF-8 SRT
        vtt_path = tmp_path / "styled_latin1.vtt"
        vtt_path.write_bytes(_sample_vtt_content().encode("cp1252"))
        out_vtt_srt = tmp_path / "out_vtt.srt"
        vtt_cues = await convert_external_subtitle_to_srt(vtt_path, out_vtt_srt)
        assert vtt_cues == 1
        vtt_text = out_vtt_srt.read_text(encoding="utf-8")
        assert "Bonjour café" in vtt_text and "<v Alice>" not in vtt_text

        # 3. Guardrail #3: Pure {\p1} drawing-only ASS fails cleanly & writes NO 0-byte SRT!
        drawing_ass = tmp_path / "drawing_only.ass"
        drawing_ass.write_text(
            _sample_ass_content(
                include_drawing_only_cue=False,
                text_line=r"{\p1}m 0 0 l 200 0 200 200{\p0}",
            ),
            encoding="utf-8",
        )
        empty_out = tmp_path / "must_not_exist.srt"
        with pytest.raises(SubtitleConversionError, match="0 text cues"):
            await convert_external_subtitle_to_srt(drawing_ass, empty_out)
        assert not empty_out.exists()

    async def test_single_pass_multi_track_export_mkv_and_mp4_mov_text_and_pipeline_stage1(
        self, tmp_path: Path, db_manager, test_settings: Settings
    ) -> None:
        storage = test_settings.storage_dir
        storage.mkdir(exist_ok=True)

        ass1 = tmp_path / "en.ass"
        ass1.write_text(_sample_ass_content(include_drawing_only_cue=True), encoding="utf-8")
        srt2 = tmp_path / "hi.srt"
        srt2.write_text("1\n00:00:00,200 --> 00:00:01,500\nNamaste forced\n", encoding="utf-8")

        # Build synthetic MKV with 1 video + 1 audio + 2 text subs (ASS + SRT)
        mkv_path = storage / "Sample.mkv"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=black:s=160x90:d=2",
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo:d=2",
                "-i", str(ass1),
                "-i", str(srt2),
                "-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0", "-map", "3:s:0",
                "-c:v", "libx264", "-t", "2",
                "-c:a", "ac3",
                "-c:s:0", "ass", "-metadata:s:s:0", "language=eng",
                "-c:s:1", "srt", "-metadata:s:s:1", "language=hin", "-disposition:s:1", "forced",
                str(mkv_path),
            ],
            check=True,
        )
        probe_raw = {
            "container": {"type": "Matroska", "properties": {"duration": 2_000_000_000}},
            "tracks": [
                {"id": 0, "type": "video", "codec": "AVC", "properties": {"codec_id": "V_MPEG4/ISO/AVC", "language": "und", "default_track": True}},
                {"id": 1, "type": "audio", "codec": "AC-3", "properties": {"codec_id": "A_AC3", "audio_channels": 2, "language": "eng", "default_track": True}},
                {"id": 2, "type": "subtitles", "codec": "SubStationAlpha", "properties": {"codec_id": "S_TEXT/ASS", "language": "eng", "default_track": True, "text_subtitles": True}},
                {"id": 3, "type": "subtitles", "codec": "SubRip/SRT", "properties": {"codec_id": "S_TEXT/UTF8", "language": "hin", "forced_track": True, "text_subtitles": True}},
            ],
            "global_tags": [], "track_tags": [], "attachments": [], "chapters": [],
        }
        parsed = parse_mkvmerge_json(probe_raw)
        sub_tracks = [t for t in parsed.tracks if t.type == "subtitles"]
        assert len(sub_tracks) == 2

        media_repo = MediaFileRepository(db_manager)
        job_repo = JobRepository(db_manager)
        broker = LibraryEventBroker(coalesce_sec=0.01)
        _seed_media_row(media_repo, storage, rel_filepath="Sample.mkv", raw_probe=probe_raw)

        # Verify Guardrail #1: 2 tracks extracted in ONE single FFmpeg subprocess call!
        real_exec = asyncio.create_subprocess_exec
        spawn_count = 0

        async def _counting_exec(*args, **kwargs):
            nonlocal spawn_count
            spawn_count += 1
            return await real_exec(*args, **kwargs)

        with patch("asyncio.create_subprocess_exec", side_effect=_counting_exec):
            export_res = await execute_subtitle_export(
                mkv_path,
                rel_filepath="Sample.mkv",
                track_ids=[sub_tracks[0].id, sub_tracks[1].id],
                storage_root=storage,
                media_repo=media_repo,
                job_repo=job_repo,
                job_id="export-job-1",
                library_broker=broker,
                duration_us=2_000_000,
            )

        assert spawn_count == 1  # Single-pass multi-output FFmpeg!
        assert len(export_res.exported_rel_filepaths) == 2
        en_sidecar = storage / "Sample.en.srt"
        hi_sidecar = storage / "Sample.hi.forced.srt"
        assert en_sidecar.exists() and hi_sidecar.exists()
        assert "{\\an8" not in en_sidecar.read_text(encoding="utf-8")
        assert "Namaste forced" in hi_sidecar.read_text(encoding="utf-8")
        # No leftover .mkvforge.* temp files
        assert not list(storage.glob("*.mkvforge.*"))
        # Library broker recorded DB-safe metadata event for the exported .srt (NEVER Sample.mkv!)
        event = broker.flush_now()
        assert event is not None and event.action == AppConstants.LIBRARY_EVENT_ACTION_METADATA
        assert "Sample.mkv" not in event.filepaths
        assert event.file_ids == []

        # Build synthetic MP4 with mov_text subtitle and verify sidecar export works too!
        mp4_path = storage / "Apple.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=black:s=160x90:d=2",
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo:d=2",
                "-i", str(srt2),
                "-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0",
                "-c:v", "libx264", "-t", "2", "-c:a", "aac",
                "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
                str(mp4_path),
            ],
            check=True,
        )
        mp4_probe = {
            "container": {"type": "QuickTime/MP4", "properties": {"duration": 2_000_000_000}},
            "tracks": [
                {"id": 0, "type": "video", "codec": "AVC", "properties": {"codec_id": "V_MPEG4/ISO/AVC", "language": "und", "default_track": True}},
                {"id": 1, "type": "audio", "codec": "AAC", "properties": {"codec_id": "A_AAC", "audio_channels": 2, "language": "eng", "default_track": True}},
                {"id": 2, "type": "subtitles", "codec": "Timed Text", "properties": {"codec_id": "tx3g", "language": "eng", "text_subtitles": True}},
            ],
            "global_tags": [], "track_tags": [], "attachments": [], "chapters": [],
        }
        mp4_parsed = parse_mkvmerge_json(mp4_probe)
        mp4_sub = next(t for t in mp4_parsed.tracks if t.type == "subtitles")
        assert mp4_sub.subtitle_format_kind == "styled_text"
        _seed_media_row(media_repo, storage, rel_filepath="Apple.mp4", raw_probe=mp4_probe)

        mp4_res = await execute_subtitle_export(
            mp4_path,
            rel_filepath="Apple.mp4",
            track_ids=[mp4_sub.id],
            storage_root=storage,
            media_repo=media_repo,
            job_repo=job_repo,
            job_id="export-mp4-1",
            duration_us=2_000_000,
        )
        assert mp4_res.exported_rel_filepaths == ["Apple.en.srt"]
        assert "Namaste forced" in (storage / "Apple.en.srt").read_text(encoding="utf-8")

        # Full pipeline Stage 1 conversion of embedded ASS + external UTF-16 ASS -> clean SRT
        # (verified cleanly with real FFmpeg + mocked mkvmerge handoff when mkvmerge isn't installed)
        ext_ass = storage / "extra_utf16.ass"
        ext_ass.write_bytes(_sample_ass_content(text_line=r"{\pos(10,10)}External clean").encode("utf-16"))
        upload_svc = UploadService(test_settings)
        remux_cfg = JobConfig(
            tracks=[
                TrackEditConfig(
                    id=t.id,
                    type=t.type,  # type: ignore[arg-type]
                    enabled=True,
                    language=t.language,
                    default_track=t.default_track,
                    forced_track=t.forced_track,
                    convert_to_srt=(t.id == sub_tracks[0].id),
                )
                for t in parsed.tracks
                if t.type in ("video", "audio", "subtitles")
            ],
            external_tracks=[
                ExternalTrackConfig(
                    id="ext-1",
                    kind="subtitles",
                    source="storage",
                    path="extra_utf16.ass",
                    original_filename="extra_utf16.ass",
                    language="fra",
                    convert_to_srt=True,
                )
            ],
            output_mode="keep_both",
        )

        captured_converted_texts: list[str] = []

        async def _fake_remux(
            source_path,
            output_tmp_path,
            config,
            *,
            converted_subtitle_tracks=None,
            resolved_external_tracks=None,
            **kwargs,
        ):
            assert converted_subtitle_tracks and len(converted_subtitle_tracks) == 1
            assert resolved_external_tracks and len(resolved_external_tracks) == 1
            captured_converted_texts.append(
                converted_subtitle_tracks[0][1].read_text(encoding="utf-8")
            )
            captured_converted_texts.append(
                resolved_external_tracks[0][1].read_text(encoding="utf-8")
            )
            output_tmp_path.write_bytes(b"remuxed-mkv")
            return type("Res", (), {"exit_code": 0, "warnings": []})()

        with patch("app.services.mkv_runner.run_mkvmerge_remux", side_effect=_fake_remux):
            await execute_two_stage_pipeline(
                mkv_path,
                remux_cfg,
                storage_root=storage,
                duration_us=2_000_000,
                upload_service=upload_svc,
                source_tracks=parsed.tracks,
            )

        assert len(captured_converted_texts) == 2
        assert "Hello" in captured_converted_texts[0] and "{\\an8" not in captured_converted_texts[0]
        assert "External clean" in captured_converted_texts[1] and "{\\pos" not in captured_converted_texts[1]
        # Every temporary .mkvforge.* subtitle artifact was cleaned up in finally!
        assert not list(storage.glob("*.mkvforge.*"))


class TestSubtitleApiAndCrossLaneGuard:
    """API tests for sidecar export, Guardrail #2 (409 conflict), and remux validation."""

    async def test_export_subtitles_api_validation_and_cross_lane_replace_conflict(
        self,
        api_app,
        api_client: httpx.AsyncClient,
        test_settings: Settings,
    ) -> None:
        media_repo: MediaFileRepository = api_app.state.media_repo
        job_repo: JobRepository = api_app.state.job_repo

        file_id = _seed_media_row(media_repo, test_settings.storage_dir, rel_filepath="Movie.mkv")
        scan_id, _ = media_repo.upsert_scanning_placeholder(
            filepath="Scanning.mkv",
            folder="/",
            filename="Scanning.mkv",
            size_bytes=10,
            mtime=1.0,
        )

        # 404 on unknown file
        assert (
            await api_client.post("/api/files/99999/subtitles/export", json={"track_ids": [2]})
        ).status_code == 404

        # 409 on scanning file
        assert (
            await api_client.post(f"/api/files/{scan_id}/subtitles/export", json={"track_ids": [2]})
        ).status_code == 409

        # 400 on bitmap PGS track (#4) and non-subtitle audio track (#1)
        r_pgs = await api_client.post(
            f"/api/files/{file_id}/subtitles/export", json={"track_ids": [4]}
        )
        assert r_pgs.status_code == 400
        assert "ocr" in r_pgs.json()["detail"].lower()

        r_audio = await api_client.post(
            f"/api/files/{file_id}/subtitles/export", json={"track_ids": [1]}
        )
        assert r_audio.status_code == 400

        # Guardrail #2: 409 Conflict when a media-lane replace job is active on Movie.mkv
        job_repo.create_job(
            job_id="active-replace-1",
            filepath="Movie.mkv",
            config_json=JobConfig(output_mode="replace").model_dump_json(),
            lane=AppConstants.JOB_LANE_MEDIA,
        )
        job_repo.claim_next_queued_job(lane=AppConstants.JOB_LANE_MEDIA)
        assert find_conflicting_media_replace_job(job_repo, "Movie.mkv") is not None

        r_conflict = await api_client.post(
            f"/api/files/{file_id}/subtitles/export", json={"track_ids": [2]}
        )
        assert r_conflict.status_code == 409
        assert "replace" in r_conflict.json()["detail"].lower()

        # Defense-in-depth TOCTOU check in execute_subtitle_export also raises SubtitleConflictError
        with pytest.raises(SubtitleConflictError):
            await execute_subtitle_export(
                test_settings.storage_dir / "Movie.mkv",
                rel_filepath="Movie.mkv",
                track_ids=[2],
                storage_root=test_settings.storage_dir,
                media_repo=media_repo,
                job_repo=job_repo,
                job_id="export-toctou-1",
            )

        # Complete the replace job -> export now succeeds with 202 on the io lane
        job_repo.mark_completed("active-replace-1", output_filepath="Movie.mkv")

        # Seed existing Movie.en.srt so planned_filenames proves safe auto-increment!
        (test_settings.storage_dir / "Movie.en.srt").write_text("existing", encoding="utf-8")

        r_ok = await api_client.post(
            f"/api/files/{file_id}/subtitles/export", json={"track_ids": [2, 3, 5]}
        )
        assert r_ok.status_code == 202
        body = r_ok.json()
        assert body["job"]["lane"] == AppConstants.JOB_LANE_IO
        assert body["track_ids"] == [2, 3, 5]
        assert body["planned_filenames"] == [
            "Movie.en.2.srt",
            "Movie.hi.forced.srt",
            "Movie.en.sdh.srt",
        ]

    async def test_jobs_api_rejects_convert_to_srt_on_bitmap_or_non_convertible_external(
        self,
        api_app,
        api_client: httpx.AsyncClient,
        test_settings: Settings,
    ) -> None:
        media_repo: MediaFileRepository = api_app.state.media_repo
        file_id = _seed_media_row(media_repo, test_settings.storage_dir, rel_filepath="Movie.mkv")
        (test_settings.storage_dir / "already.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nhi\n")

        # Bitmap PGS track #4 cannot use convert_to_srt=True
        r_pgs = await api_client.post(
            "/api/jobs",
            json={
                "file_id": file_id,
                "config": {
                    "tracks": [
                        {"id": 0, "type": "video", "enabled": True},
                        {"id": 4, "type": "subtitles", "enabled": True, "convert_to_srt": True},
                    ]
                },
            },
        )
        assert r_pgs.status_code == 400
        assert "bitmap" in r_pgs.json()["detail"].lower()

        # External .srt cannot use convert_to_srt=True
        r_ext = await api_client.post(
            "/api/jobs",
            json={
                "file_id": file_id,
                "config": {
                    "tracks": [{"id": 0, "type": "video", "enabled": True}],
                    "external_tracks": [
                        {
                            "id": "ext-1",
                            "kind": "subtitles",
                            "source": "storage",
                            "path": "already.srt",
                            "original_filename": "already.srt",
                            "convert_to_srt": True,
                        }
                    ],
                },
            },
        )
        assert r_ext.status_code == 400
        assert ".ass" in r_ext.json()["detail"].lower()


class TestSubtitleFrontendJsAndHtml:
    """Node VM tests for editor.js, batch.js, app.js, and index.html landmarks."""

    def test_frontend_js_subtitle_conversion_and_export_lifecycle(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        const apiCalls = [];
        const toasts = [];
        let loadEditorCalls = 0;

        const ctx = {{
          console, setTimeout, clearTimeout,
          setInterval: () => 1, clearInterval: () => {{}},
          URL, URLSearchParams, AbortController,
          EventSource: function() {{ this.addEventListener = () => {{}}; this.close = () => {{}}; }},
          localStorage: {{ getItem: () => null, setItem: () => {{}} }},
          location: {{ hash: "#/files/1", origin: "http://localhost" }},
          history: {{ replaceState: () => {{}} }},
          document: {{ visibilityState: "visible", readyState: "loading", addEventListener: () => {{}} }},
          addEventListener: () => {{}},
          innerWidth: 1440, innerHeight: 900,
          fetch: async (url, opts = {{}}) => {{
            const method = (opts.method || "GET").toUpperCase();
            const body = opts.body ? JSON.parse(opts.body) : null;
            apiCalls.push({{ method, url, body }});
            if (url === "/api/files/1/subtitles/export" && method === "POST") {{
              return {{
                ok: true, status: 202,
                json: async () => ({{
                  job: {{ id: "exp-1", filepath: "Movie.mkv", lane: "io", status: "queued" }},
                  track_ids: body.track_ids,
                  planned_filenames: ["Movie.en.srt"],
                }}),
              }};
            }}
            return {{ ok: true, status: 200, json: async () => ({{ jobs: [], active_jobs: [], items: [] }}) }};
          }},
        }};
        ctx.window = ctx;
        vm.createContext(ctx);
        for (const f of ["constants.js", "formatters.js", "api.js", "folder_tree.js", "chapters.js", "editor.js", "toast_stack.js", "batch.js", "job_lanes.js", "app.js"]) {{
          vm.runInContext(fs.readFileSync({json.dumps(str(JS_DIR))} + "/" + f, "utf8"), ctx, {{ filename: f }});
        }}
        const Ed = ctx.MKVForgeEditor;
        const Batch = ctx.MKVForgeBatch;

        const fileDetail = {{
          id: 1, filepath: "Movie.mkv", folder: "/", filename: "Movie.mkv", container_title: "",
          tracks: [
            {{ id: 0, type: "video", codec: "HEVC", language: "und", default_track: true }},
            {{ id: 2, type: "subtitles", codec: "SubStationAlpha", codec_id: "S_TEXT/ASS", subtitle_index: 0, subtitle_format_kind: "styled_text", language: "eng", default_track: true }},
            {{ id: 3, type: "subtitles", codec: "SubRip/SRT", codec_id: "S_TEXT/UTF8", subtitle_index: 1, subtitle_format_kind: "srt", language: "hin" }},
            {{ id: 4, type: "subtitles", codec: "HDMV PGS", codec_id: "S_HDMV/PGS", subtitle_index: 2, subtitle_format_kind: "bitmap", language: "eng" }},
          ],
        }};

        const edState = Ed.createEditorState(fileDetail, {{ default_remove_all_metadata: false, default_output_mode: "replace" }});
        const assTrack = edState.tracks.find((t) => t.id === 2);
        const srtTrack = edState.tracks.find((t) => t.id === 3);
        const pgsTrack = edState.tracks.find((t) => t.id === 4);

        const initialPending = Ed.hasPendingChanges(edState, fileDetail);
        assTrack.convert_to_srt = true;
        const afterTogglePending = Ed.hasPendingChanges(edState, fileDetail);
        const propeditEligible = Ed.isInstantHeaderEditEligible(edState, fileDetail);
        const summary = Ed.buildPendingSummary(edState, fileDetail);

        // External .ass default opt-in is false; explicitly enabling passes convert_to_srt: true
        Ed.upsertExternalTrack(edState, {{
          kind: "subtitles", source: "storage", path: "sub.ass", originalFilename: "sub.ass",
          language: "eng", convertToSrt: true,
        }});
        // External .srt clamps convertToSrt to false even if requested
        Ed.upsertExternalTrack(edState, {{
          kind: "subtitles", source: "storage", path: "plain.srt", originalFilename: "plain.srt",
          language: "eng", convertToSrt: true,
        }});
        const payload = Ed.buildJobRequestPayload(edState, fileDetail);

        // Batch rule default & summary
        const defRule = Batch.createDefaultBatchRule();
        const defConvertSubs = defRule.track_filter.convert_styled_subs_to_srt;
        const metaBefore = Batch.formatMetadataTabSummary(defRule);
        defRule.track_filter.convert_styled_subs_to_srt = true;
        const metaAfter = Batch.formatMetadataTabSummary(defRule);

        // App export action + completion skips loadEditor()
        const app = ctx.mkvForgeApp();
        app.route = ctx.MKVForgeConstants.ROUTES.EDITOR;
        app.editorFile = fileDetail;
        app.editor = edState;
        app.showToast = (msg, kind) => toasts.push({{ msg, kind }});
        app.loadEditor = () => {{ loadEditorCalls += 1; }};
        app.loadJobs = () => {{}};

        (async () => {{
          await app.openImportTrackModal("subtitles");
          const importModalDefaultConvert = app.importTrackModal.convertToSrt;
          app.selectImportStorageFile({{ name: "anime.ass", path: "anime.ass", size_bytes: 100 }});
          const canConvertAss = app.canConvertImportedSubtitle;
          app.selectImportStorageFile({{ name: "plain.srt", path: "plain.srt", size_bytes: 100 }});
          const canConvertSrt = app.canConvertImportedSubtitle;

          // Info modal becomes read-only immediately when tapping Export .srt
          app.infoModal = {{ fileId: 1, filename: "Movie.mkv", loading: false, error: null, data: fileDetail }};
          const infoReadonlyBefore = app.isInfoModalReadonly;
          await app.exportSubtitleTrack(1, 2);
          const infoReadonlyAfterExport = app.isInfoModalReadonly;

          // Neither watcher's .srt updated event nor metadata event triggers editorExternalChange for Movie.mkv
          app._handleLibraryChangedEvent({{ action: "updated", filepaths: ["Movie.en.srt"], file_ids: [] }});
          app._handleLibraryChangedEvent({{ action: "metadata", filepaths: ["Movie.mkv"], file_ids: [1] }});
          const externalChangeAfterExport = app.editorExternalChange;

          app.liveJobsById = {{ "exp-1": {{ job_id: "exp-1", filepath: "Movie.mkv", status: "running", lane: "io" }} }};
          app._handleJobEvent({{
            job_id: "exp-1", filepath: "Movie.mkv", status: "completed",
            stage: "exporting_subtitles", lane: "io",
          }});
          const infoReadonlyAfterComplete = app.isInfoModalReadonly;

          console.log(JSON.stringify({{
            isStyledAss: Ed.isStyledTextSubtitleTrack(assTrack),
            isStyledSrt: Ed.isStyledTextSubtitleTrack(srtTrack),
            isStyledPgs: Ed.isStyledTextSubtitleTrack(pgsTrack),
            isExportableAss: Ed.isExportableTextSubtitleTrack(assTrack),
            isExportableSrt: Ed.isExportableTextSubtitleTrack(srtTrack),
            isExportablePgs: Ed.isExportableTextSubtitleTrack(pgsTrack),
            initialPending,
            afterTogglePending,
            propeditEligible,
            summary,
            payloadAssConvert: payload.config.tracks.find((t) => t.id === 2).convert_to_srt,
            payloadExtAssConvert: payload.config.external_tracks[0].convert_to_srt,
            payloadExtSrtConvert: payload.config.external_tracks[1].convert_to_srt,
            defConvertSubs,
            metaBefore,
            metaAfter,
            importModalDefaultConvert,
            canConvertAss,
            canConvertSrt,
            exportApiCalled: apiCalls.some((c) => c.url === "/api/files/1/subtitles/export" && c.body.track_ids[0] === 2),
            exportToast: toasts.some((t) => t.msg.includes("Movie.en.srt")),
            infoReadonlyBefore,
            infoReadonlyAfterExport,
            infoReadonlyAfterComplete,
            externalChangeAfterExport,
            loadEditorCalls,
          }}));
        }})().catch((e) => {{ console.error(e); process.exit(1); }});
        """
        proc = subprocess.run(
            ["node", "-e", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        assert proc.returncode == 0, f"Node test failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        out = json.loads(proc.stdout)
        assert out["isStyledAss"] is True
        assert out["isStyledSrt"] is False
        assert out["isStyledPgs"] is False
        assert out["isExportableAss"] is True
        assert out["isExportableSrt"] is True
        assert out["isExportablePgs"] is False
        assert out["initialPending"] is False
        assert out["afterTogglePending"] is True
        assert out["propeditEligible"] is False
        assert "Convert 1 Sub → SRT" in out["summary"]
        assert out["payloadAssConvert"] is True
        assert out["payloadExtAssConvert"] is True
        assert out["payloadExtSrtConvert"] is False
        assert out["defConvertSubs"] is False
        assert out["metaBefore"] == "4 active"
        assert out["metaAfter"] == "5 active"
        assert out["importModalDefaultConvert"] is False  # Opt-in unchecked default!
        assert out["canConvertAss"] is True
        assert out["canConvertSrt"] is False
        assert out["exportApiCalled"] is True
        assert out["exportToast"] is True
        assert out["infoReadonlyBefore"] is False
        assert out["infoReadonlyAfterExport"] is True
        assert out["infoReadonlyAfterComplete"] is False
        assert out["externalChangeAfterExport"] is None
        assert out["loadEditorCalls"] == 0

        # HTML landmarks check
        html = INDEX_HTML_PATH.read_text(encoding="utf-8")
        assert "Ed.isStyledTextSubtitleTrack(row.track)" in html
        assert "Ed.isExportableTextSubtitleTrack(row.track)" in html
        assert "Ed.isExportableTextSubtitleTrack(tr)" in html
        assert ':disabled="isInfoModalReadonly"' in html
        assert "Info view is read-only while this job is active." in html
        assert "canConvertImportedSubtitle" in html
        assert "batchModal.rule.track_filter.convert_styled_subs_to_srt" in html


class _FakeStreamReader:
    """Minimal async line reader for mocking subprocess stdout/stderr."""

    def __init__(self, lines: list[bytes]) -> None:
        self._lines = list(lines)

    async def readline(self) -> bytes:
        if not self._lines:
            return b""
        return self._lines.pop(0)


class _FakeProcess:
    """Minimal async subprocess stub for testing mkvextract fast-path and edge cases."""

    def __init__(
        self,
        *,
        stdout_lines: list[bytes] | None = None,
        stderr_lines: list[bytes] | None = None,
        returncode: int = 0,
        on_wait: object | None = None,
    ) -> None:
        self.stdout = _FakeStreamReader(stdout_lines or [])
        self.stderr = _FakeStreamReader(stderr_lines or [])
        self._target_rc = returncode
        self.returncode: int | None = None
        self.terminated = False
        self.killed = False
        self._on_wait = on_wait

    async def wait(self) -> int:
        if callable(self._on_wait):
            self._on_wait()
        self.returncode = self._target_rc
        return self._target_rc

    def terminate(self) -> None:
        self.terminated = True

    def kill(self) -> None:
        self.killed = True


class TestSubtitleMkvExtractFastPathAndFallback:
    """Exhaustive tests for mkvextract single-pass fast-path, FFmpeg fallback, and guardrails."""

    def test_progress_parser_eligibility_argv_and_4k_timeout(self, tmp_path: Path) -> None:
        assert AppConstants.SUBTITLE_EXPORT_TIMEOUT_SEC >= 1800.0

        # Progress parser
        assert parse_mkvextract_progress_line("#GUI#progress 0%") == 0
        assert parse_mkvextract_progress_line("#GUI#progress 42%") == 42
        assert parse_mkvextract_progress_line("#GUI#progress 100%") == 100
        assert parse_mkvextract_progress_line("Progress: 75%") == 75
        assert parse_mkvextract_progress_line("#GUI#progress 145%") == 100
        assert parse_mkvextract_progress_line("Extracting track 2") is None

        mkv = tmp_path / "UHD.mkv"
        mp4 = tmp_path / "Apple.mp4"
        s_srt = SubtitleExtractSpec(2, 0, tmp_path / "t2.srt", codec_id="S_TEXT/UTF8")
        s_ass = SubtitleExtractSpec(3, 1, tmp_path / "t3.srt", codec_id="S_TEXT/ASS")
        s_vtt = SubtitleExtractSpec(4, 2, tmp_path / "t4.srt", codec_id="S_TEXT/WEBVTT")
        s_usf = SubtitleExtractSpec(5, 3, tmp_path / "t5.srt", codec_id="S_TEXT/USF")
        s_none = SubtitleExtractSpec(6, 4, tmp_path / "t6.srt", codec_id=None)

        # Positive eligibility
        assert can_use_mkvextract_for_subtitles(mkv, [s_srt, s_ass, s_vtt], binary_available=True) is True
        # Negative eligibility cases
        assert can_use_mkvextract_for_subtitles(mkv, [], binary_available=True) is False
        assert can_use_mkvextract_for_subtitles(mkv, [s_srt], binary_available=False) is False
        assert can_use_mkvextract_for_subtitles(mp4, [s_srt], binary_available=True) is False
        assert can_use_mkvextract_for_subtitles(mkv, [s_srt, s_usf], binary_available=True) is False
        assert can_use_mkvextract_for_subtitles(mkv, [s_none], binary_available=True) is False

        # Canonical MKVToolNix v17+ single-pass argv
        argv = build_mkvextract_tracks_command(mkv, [(2, tmp_path / "r2.srt"), (3, tmp_path / "r3.ass")])
        assert argv == [
            AppConstants.TOOL_MKVEXTRACT,
            "--gui-mode",
            str(mkv),
            "tracks",
            f"2:{tmp_path / 'r2.srt'}",
            f"3:{tmp_path / 'r3.ass'}",
        ]
        with pytest.raises(ValueError):
            build_mkvextract_tracks_command(mkv, [])

    @pytest.mark.skipif(not HAS_FFMPEG, reason="Requires ffmpeg for tiny ASS->SRT conversion")
    async def test_mkvextract_fast_path_multi_track_srt_and_ass_and_cleanup(
        self, tmp_path: Path
    ) -> None:
        mkv = tmp_path / "Movie.mkv"
        mkv.write_bytes(b"fake-mkv")
        out_srt = tmp_path / "Movie.en.2.mkvforge.sub.srt"
        out_ass = tmp_path / "Movie.ja.3.mkvforge.sub.srt"
        specs = [
            SubtitleExtractSpec(2, 0, out_srt, label="Track #2", codec_id="S_TEXT/UTF8"),
            SubtitleExtractSpec(3, 1, out_ass, label="Track #3", codec_id="S_TEXT/ASS"),
        ]

        real_exec = asyncio.create_subprocess_exec
        spawned_tools: list[str] = []
        progress_events: list[int] = []

        async def _dispatch_exec(*argv, **kwargs):
            spawned_tools.append(str(argv[0]))
            if str(argv[0]) == AppConstants.TOOL_MKVEXTRACT:
                # Parse <tid>:<raw_path> arguments and write synthetic raw extracts
                for token in argv[4:]:
                    tid_str, raw_path_str = str(token).split(":", 1)
                    raw_p = Path(raw_path_str)
                    if tid_str == "2":
                        raw_p.write_bytes(
                            "\ufeff1\r\n00:00:00,100 --> 00:00:01,000\r\nPlain SRT\r\n".encode("utf-8")
                        )
                    elif tid_str == "3":
                        raw_p.write_text(
                            _sample_ass_content(include_drawing_only_cue=True),
                            encoding="utf-8",
                        )
                return _FakeProcess(
                    stdout_lines=[b"#GUI#progress 45%\n", b"#GUI#progress 100%\n"],
                    returncode=0,
                )
            return await real_exec(*argv, **kwargs)

        with (
            patch("shutil.which", return_value="/usr/bin/mkvextract"),
            patch("asyncio.create_subprocess_exec", side_effect=_dispatch_exec),
        ):
            cues = await extract_embedded_subtitles_to_srt(
                mkv,
                specs,
                on_progress=lambda pct, _spd: progress_events.append(pct),
            )

        # Single mkvextract pass + ONE tiny FFmpeg call only for the ASS track (none for plain SRT!)
        assert spawned_tools.count(AppConstants.TOOL_MKVEXTRACT) == 1
        assert spawned_tools.count(AppConstants.TOOL_FFMPEG) == 1
        assert cues == {2: 1, 3: 1}
        assert "Plain SRT" in out_srt.read_text(encoding="utf-8")
        ass_text = out_ass.read_text(encoding="utf-8")
        assert "Hello" in ass_text and "café line" in ass_text
        assert "{\\an8" not in ass_text and "m 0 0 l 100" not in ass_text
        assert progress_events == [45, 99, 100]
        # Zero leaked rawsub temp files
        assert not list(tmp_path.glob("*mkvforge.rawsub*"))

    @pytest.mark.skipif(not HAS_FFMPEG, reason="Requires ffmpeg for fallback verification")
    async def test_mkvextract_failure_falls_back_cleanly_to_ffmpeg(self, tmp_path: Path) -> None:
        # Build a real synthetic MKV so the FFmpeg fallback genuinely runs end-to-end
        srt_in = tmp_path / "in.srt"
        srt_in.write_text("1\n00:00:00,200 --> 00:00:01,200\nFallback works\n", encoding="utf-8")
        mkv = tmp_path / "CorruptHeader.mkv"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=black:s=160x90:d=2",
                "-i", str(srt_in),
                "-map", "0:v:0", "-map", "1:s:0",
                "-c:v", "libx264", "-t", "2", "-c:s", "srt",
                str(mkv),
            ],
            check=True,
        )
        out_srt = tmp_path / "out.mkvforge.sub.srt"
        spec = SubtitleExtractSpec(1, 0, out_srt, label="Track #1", codec_id="S_TEXT/UTF8")

        real_exec = asyncio.create_subprocess_exec
        logs: list[str] = []
        progress_seen: list[int] = []

        async def _fail_mkvextract_then_real_ffmpeg(*argv, **kwargs):
            if str(argv[0]) == AppConstants.TOOL_MKVEXTRACT:
                return _FakeProcess(
                    stdout_lines=[b"#GUI#progress 30%\n", b"#GUI#error Damaged cluster\n"],
                    returncode=2,
                )
            return await real_exec(*argv, **kwargs)

        with (
            patch("shutil.which", return_value="/usr/bin/mkvextract"),
            patch("asyncio.create_subprocess_exec", side_effect=_fail_mkvextract_then_real_ffmpeg),
        ):
            cues = await extract_embedded_subtitles_to_srt(
                mkv,
                [spec],
                duration_us=2_000_000,
                on_log=logs.append,
                on_progress=lambda pct, _spd: progress_seen.append(pct),
            )

        assert cues == {1: 1}
        assert "Fallback works" in out_srt.read_text(encoding="utf-8")
        assert any("falling back to single-pass FFmpeg" in line for line in logs)
        assert 0 in progress_seen  # Progress reset cleanly before FFmpeg fallback
        assert not list(tmp_path.glob("*mkvforge.rawsub*"))

    async def test_mkvextract_guardrails_no_fallback_on_cancel_or_zero_cue_drawing_track(
        self, tmp_path: Path
    ) -> None:
        from app.services.mkv_runner import JobCancelledError

        mkv = tmp_path / "DrawingOnly.mkv"
        mkv.write_bytes(b"fake")
        out_srt = tmp_path / "out.mkvforge.sub.srt"
        spec = SubtitleExtractSpec(2, 0, out_srt, label="Track #2", codec_id="S_TEXT/UTF8")

        # 1. Zero-cue drawing-only SRT extracted by mkvextract MUST fail directly without FFmpeg fallback
        ffmpeg_calls = 0

        async def _drawing_only_exec(*argv, **kwargs):
            nonlocal ffmpeg_calls
            if str(argv[0]) == AppConstants.TOOL_FFMPEG:
                ffmpeg_calls += 1
            for token in argv[4:]:
                _, raw_path_str = str(token).split(":", 1)
                Path(raw_path_str).write_text(
                    "1\n00:00:00,100 --> 00:00:01,000\n{\\p1}m 0 0 l 50 50{\\p0}\n",
                    encoding="utf-8",
                )
            return _FakeProcess(stdout_lines=[b"#GUI#progress 100%\n"], returncode=0)

        with (
            patch("shutil.which", return_value="/usr/bin/mkvextract"),
            patch("asyncio.create_subprocess_exec", side_effect=_drawing_only_exec),
        ):
            with pytest.raises(SubtitleConversionError, match="0 text cues"):
                await extract_embedded_subtitles_to_srt(mkv, [spec])

        assert ffmpeg_calls == 0
        assert not out_srt.exists()
        assert not list(tmp_path.glob("*mkvforge.rawsub*"))

        # 2. User cancellation during mkvextract MUST terminate immediately without FFmpeg fallback
        cancel_triggered = False
        fake_proc = _FakeProcess(stdout_lines=[b"#GUI#progress 20%\n", b"#GUI#progress 40%\n"])

        def _check_cancel() -> None:
            if cancel_triggered:
                raise JobCancelledError("Cancelled by user")

        async def _cancel_exec(*argv, **kwargs):
            nonlocal cancel_triggered, ffmpeg_calls
            if str(argv[0]) == AppConstants.TOOL_FFMPEG:
                ffmpeg_calls += 1
            cancel_triggered = True
            return fake_proc

        with (
            patch("shutil.which", return_value="/usr/bin/mkvextract"),
            patch("asyncio.create_subprocess_exec", side_effect=_cancel_exec),
        ):
            with pytest.raises(JobCancelledError):
                await extract_embedded_subtitles_to_srt(
                    mkv, [spec], check_cancelled=_check_cancel
                )

        assert ffmpeg_calls == 0
        assert fake_proc.terminated is True
        assert not out_srt.exists()
        assert not list(tmp_path.glob("*mkvforge.rawsub*"))


class TestOtherFilesVisibilitySearchAndFileInfoSidecars:
    """Exhaustive tests for default .srt visibility, All Files / Search Other Files, and File Info sidecars."""

    def test_default_visible_extensions_includes_srt_and_sidecar_discovery_handles_edge_cases(
        self, tmp_path: Path
    ) -> None:
        assert AppConstants.DEFAULT_VISIBLE_MEDIA_EXTENSIONS == ".mkv, .mp4, .srt"
        constants_js = (JS_DIR / "constants.js").read_text(encoding="utf-8")
        assert 'visible_media_extensions: ".mkv, .mp4, .srt"' in constants_js

        storage = tmp_path / "storage"
        movies = storage / "movies"
        movies.mkdir(parents=True)
        media = movies / "Dune.2021.mkv"
        media.write_bytes(b"video")

        # Matching sidecars (dotted movie name, forced, Hindi vs HI, sdh, bare .srt, .ass)
        (movies / "Dune.2021.srt").write_text("bare", encoding="utf-8")
        (movies / "Dune.2021.en.srt").write_text("english", encoding="utf-8")
        (movies / "Dune.2021.en.hi.srt").write_text("english hi", encoding="utf-8")
        (movies / "Dune.2021.hi.forced.srt").write_text("hindi forced", encoding="utf-8")
        (movies / "Dune.2021.en.sdh.ass").write_text("sdh ass", encoding="utf-8")
        # Non-matching sibling, non-subtitle, hidden, and .mkvforge. temp must ALL be excluded!
        (movies / "Dune.2021 2.en.srt").write_text("other movie", encoding="utf-8")
        (movies / "Dune.2021.nfo").write_text("nfo", encoding="utf-8")
        (movies / ".Dune.2021.en.srt").write_text("hidden", encoding="utf-8")
        (movies / "Dune.2021.en.mkvforge.sub.srt").write_text("temp", encoding="utf-8")

        sidecars = discover_sidecar_subtitles_sync(media, storage)
        by_name = {s["name"]: s for s in sidecars}
        assert "Dune.2021.srt" in by_name
        assert "Dune.2021.en.srt" in by_name
        assert "Dune.2021.en.hi.srt" in by_name
        assert "Dune.2021.hi.forced.srt" in by_name
        assert "Dune.2021.en.sdh.ass" in by_name
        assert "Dune.2021 2.en.srt" not in by_name
        assert "Dune.2021.nfo" not in by_name
        assert ".Dune.2021.en.srt" not in by_name
        assert "Dune.2021.en.mkvforge.sub.srt" not in by_name

        assert by_name["Dune.2021.en.srt"]["language_hint"] == "en"
        assert by_name["Dune.2021.en.hi.srt"]["language_hint"] == "en"
        assert by_name["Dune.2021.en.hi.srt"]["hearing_impaired"] is True
        assert by_name["Dune.2021.hi.forced.srt"]["language_hint"] == "hi"
        assert by_name["Dune.2021.hi.forced.srt"]["forced"] is True
        assert by_name["Dune.2021.hi.forced.srt"]["hearing_impaired"] is False
        assert by_name["Dune.2021.en.sdh.ass"]["hearing_impaired"] is True
        assert by_name["Dune.2021.en.sdh.ass"]["ext"] == ".ass"

    def test_search_storage_other_files_respects_bounds_query_and_symlink_cycles(
        self, tmp_path: Path
    ) -> None:
        storage = tmp_path / "storage"
        sub_a = storage / "movies" / "sci-fi"
        sub_b = storage / "shows"
        sub_a.mkdir(parents=True)
        sub_b.mkdir(parents=True)
        (sub_a / "Dune.en.srt").write_text("1", encoding="utf-8")
        (sub_a / "Dune.nfo").write_text("nfo", encoding="utf-8")
        (sub_b / "Pilot.hi.srt").write_text("2", encoding="utf-8")
        (sub_b / ".hidden.srt").write_text("hide", encoding="utf-8")
        # Symlink loop inside storage MUST NOT hang traversal
        (sub_a / "loop_back").symlink_to(storage)

        # Default visible extensions (.mkv, .mp4, .srt) returns only .srt recursively
        all_srt = search_storage_other_files(
            storage,
            show_media_files_only=True,
            visible_extensions=frozenset({".mkv", ".mp4", ".srt"}),
        )
        assert [f.rel_filepath for f in all_srt] == [
            "movies/sci-fi/Dune.en.srt",
            "shows/Pilot.hi.srt",
        ]

        # Query filters by filename or folder path
        q_matches = search_storage_other_files(
            storage,
            query="dune.en.srt",
            show_media_files_only=True,
            visible_extensions=frozenset({".mkv", ".mp4", ".srt"}),
        )
        assert [f.rel_filepath for f in q_matches] == ["movies/sci-fi/Dune.en.srt"]

        # show_media_files_only=False includes .nfo too, respects max_results cap
        all_other_capped = search_storage_other_files(
            storage,
            show_media_files_only=False,
            visible_extensions=frozenset({".mkv", ".mp4"}),
            max_results=2,
        )
        assert len(all_other_capped) == 2

    async def test_api_all_files_search_other_files_and_file_info_sidecar_subtitles(
        self,
        api_app,
        api_client: httpx.AsyncClient,
        test_settings: Settings,
    ) -> None:
        media_repo: MediaFileRepository = api_app.state.media_repo
        storage = test_settings.storage_dir
        movies = storage / "movies"
        movies.mkdir(parents=True, exist_ok=True)
        file_id = _seed_media_row(media_repo, storage, rel_filepath="movies/Inception.mkv")
        (movies / "Inception.en.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nHi\n", encoding="utf-8")
        (movies / "Inception.hi.forced.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nNamaste\n", encoding="utf-8")
        (movies / "notes.nfo").write_text("meta", encoding="utf-8")

        # 1. All Files (no folder param) includes .srt by default!
        r_all = await api_client.get("/api/files")
        assert r_all.status_code == 200
        all_other_names = [f["name"] for f in r_all.json()["other_files"]]
        assert all_other_names == ["Inception.en.srt", "Inception.hi.forced.srt"]

        # 2. Global Search (`q=en.srt`) returns matching .srt even when 0 MKVs match!
        r_search = await api_client.get("/api/files", params={"q": "en.srt"})
        assert r_search.status_code == 200
        assert r_search.json()["items"] == []
        assert [f["filepath"] for f in r_search.json()["other_files"]] == [
            "movies/Inception.en.srt"
        ]

        # 3. Media-only codec/resolution filter does NOT return non-media other_files
        r_res = await api_client.get("/api/files", params={"resolution": "1080p"})
        assert r_res.status_code == 200
        assert r_res.json()["other_files"] == []

        # 4. Turning OFF show_media_files_only makes `notes.nfo` searchable too!
        assert (
            await api_client.patch("/api/settings", json={"show_media_files_only": False})
        ).status_code == 200
        r_nfo = await api_client.get("/api/files", params={"q": "notes.nfo"})
        assert [f["name"] for f in r_nfo.json()["other_files"]] == ["notes.nfo"]

        # 5. GET /api/files/{id}/info returns discovered sidecar_subtitles on disk!
        r_info = await api_client.get(f"/api/files/{file_id}/info")
        assert r_info.status_code == 200
        sidecars = r_info.json()["sidecar_subtitles"]
        assert [s["name"] for s in sidecars] == [
            "Inception.en.srt",
            "Inception.hi.forced.srt",
        ]
        assert sidecars[1]["forced"] is True
        assert sidecars[1]["language_hint"] == "hi"

    def test_frontend_other_files_in_all_files_search_and_info_sidecar_refresh(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        let infoFetchCount = 0;

        const ctx = {{
          console, setTimeout, clearTimeout,
          setInterval: () => 1, clearInterval: () => {{}},
          URL, URLSearchParams, AbortController,
          EventSource: function() {{ this.addEventListener = () => {{}}; this.close = () => {{}}; }},
          localStorage: {{ getItem: () => null, setItem: () => {{}} }},
          location: {{ hash: "#/library", origin: "http://localhost" }},
          history: {{ replaceState: () => {{}} }},
          document: {{ visibilityState: "visible", readyState: "loading", addEventListener: () => {{}} }},
          addEventListener: () => {{}},
          innerWidth: 1440, innerHeight: 900,
          fetch: async (url) => {{
            if (url.startsWith("/api/files/1/info")) {{
              infoFetchCount += 1;
              return {{
                ok: true, status: 200,
                json: async () => ({{
                  id: 1, filepath: "movies/Movie.mkv", filename: "Movie.mkv",
                  sidecar_subtitles: [{{ name: "Movie.en.srt", filepath: "movies/Movie.en.srt", ext: ".srt", size_bytes: 42 }}],
                }}),
              }};
            }}
            if (url.startsWith("/api/files")) {{
              return {{
                ok: true, status: 200,
                json: async () => ({{
                  items: [], total: 0, total_pages: 0, folders: [], subfolders: [],
                  other_files: [{{ name: "Movie.en.srt", filepath: "movies/Movie.en.srt", folder: "/movies", ext: ".srt", size_bytes: 42 }}],
                }}),
              }};
            }}
            return {{ ok: true, status: 200, json: async () => ({{ jobs: [], active_jobs: [], items: [] }}) }};
          }},
        }};
        ctx.window = ctx;
        vm.createContext(ctx);
        for (const f of ["constants.js", "formatters.js", "api.js", "folder_tree.js", "chapters.js", "editor.js", "toast_stack.js", "batch.js", "job_lanes.js", "app.js"]) {{
          vm.runInContext(fs.readFileSync({json.dumps(str(JS_DIR))} + "/" + f, "utf8"), ctx, {{ filename: f }});
        }}

        const app = ctx.mkvForgeApp();
        app.showToast = () => {{}};
        app.loadJobs = () => {{}};

        (async () => {{
          // Search in All Files mode retains otherFiles!
          app.libraryView = ctx.MKVForgeConstants.LIBRARY_VIEWS.LIST;
          app.searchQuery = "en.srt";
          await app.loadLibrary();
          const otherCountDuringSearch = app.otherFiles.length;

          // Completing exporting_subtitles refreshes open infoModal.data.sidecar_subtitles
          app.infoModal = {{
            fileId: 1, filename: "Movie.mkv", loading: false, error: null,
            data: {{ id: 1, filepath: "movies/Movie.mkv", filename: "Movie.mkv", sidecar_subtitles: [] }},
          }};
          app.liveJobsById = {{ "exp-1": {{ job_id: "exp-1", filepath: "movies/Movie.mkv", status: "running", lane: "io" }} }};
          app._handleJobEvent({{
            job_id: "exp-1", filepath: "movies/Movie.mkv", status: "completed",
            stage: "exporting_subtitles", lane: "io",
          }});
          await new Promise((r) => setTimeout(r, 25));

          console.log(JSON.stringify({{
            otherCountDuringSearch,
            infoFetchCount,
            sidecarNames: (app.infoModal.data.sidecar_subtitles || []).map((s) => s.name),
          }}));
        }})().catch((e) => {{ console.error(e); process.exit(1); }});
        """
        proc = subprocess.run(
            ["node", "-e", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        assert proc.returncode == 0, f"Node test failed:\n{proc.stderr}"
        out = json.loads(proc.stdout)
        assert out["otherCountDuringSearch"] == 1
        assert out["infoFetchCount"] == 1
        assert out["sidecarNames"] == ["Movie.en.srt"]

        html = INDEX_HTML_PATH.read_text(encoding="utf-8")
        assert 'x-show="otherFiles.length > 0"' in html
        assert "Sidecar Subtitles on Disk" in html
        assert "infoModal.data.sidecar_subtitles" in html

    async def test_cancelled_error_cleans_up_temp_subtitles_and_symlinked_storage_root_resolves(
        self, tmp_path: Path, db_manager: DatabaseManager, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        real_storage = tmp_path / "real_storage"
        movies = real_storage / "movies"
        movies.mkdir(parents=True)
        symlink_storage = tmp_path / "linked_storage"
        symlink_storage.symlink_to(real_storage)

        media_repo = MediaFileRepository(db_manager)
        job_repo = JobRepository(db_manager)
        _seed_media_row(media_repo, real_storage, rel_filepath="movies/Film.mkv")
        # Pass unresolved symlink path to verify rel_out resolves cleanly against storage_root
        symlinked_source = symlink_storage / "movies" / "Film.mkv"

        async def _fake_extract_ok(media_path, specs, **_kwargs):
            for sp in specs:
                sp.temp_output_path.write_text(
                    "1\n00:00:00,000 --> 00:00:01,000\nHello\n", encoding="utf-8"
                )
            return {sp.track_id: 1 for sp in specs}

        monkeypatch.setattr(
            "app.services.subtitle_service.extract_embedded_subtitles_to_srt",
            _fake_extract_ok,
        )

        # 1. CancelledError right before placement MUST clean up temp .mkvforge.sub.srt files
        calls = {"n": 0}

        def _cancel_after_extract() -> None:
            calls["n"] += 1
            raise asyncio.CancelledError()

        with pytest.raises(asyncio.CancelledError):
            await execute_subtitle_export(
                symlinked_source,
                rel_filepath="movies/Film.mkv",
                track_ids=[2],
                storage_root=symlink_storage,
                media_repo=media_repo,
                job_repo=job_repo,
                job_id="job-cancel-clean",
                check_cancelled=_cancel_after_extract,
            )
        leftover_temps = [p.name for p in movies.glob(f"*{AppConstants.SUBTITLE_TEMP_SUFFIX}")]
        assert leftover_temps == []

        # 2. Successful export via symlinked storage root returns clean relative POSIX path
        result = await execute_subtitle_export(
            symlinked_source,
            rel_filepath="movies/Film.mkv",
            track_ids=[2],
            storage_root=symlink_storage,
            media_repo=media_repo,
            job_repo=job_repo,
            job_id="job-symlink-ok",
        )
        assert result.exported_rel_filepaths == ["movies/Film.en.srt"]
        assert (real_storage / "movies" / "Film.en.srt").is_file()



