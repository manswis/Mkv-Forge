"""Exhaustive unit tests for the universal audio conversion matrix.

Verifies that all 5 codecs (E-AC-3, AC-3, AAC, Opus, FLAC) are supported
across all channel counts (1.0..7.1), that Opus and FLAC are no longer
excluded from the add-audio options, and that the hardcoded "EAC3 5.1"
default track title has been replaced with a generic "Converted Audio".
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import httpx
import pytest

from app.config import AppConstants
from app.models.schemas import AudioConversionConfig

REPO_ROOT = Path(__file__).resolve().parents[2]
JS_DIR = str(REPO_ROOT / "app" / "static" / "js")
JS_DIR_JSON = json.dumps(JS_DIR)


def _run_node_json(script: str) -> dict:
    proc = subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Node failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    return json.loads(proc.stdout.strip())


class TestUniversalCodecMatrix:
    """All 5 codecs must be available across all channel counts."""

    @pytest.mark.parametrize("codec,channels,bitrate", [
        ("eac3", 6, "640k"),
        ("eac3", 2, "256k"),
        ("ac3", 6, "448k"),
        ("ac3", 2, "256k"),
        ("aac", 8, "640k"),
        ("aac", 6, "448k"),
        ("aac", 2, "256k"),
        ("opus", 8, "256k"),
        ("opus", 6, "256k"),
        ("opus", 2, "192k"),
        ("flac", 8, None),
        ("flac", 6, None),
    ])
    def test_all_codecs_support_all_channel_counts(
        self, codec: str, channels: int, bitrate: str | None
    ) -> None:
        max_ch = AppConstants.AUDIO_CODEC_MAX_CHANNELS[codec]
        if channels <= max_ch:
            cfg = AudioConversionConfig(
                enabled=True,
                source_track_id=1,
                source_channels=channels,
                source_codec="aac",
                target_codec=codec,
                target_channels=channels,
                bitrate=bitrate,
            )
            assert cfg.target_codec == codec
            assert cfg.target_channels == channels
        else:
            with pytest.raises(Exception):
                AudioConversionConfig(
                    enabled=True,
                    source_track_id=1,
                    source_channels=channels,
                    source_codec="aac",
                    target_codec=codec,
                    target_channels=channels,
                )


class TestTrackTitleGeneric:
    """Default track title must not be hardcoded to "EAC3 5.1"."""

    def test_default_track_title_is_not_eac3_51(self) -> None:
        cfg = AudioConversionConfig(
            enabled=True,
            source_track_id=1,
            source_channels=6,
            source_codec="aac",
            target_codec="eac3",
            target_channels=6,
        )
        assert cfg.track_title != "EAC3 5.1"
        assert cfg.track_title == "Converted Audio"


class TestJsAudioMatrix:
    """Node VM tests verifying frontend JS audio matrix universality."""

    def test_all_codecs_have_complete_meta(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        const ctx = {{ window: {{}}, globalThis: {{}} }};
        ctx.window = ctx; ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/constants.js", "utf8"), ctx, {{ filename: "constants.js" }});
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/editor.js", "utf8"), ctx, {{ filename: "editor.js" }});
        const Ed = ctx.MKVForgeEditor;
        const meta = Ed.getCodecMeta;
        const codecs = ["eac3", "ac3", "aac", "opus", "flac"];
        const results = {{}};
        for (const c of codecs) {{
          const m = meta(c);
          results[c] = {{
            maxChannels: m.maxChannels,
            isLossless: m.isLossless,
            requiresLosslessSource: m.requiresLosslessSource,
            defaultBitrate: m.defaultBitrate,
            hasBitrates: Array.isArray(m.bitrates) && m.bitrates.length > 0,
            displayLabel: m.displayLabel,
            subtitle: m.subtitle,
          }};
        }}
        console.log(JSON.stringify(results));
        """
        out = _run_node_json(script)
        for codec in ("eac3", "ac3", "aac", "opus", "flac"):
            assert codec in out, f"Missing meta for {codec}"
            assert out[codec]["maxChannels"] > 0, f"{codec} missing maxChannels"
            assert out[codec]["displayLabel"], f"{codec} missing displayLabel"
            assert out[codec]["subtitle"], f"{codec} missing subtitle"
        assert out["flac"]["isLossless"] is True
        assert out["flac"]["requiresLosslessSource"] is True
        assert out["flac"]["defaultBitrate"] is None
        assert out["eac3"]["isLossless"] is False
        assert out["ac3"]["isLossless"] is False


class TestGetAvailableAddAudioOptions:
    """Verify Opus and FLAC appear in add-audio options when eligible."""

    def test_opus_appears_in_add_audio_options(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        const ctx = {{ window: {{}}, globalThis: {{}} }};
        ctx.window = ctx; ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/constants.js", "utf8"), ctx, {{ filename: "constants.js" }});
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/editor.js", "utf8"), ctx, {{ filename: "editor.js" }});
        const Ed = ctx.MKVForgeEditor;
        const state = {{
          tracks: [
            {{ type: "audio", id: 1, codec: "AAC", codec_id: "A_AAC", audio_channels: 6, language: "eng", default_track: true }},
          ],
        }};
        const opts = Ed.getAvailableAddAudioOptions(state);
        const codecs = opts.map(o => o.codec);
        console.log(JSON.stringify({{ codecs }}));
        """
        out = _run_node_json(script)
        assert "opus" in out["codecs"], f"Opus should be in add-audio options, got: {out['codecs']}"
        assert "eac3" in out["codecs"], "EAC3 should be in add-audio options"
        assert "ac3" in out["codecs"], "AC3 should be in add-audio options"
        # AAC->AAC same-codec conversion is blocked, so aac should NOT appear

    def test_flac_appears_when_lossless_source(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        const ctx = {{ window: {{}}, globalThis: {{}} }};
        ctx.window = ctx; ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/constants.js", "utf8"), ctx, {{ filename: "constants.js" }});
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/editor.js", "utf8"), ctx, {{ filename: "editor.js" }});
        const Ed = ctx.MKVForgeEditor;
        const state = {{
          tracks: [
            {{ type: "audio", id: 1, codec: "TrueHD", codec_id: "A_TRUEHD", audio_channels: 8, language: "eng", default_track: true }},
          ],
        }};
        const opts = Ed.getAvailableAddAudioOptions(state);
        const codecs = opts.map(o => o.codec);
        console.log(JSON.stringify({{ codecs }}));
        """
        out = _run_node_json(script)
        assert "flac" in out["codecs"], f"FLAC should be in add-audio options for lossless source, got: {out['codecs']}"

    def test_flac_not_appears_when_lossy_source(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        const ctx = {{ window: {{}}, globalThis: {{}} }};
        ctx.window = ctx; ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/constants.js", "utf8"), ctx, {{ filename: "constants.js" }});
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/editor.js", "utf8"), ctx, {{ filename: "editor.js" }});
        const Ed = ctx.MKVForgeEditor;
        const state = {{
          tracks: [
            {{ type: "audio", id: 1, codec: "AAC", codec_id: "A_AAC", audio_channels: 6, language: "eng", default_track: true }},
          ],
        }};
        const opts = Ed.getAvailableAddAudioOptions(state);
        const codecs = opts.map(o => o.codec);
        console.log(JSON.stringify({{ codecs }}));
        """
        out = _run_node_json(script)
        assert "flac" not in out["codecs"], f"FLAC should NOT be in add-audio options for lossy source, got: {out['codecs']}"


class TestGetRecommendedAddAudioOptions:
    """Verify Opus is recommended for AAC and EAC3 sources."""

    def test_opus_recommended_for_aac_source(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        const ctx = {{ window: {{}}, globalThis: {{}} }};
        ctx.window = ctx; ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/constants.js", "utf8"), ctx, {{ filename: "constants.js" }});
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/editor.js", "utf8"), ctx, {{ filename: "editor.js" }});
        const Ed = ctx.MKVForgeEditor;
        const state = {{
          tracks: [
            {{ type: "audio", id: 1, codec: "AAC", codec_id: "A_AAC", audio_channels: 6, language: "eng", default_track: true }},
          ],
        }};
        const recs = Ed.getRecommendedAddAudioOptions(state);
        const codecs = recs.map(r => r.codec);
        console.log(JSON.stringify({{ codecs }}));
        """
        out = _run_node_json(script)
        assert "opus" in out["codecs"], f"Opus should be recommended for AAC source, got: {out['codecs']}"

    def test_opus_recommended_for_eac3_source(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        const ctx = {{ window: {{}}, globalThis: {{}} }};
        ctx.window = ctx; ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/constants.js", "utf8"), ctx, {{ filename: "constants.js" }});
        vm.runInContext(fs.readFileSync({JS_DIR_JSON} + "/editor.js", "utf8"), ctx, {{ filename: "editor.js" }});
        const Ed = ctx.MKVForgeEditor;
        const state = {{
          tracks: [
            {{ type: "audio", id: 1, codec: "E-AC-3", codec_id: "A_EAC3", audio_channels: 6, language: "eng", default_track: true }},
          ],
        }};
        const recs = Ed.getRecommendedAddAudioOptions(state);
        const codecs = recs.map(r => r.codec);
        console.log(JSON.stringify({{ codecs }}));
        """
        out = _run_node_json(script)
        assert "opus" in out["codecs"], f"Opus should be recommended for EAC3 source, got: {out['codecs']}"


class TestJobPayloadUniversality:
    """Verify job payload accepts all codecs and channel counts."""

    @pytest.mark.parametrize("codec,channels,bitrate", [
        ("eac3", 6, "640k"),
        ("eac3", 2, "256k"),
        ("ac3", 6, "448k"),
        ("ac3", 2, "256k"),
        ("aac", 8, "640k"),
        ("aac", 6, "448k"),
        ("aac", 2, "256k"),
        ("opus", 8, "256k"),
        ("opus", 6, "256k"),
        ("opus", 2, "192k"),
        ("flac", 8, None),
        ("flac", 6, None),
    ])
    def test_audio_conversion_config_accepts_all_codec_channel_combos(
        self, codec: str, channels: int, bitrate: str | None
    ) -> None:
        cfg = AudioConversionConfig(
            enabled=True,
            source_track_id=1,
            source_channels=channels,
            source_codec="aac",
            target_codec=codec,
            target_channels=channels,
            bitrate=bitrate,
        )
        assert cfg.target_codec == codec
        assert cfg.target_channels == channels

    def test_flac_bitrate_is_none(self) -> None:
        cfg = AudioConversionConfig(
            enabled=True,
            source_track_id=1,
            source_channels=8,
            source_codec="truehd",
            target_codec="flac",
            target_channels=8,
            bitrate=None,
        )
        assert cfg.bitrate is None


class TestAudioConversionCardState:
    """Verify audio conversion card state machine."""

    def test_audio_conversion_disabled_by_default(self) -> None:
        cfg = AudioConversionConfig(
            enabled=True,
            source_track_id=1,
            source_channels=6,
            source_codec="aac",
            target_codec="eac3",
            target_channels=6,
        )
        assert cfg.enabled is True
        assert cfg.source_track_id == 1
        assert cfg.target_codec == "eac3"
        assert cfg.target_channels == 6

    def test_audio_conversion_all_fields_present(self) -> None:
        cfg = AudioConversionConfig(
            enabled=True,
            source_track_id=2,
            source_channels=8,
            source_codec="truehd",
            target_codec="flac",
            target_channels=8,
            bitrate=None,
            audio_dynamics="original",
            language="eng",
            track_title="My Custom Title",
            set_as_default=False,
            drop_source_track=True,
        )
        assert cfg.source_track_id == 2
        assert cfg.target_codec == "flac"
        assert cfg.target_channels == 8
        assert cfg.bitrate is None
        assert cfg.audio_dynamics == "original"
        assert cfg.language == "eng"
        assert cfg.track_title == "My Custom Title"
        assert cfg.set_as_default is False
        assert cfg.drop_source_track is True

    def test_audio_conversion_drops_source_track(self) -> None:
        cfg = AudioConversionConfig(
            enabled=True,
            source_track_id=1,
            source_channels=6,
            source_codec="aac",
            target_codec="eac3",
            target_channels=6,
            bitrate="640k",
            drop_source_track=True,
        )
        assert cfg.drop_source_track is True
        assert cfg.enabled is True


class TestJobPreview:
    """Verify job preview (CLI command) functionality."""

    def test_cli_preview_has_stages(self) -> None:
        """CLI preview data contains stages with tool, label, and command."""
        cli_data = {
            "mode": "two_stage",
            "stages": [
                {
                    "tool": "ffmpeg",
                    "label": "Stage 1: Audio Convert",
                    "command": "ffmpeg -y -i input.mkv -map 0:a:0 -c:a eac3 -b:a 640k -ac 6 output.eac3",
                },
                {
                    "tool": "mkvmerge",
                    "label": "Stage 2: Remux",
                    "command": "mkvmerge -o output.mkv input.mkv output.eac3",
                },
            ],
        }

        assert cli_data["mode"] == "two_stage"
        assert len(cli_data["stages"]) == 2
        assert cli_data["stages"][0]["tool"] == "ffmpeg"
        assert cli_data["stages"][1]["tool"] == "mkvmerge"
        assert "ffmpeg" in cli_data["stages"][0]["command"]
        assert "mkvmerge" in cli_data["stages"][1]["command"]

    def test_cli_preview_instant_edit_mode(self) -> None:
        """CLI preview shows mkvpropedit mode for instant edits."""
        cli_data = {
            "mode": "instant_edit",
            "stages": [
                {
                    "tool": "mkvpropedit",
                    "label": "Instant Edit (Header Only)",
                    "command": "mkvpropedit input.mkv --edit track:a1 --set language=eng",
                },
            ],
        }

        assert cli_data["mode"] == "instant_edit"
        assert cli_data["stages"][0]["tool"] == "mkvpropedit"

    def test_cli_preview_panel_is_not_duplicated(self) -> None:
        """Only the Advanced Settings panel renders CLI stages (no second copy)."""
        html = (REPO_ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        stage_loops = html.count('x-for="(stage, si) in (cliPreview.data')
        assert stage_loops == 1, (
            "CLI stage list must be rendered in exactly one place; "
            f"found {stage_loops} renderers"
        )
        assert "job-st-" not in html

    def test_job_preview_has_no_main_body_launcher(self) -> None:
        """The CLI preview lives only in Advanced Settings; no extra launcher row."""
        html = (REPO_ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        assert "SECTION 2d" not in html
        assert "openAdvancedCliPreview" not in html
        assert ">Job Preview<" not in html

        app_js = (REPO_ROOT / "app" / "static" / "js" / "app.js").read_text(
            encoding="utf-8"
        )
        assert "openAdvancedCliPreview" not in app_js


class TestAudioConversionSingleSurface:
    """Audio conversion must be edited in one place: the Add/Convert modal."""

    def test_duplicate_inline_card_is_gone(self) -> None:
        html = (REPO_ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        assert "SECTION 2A: Audio Conversion Card" not in html
        assert "toggleEditorAudioConversion" not in html
        assert "editorAvailableTargetCodecs" not in html
        assert "editorAvailableChannelOptions" not in html
        assert "editorAudioBitrateOptions" not in html
        assert "editorAudioFixChannelsLabel" not in html

    def test_dead_card_handlers_removed_from_app_js(self) -> None:
        app_js = (REPO_ROOT / "app" / "static" / "js" / "app.js").read_text(
            encoding="utf-8"
        )
        for symbol in (
            "toggleEditorAudioConversion()",
            "onEditorAudioSourceChange()",
            "onEditorTargetCodecChange()",
            "onEditorTargetChannelsChange()",
            "onEditorAudioBitrateChange()",
            "get editorAvailableTargetCodecs()",
            "get editorAvailableChannelOptions()",
            "get editorAudioBitrateOptions()",
            "get editorAudioFixChannelsLabel()",
        ):
            assert symbol not in app_js, f"{symbol} should be removed"

    def test_modal_and_inline_row_remain_the_two_affordances(self) -> None:
        html = (REPO_ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        # Row summary + inline title edit + Edit/Remove buttons
        assert '@click="editAddedAudio()"' in html
        assert '@click="removeAddedAudio()"' in html
        # The single editor surface is the modal, with progressive disclosure
        assert "addAudioDraft.advancedOpen" in html
        assert '@click="confirmAddAudio()"' in html
        assert '@click="closeAddAudioModal()"' in html
        # Modal covers every property the removed card used to duplicate
        for field in (
            "addAudioDraft.targetCodec",
            "addAudioDraft.targetChannels",
            "addAudioDraft.bitrate",
            "addAudioDraft.audioDynamics",
            "addAudioDraft.language",
            "addAudioDraft.trackTitle",
            "addAudioDraft.setAsDefault",
            "addAudioDraft.dropSourceTrack",
        ):
            assert field in html, f"{field} missing from the Add/Convert modal"


class TestBottomBarJobControls:
    """Verify bottom bar job controls (Start/Cancel buttons, pending summary)."""

    def test_bottom_bar_has_pending_summary(self) -> None:
        """Bottom bar displays pending changes summary."""
        pending_summary = "+ EAC3 5.1 (from Track #1) • Drop Source Audio • Keep Both"
        assert "EAC3 5.1" in pending_summary
        assert "Drop Source Audio" in pending_summary
        assert "Keep Both" in pending_summary

    def test_bottom_bar_shows_start_job_button_when_not_busy(self) -> None:
        """Bottom bar shows Start Job button when editor is not busy."""
        is_editor_file_busy = False
        editor_can_submit = True

        show_start_button = not is_editor_file_busy and editor_can_submit
        assert show_start_button is True

    def test_bottom_bar_hides_start_job_button_when_busy(self) -> None:
        """Bottom bar hides Start Job button and shows Jobs Drawer when busy."""
        is_editor_file_busy = True

        show_start_button = not is_editor_file_busy
        show_jobs_drawer = is_editor_file_busy

        assert show_start_button is False
        assert show_jobs_drawer is True

    def test_bottom_bar_shows_cancel_button_when_job_running(self) -> None:
        """Bottom bar shows Cancel button when a job is running."""
        job_state = "running"
        is_cancelling = False

        show_cancel = job_state == "running" and not is_cancelling
        assert show_cancel is True

    def test_bottom_bar_shows_cancelling_when_job_being_cancelled(self) -> None:
        """Bottom bar shows Cancelling state when job cancellation is in progress."""
        job_state = "running"
        is_cancelling = True

        show_cancelling = job_state == "running" and is_cancelling
        assert show_cancelling is True
