"""Exhaustive unit, batch compiler, HTML/CSS, and JS VM tests for Container Rebuild & Editor Redesign."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from app.config import AppConstants
from app.db.connection import DatabaseManager
from app.db.repositories import TemplateRepository
from app.models.schemas import (
    BatchAudioRule,
    BatchContainerRule,
    BatchFileOverride,
    BatchRuleSpec,
    JobConfig,
    ParsedTrackInfo,
    TrackEditConfig,
)
from app.services.batch_compiler import compile_batch_rule_for_file
from app.services.job_summary import summarize_job_changes
from app.services.mkvpropedit_runner import can_use_instant_header_edit

REPO_ROOT = Path(__file__).resolve().parents[2]
INDEX_HTML_PATH = REPO_ROOT / "app" / "static" / "index.html"
APP_CSS_PATH = REPO_ROOT / "app" / "static" / "css" / "app.css"


def _make_compliant_mkv_row(file_id: int = 1, filename: str = "Movie.mkv") -> dict:
    raw_probe = {
        "container": {"type": "Matroska", "properties": {}},
        "tracks": [
            {
                "id": 0,
                "type": "video",
                "codec": "MPEG-4p10/AVC/H.264",
                "properties": {
                    "language": "eng",
                    "default_track": True,
                    "pixel_dimensions": "1920x1080",
                },
            },
            {
                "id": 1,
                "type": "audio",
                "codec": "AC-3",
                "properties": {
                    "language": "eng",
                    "audio_channels": 6,
                    "default_track": True,
                },
            },
        ],
    }
    return {
        "id": file_id,
        "filepath": f"Movies/{filename}",
        "folder": "/Movies",
        "filename": filename,
        "size_bytes": 1_500_000_000,
        "duration_us": 7_200_000_000,
        "scan_status": AppConstants.FILE_SCAN_STATUS_READY,
        "raw_json": json.dumps(raw_probe),
    }


class TestBackendContainerRebuild:
    """Verify BatchContainerRule, batch_compiler, job_summary, mkvpropedit, and templates."""

    def test_compliant_mkv_skips_by_default_and_enqueues_when_rebuild_enabled(self) -> None:
        row = _make_compliant_mkv_row()
        base_rule = BatchRuleSpec(
            container=BatchContainerRule(
                title_action="keep",
                strip_global_tags=False,
                strip_track_tags=False,
                strip_attachments=False,
                strip_chapters=False,
                smart_fill_track_names=False,
                rebuild_container=False,
            ),
            audio=BatchAudioRule(enabled=False),
            output_mode="replace",
        )

        # 1. Without rebuild_container, compliant MKV is skipped and has no rebuild chip
        skipped = compile_batch_rule_for_file(row, rule=base_rule)
        assert skipped.action == AppConstants.BATCH_PLAN_ACTION_SKIP_COMPLIANT
        assert skipped.job_config is None
        assert not any(c.chip_id == "tag:rebuild_container" for c in skipped.chips)

        # 2. With rebuild_container=True, compliant MKV enqueues as remux_only with prefer_instant_edit=False
        rebuild_rule = base_rule.model_copy(
            update={"container": base_rule.container.model_copy(update={"rebuild_container": True})}
        )
        enqueued = compile_batch_rule_for_file(row, rule=rebuild_rule)
        assert enqueued.action == AppConstants.BATCH_PLAN_ACTION_ENQUEUE
        assert enqueued.stage_plan == AppConstants.BATCH_STAGE_REMUX_ONLY
        assert enqueued.job_config is not None
        assert enqueued.job_config.prefer_instant_edit is False
        rebuild_chip = next(c for c in enqueued.chips if c.chip_id == "tag:rebuild_container")
        assert rebuild_chip.selected is True
        assert rebuild_chip.default_selected is True
        assert rebuild_chip.overridden is False
        assert rebuild_chip.override_key == AppConstants.BATCH_OVERRIDE_REBUILD_CONTAINER
        assert any(ch.label == "Rebuild MKV container" for ch in enqueued.changes)

        # 3. Per-file override rebuild_container=False disables rebuild and reverts to skip
        override_off = compile_batch_rule_for_file(
            row,
            rule=rebuild_rule,
            file_override=BatchFileOverride(rebuild_container=False),
        )
        assert override_off.action == AppConstants.BATCH_PLAN_ACTION_SKIP_COMPLIANT
        assert override_off.has_overrides is True
        off_chip = next(c for c in override_off.chips if c.chip_id == "tag:rebuild_container")
        assert off_chip.selected is False
        assert off_chip.overridden is True

        # 4. Per-file override rebuild_container=True on rule with rebuild_container=False forces enqueue
        override_on = compile_batch_rule_for_file(
            row,
            rule=base_rule,
            file_override=BatchFileOverride(rebuild_container=True),
        )
        assert override_on.action == AppConstants.BATCH_PLAN_ACTION_ENQUEUE
        assert override_on.job_config is not None
        assert override_on.job_config.prefer_instant_edit is False
        assert override_on.has_overrides is True
        on_chip = next(c for c in override_on.chips if c.chip_id == "tag:rebuild_container")
        assert on_chip.selected is True
        assert on_chip.default_selected is False
        assert on_chip.overridden is True

    def test_mp4_does_not_emit_redundant_rebuild_chip_and_summary(self) -> None:
        mp4_row = _make_compliant_mkv_row(file_id=2, filename="Clip.mp4")
        rebuild_rule = BatchRuleSpec(
            container=BatchContainerRule(
                title_action="keep",
                strip_global_tags=False,
                strip_track_tags=False,
                strip_attachments=False,
                smart_fill_track_names=False,
                rebuild_container=True,
            ),
            audio=BatchAudioRule(enabled=False),
            output_mode="replace",
        )
        plan = compile_batch_rule_for_file(mp4_row, rule=rebuild_rule)
        assert plan.action == AppConstants.BATCH_PLAN_ACTION_ENQUEUE
        assert not any(c.chip_id == "tag:rebuild_container" for c in plan.chips)
        assert not any(ch.label == "Rebuild MKV container" for ch in plan.changes)

    def test_job_summary_and_mkvpropedit_guard_for_rebuild_container(self, tmp_path: Path) -> None:
        cfg = JobConfig(
            tracks=[
                TrackEditConfig(id=0, type="video", enabled=True),
                TrackEditConfig(id=1, type="audio", enabled=True),
            ],
            output_mode="replace",
            prefer_instant_edit=False,
        )
        mode, changes = summarize_job_changes(
            cfg.model_dump_json(),
            filepath="Movies/Film.mkv",
        )
        assert mode == "replace"
        assert [c.label for c in changes] == ["Rebuild MKV container"]

        # MP4 with prefer_instant_edit=False does NOT add duplicate Rebuild MKV container chip
        _, mp4_changes = summarize_job_changes(
            cfg.model_dump_json(),
            filepath="Movies/Film.mp4",
        )
        assert not any(c.label == "Rebuild MKV container" for c in mp4_changes)

        # mkvpropedit strictly rejects prefer_instant_edit=False
        mkv = tmp_path / "Film.mkv"
        mkv.write_bytes(b"mkv")
        tracks = [
            ParsedTrackInfo(id=0, type="video", codec="H.264"),
            ParsedTrackInfo(id=1, type="audio", codec="AC-3"),
        ]
        eligible, reason = can_use_instant_header_edit(
            mkv, cfg, source_tracks=tracks, binary_available=True
        )
        assert eligible is False
        assert reason == "instant edit disabled by config"

    def test_template_repository_persists_rebuild_container_flag(self, tmp_path: Path) -> None:
        db = DatabaseManager(tmp_path / "tpl.db")
        db.initialize()
        repo = TemplateRepository(db)
        rule = BatchRuleSpec(
            container=BatchContainerRule(
                title_action="keep",
                strip_global_tags=False,
                strip_track_tags=False,
                rebuild_container=True,
            ),
            audio=BatchAudioRule(enabled=False),
            output_mode="replace",
        )
        created = repo.create_template(
            name="Fix Jellyfin Seeking",
            description="Lossless MKV container rebuild",
            rule_json=rule.model_dump_json(),
        )
        loaded = repo.get_by_id(created["id"])
        assert loaded is not None
        parsed = BatchRuleSpec.model_validate_json(loaded["rule_json"])
        assert parsed.container.rebuild_container is True


class TestEditorRedesignAndBatchFrontend:
    """Verify HTML/CSS invariants and 100% logic coverage of new JS functions in Node VM."""

    def test_editor_redesign_and_batch_rebuild_html_css_contract(self) -> None:
        html = INDEX_HTML_PATH.read_text(encoding="utf-8")
        css = APP_CSS_PATH.read_text(encoding="utf-8")

        # Duplicate Advanced sections removed completely
        assert "Deep Container Stripping" not in html
        assert "Per-Track Fine-Tuning" not in html

        # Inline language + expandable Flags drawer live inside Section 2 Tracks
        tracks_start = html.index("SECTION 2: Tracks")
        att_start = html.index("SECTION 2b: Attachments Inspector", tracks_start)
        tracks_html = html[tracks_start:att_start]
        assert 'x-model="row.track.language"' in tracks_html
        assert 'toggleTrackFlagsDrawer(row.track)' in tracks_html
        assert "row.track.flagsOpen && row.track.enabled && !row.isDroppedByAudioFix" in tracks_html
        assert "border-accent/40" in tracks_html
        assert "border-accent/50" not in tracks_html
        assert ".border-accent\\/40" in css

        # Attachments header exposes Strip all / Keep all toggle
        output_start = html.index("SECTION 3: Output Behavior Inspector", att_start)
        att_html = html[att_start:output_start]
        assert "Ed.setAllAttachmentsEnabled(editor, !editorAllAttachmentsKept)" in att_html

        # Slim Advanced Settings panel sits AFTER Output Behavior with Rebuild Container switch & auto-scroll refs
        assert 'x-ref="editorScrollBody"' in html
        adv_start = html.index("Advanced Settings Inspector", output_start)
        adv_end = html.index("</fieldset>", adv_start)
        adv_html = html[adv_start:adv_end]
        assert 'x-ref="editorAdvancedPanel"' in adv_html
        assert '@click="toggleEditorAdvanced()"' in adv_html
        assert "editorAdvancedActiveCount" in adv_html
        assert "Rebuild container (fix seeking)" in adv_html
        assert (
            "Forces full lossless remux — rewrites seek index (Cues) &amp; bitrate tags. Disables Instant Edit."
            in adv_html
        )
        assert "Jellyfin" not in adv_html
        assert "ExoPlayer" not in adv_html
        assert "editor.rebuildContainer = !editor.rebuildContainer" in adv_html
        assert "MP4 sources always perform a full lossless MKV container remux automatically." in adv_html

        # Batch Studio Tab 3 contains Rebuild MKV container checkbox
        tab3_start = html.index("Tab 3: Output Destination")
        tab3_end = html.index("Live Per-File Dry-Run Preview Matrix", tab3_start)
        tab3_html = html[tab3_start:tab3_end]
        assert 'id="batch-rebuild-container-checkbox"' in tab3_html
        assert 'x-model="batchModal.rule.container.rebuild_container"' in tab3_html
        assert "onBatchRuleChange(C.BATCH.OVERRIDE_REBUILD_CONTAINER)" in tab3_html

    def test_editor_batch_and_app_js_rebuild_and_inline_flags_in_node_vm(self) -> None:
        script = r"""
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const jsDir = path.join(process.cwd(), 'app/static/js');
const ctx = {
  console,
  setTimeout,
  clearTimeout,
  Promise,
  URL,
  URLSearchParams,
  Date,
  Math,
  JSON,
  Array,
  Object,
  Number,
  String,
  Boolean,
  RegExp,
  Map,
  Set,
  Error,
  encodeURIComponent,
  decodeURIComponent,
  localStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
  sessionStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
  history: { state: null, pushState: () => {}, replaceState: () => {} },
  location: { hash: '#/library', pathname: '/', search: '', href: 'http://localhost/#/library' },
  document: {
    body: { style: { overflow: '' } },
    documentElement: { style: { setProperty: () => {} }, dataset: {}, classList: { toggle: () => {}, add: () => {}, remove: () => {} } },
    addEventListener: () => {},
    querySelector: () => null,
    visibilityState: 'visible',
  },
  navigator: { clipboard: { writeText: async () => {} } },
  matchMedia: () => ({ matches: false, addEventListener: () => {} }),
  fetch: async () => ({ ok: true, status: 200, json: async () => ({}) }),
};
ctx.window = ctx;
ctx.globalThis = ctx;

for (const file of [
  'constants.js',
  'formatters.js',
  'folder_tree.js',
  'chapters.js',
  'chapters_controller.js',
  'editor.js',
  'batch.js',
  'api.js',
  'app.js',
]) {
  vm.runInNewContext(fs.readFileSync(path.join(jsDir, file), 'utf8'), ctx, { filename: file });
}

const Ed = ctx.MKVForgeEditor;
const Batch = ctx.MKVForgeBatch;
const C = ctx.MKVForgeConstants;

// 1. Editor state, inline flagsOpen, countActiveTrackFlags, countAdvancedActiveOptions
const mkvFile = {
  id: 10,
  filename: 'Film.mkv',
  filepath: 'Movies/Film.mkv',
  folder: '/Movies',
  container_title: '',
  has_global_tags: false,
  has_track_tags: false,
  attachments: [
    { id: 1, file_name: 'cover.jpg', content_type: 'image/jpeg', size_bytes: 1200 },
  ],
  tracks: [
    { id: 0, type: 'video', codec: 'H.264', language: 'eng', default_track: true, forced_track: false },
    { id: 1, type: 'audio', codec: 'AC-3', language: 'und', audio_channels: 6, default_track: true, forced_track: false },
  ],
};
const mp4File = { ...mkvFile, id: 11, filename: 'Clip.mp4', filepath: 'Movies/Clip.mp4' };
const cleanPrefs = { default_remove_all_metadata: false, default_strip_global_tags: false, default_output_mode: 'replace' };

const st = Ed.createEditorState(mkvFile, cleanPrefs);
if (st.rebuildContainer !== false) throw new Error('Expected rebuildContainer default false');
if (st.tracks.some((t) => t.flagsOpen !== false)) throw new Error('Expected flagsOpen default false on tracks');
if (Ed.countActiveTrackFlags(null) !== 0) throw new Error('null track must count 0 flags');
if (Ed.countActiveTrackFlags({}) !== 0) throw new Error('empty track must count 0 flags');
if (Ed.countActiveTrackFlags({
  default_track: true,
  forced_track: true,
  flag_hearing_impaired: true,
  flag_commentary: true,
  flag_original: true,
  flag_visual_impaired: true,
}) !== 6) throw new Error('all 6 flags must count 6');

if (Ed.countAdvancedActiveOptions(null, mkvFile) !== 0) throw new Error('null state must count 0');
if (Ed.countAdvancedActiveOptions(st, mkvFile) !== 0) throw new Error('default state must count 0');
if (Ed.hasPendingChanges(st, mkvFile) !== false) throw new Error('clean MKV should have no pending changes');

// Toggling rebuildContainer enables pending changes, disables instant edit, sets prefer_instant_edit=false
st.rebuildContainer = true;
if (Ed.countAdvancedActiveOptions(st, mkvFile) !== 1) throw new Error('rebuildContainer=true must count 1');
if (Ed.countAdvancedActiveOptions(st, mp4File) !== 0) throw new Error('MP4 must count 0 advanced rebuild options');
if (Ed.hasPendingChanges(st, mkvFile) !== true) throw new Error('rebuildContainer=true must enable pending changes');
if (Ed.isInstantHeaderEditEligible(st, mkvFile) !== false) throw new Error('rebuildContainer=true must disable Instant Edit');
if (Ed.buildPendingSummary(st, mkvFile) !== 'Rebuild MKV container') {
  throw new Error('Unexpected summary: ' + Ed.buildPendingSummary(st, mkvFile));
}
const payloadRebuild = Ed.buildJobRequestPayload(st, mkvFile);
if (payloadRebuild.config.prefer_instant_edit !== false) {
  throw new Error('Expected prefer_instant_edit=false when rebuildContainer=true');
}

// Turning rebuildContainer back off + editing title re-enables Instant Edit & prefer_instant_edit=true
st.rebuildContainer = false;
st.containerTitle = 'Clean Title';
if (Ed.isInstantHeaderEditEligible(st, mkvFile) !== true) throw new Error('Expected Instant Edit when rebuildContainer=false');
const payloadInstant = Ed.buildJobRequestPayload(st, mkvFile);
if (payloadInstant.config.prefer_instant_edit !== true) {
  throw new Error('Expected prefer_instant_edit=true when rebuildContainer=false');
}

// 2. Batch rule creation, cloning, serialization, tab summary, and chip override
const defRule = Batch.createDefaultBatchRule(cleanPrefs);
if (defRule.container.rebuild_container !== false) throw new Error('Expected default batch rebuild_container=false');
if (Batch.formatOutputTabSummary(null) !== 'Keep Both') throw new Error('null rule must return Keep Both');
if (Batch.formatOutputTabSummary(defRule) !== 'Replace') throw new Error('Unexpected base output summary');
if (Batch.formatOutputTabSummary({ ...defRule, output_mode: 'keep_both', rename: { enabled: true, pattern: '' } }) !== 'Keep Both') {
  throw new Error('Blank rename pattern must not append Rename');
}
if (Batch.formatOutputTabSummary({ ...defRule, output_mode: 'save_as', container: { ...defRule.container, rebuild_container: true } }) !== 'Save As · Rebuild') {
  throw new Error('Expected Save As · Rebuild');
}

const clonedOn = Batch.cloneBatchRule({ ...defRule, container: { ...defRule.container, rebuild_container: true } }, cleanPrefs);
if (clonedOn.container.rebuild_container !== true) throw new Error('cloneBatchRule must preserve rebuild_container=true');
if (Batch.formatOutputTabSummary(clonedOn) !== 'Replace · Rebuild') {
  throw new Error('Expected Replace · Rebuild, got ' + Batch.formatOutputTabSummary(clonedOn));
}
clonedOn.rename = { enabled: true, pattern: 'Movie_', start_number: 1 };
if (Batch.formatOutputTabSummary(clonedOn) !== 'Replace · Rebuild · Rename') {
  throw new Error('Expected Replace · Rebuild · Rename, got ' + Batch.formatOutputTabSummary(clonedOn));
}
if (Batch.serializeBatchRule(defRule, cleanPrefs) === Batch.serializeBatchRule(clonedOn, cleanPrefs)) {
  throw new Error('serializeBatchRule must differ when rebuild_container changes');
}

const legacyCloned = Batch.cloneBatchRule({ container: { title_action: 'keep' } }, cleanPrefs);
if (legacyCloned.container.rebuild_container !== false) throw new Error('Legacy template must default rebuild_container=false');

const ov1 = Batch.toggleFileChipOverride({}, 10, {
  override_key: C.BATCH.OVERRIDE_REBUILD_CONTAINER,
  selected: true,
  default_selected: true,
  disabled: false,
});
if (!ov1['10'] || ov1['10'].rebuild_container !== false) throw new Error('Expected rebuild_container=false override');
const ovCleared = Batch.clearOverrideFieldForAllFiles(ov1, C.BATCH.OVERRIDE_REBUILD_CONTAINER);
if (Object.keys(ovCleared).length !== 0) throw new Error('Expected cleared override map');

// 3. App controller helpers (editorAdvancedActiveCount, editorAllAttachmentsKept, toggleTrackFlagsDrawer)
const app = ctx.mkvForgeApp();
app.editorFile = mkvFile;
app.editor = Ed.createEditorState(mkvFile, cleanPrefs);
if (app.editorAdvancedActiveCount !== 0) throw new Error('Expected 0 advanced active');
app.editor.rebuildContainer = true;
if (app.editorAdvancedActiveCount !== 1) throw new Error('Expected 1 advanced active');

if (app.editorAllAttachmentsKept !== true) throw new Error('Expected all attachments kept initially');
Ed.setAllAttachmentsEnabled(app.editor, false);
if (app.editorAllAttachmentsKept !== false) throw new Error('Expected attachments stripped');
app.editor.attachments = [];
if (app.editorAllAttachmentsKept !== false) throw new Error('Empty attachments must return false');

const trk = app.editor.tracks[1];
app.toggleTrackFlagsDrawer(trk);
if (trk.flagsOpen !== true) throw new Error('Expected flagsOpen=true after toggle');
app.toggleTrackFlagsDrawer(trk);
if (trk.flagsOpen !== false) throw new Error('Expected flagsOpen=false after second toggle');
trk.enabled = false;
app.toggleTrackFlagsDrawer(trk);
if (trk.flagsOpen !== false) throw new Error('Disabled track must not toggle flagsOpen');
app.toggleTrackFlagsDrawer(null);

// 4. toggleEditorAdvanced auto-scrolls modal body when expanding below viewport
let scrollCalls = [];
let intoViewCalls = [];
const mockContainer = {
  scrollTop: 100,
  getBoundingClientRect: () => ({ bottom: 500 }),
  scrollTo: (opts) => scrollCalls.push(opts),
};
const mockPanelBelow = {
  getBoundingClientRect: () => ({ bottom: 620 }),
  scrollIntoView: (opts) => intoViewCalls.push(opts),
};
app.$refs = { editorScrollBody: mockContainer, editorAdvancedPanel: mockPanelBelow };
app.$nextTick = (fn) => fn();

// Opening triggers smooth scroll by overflow (120) + padding (12) => top 232
app.toggleEditorAdvanced();
if (app.editor.advancedOpen !== true) throw new Error('Expected advancedOpen=true');
if (scrollCalls.length !== 1 || scrollCalls[0].top !== 232 || scrollCalls[0].behavior !== 'smooth') {
  throw new Error('Unexpected scrollTo call: ' + JSON.stringify(scrollCalls));
}

// Closing must NOT scroll
app.toggleEditorAdvanced();
if (app.editor.advancedOpen !== false || scrollCalls.length !== 1) {
  throw new Error('Closing Advanced Settings must not trigger scroll');
}

// Already-visible panel (bottom <= container.bottom) does not scroll unnecessarily
const mockPanelVisible = { getBoundingClientRect: () => ({ bottom: 480 }) };
app._scrollElementIntoModalView(mockContainer, mockPanelVisible);
if (scrollCalls.length !== 1) throw new Error('Visible panel should not trigger scroll');

// Container without scrollTo falls back to direct scrollTop assignment
const legacyContainer = {
  scrollTop: 40,
  getBoundingClientRect: () => ({ bottom: 300 }),
};
app._scrollElementIntoModalView(legacyContainer, { getBoundingClientRect: () => ({ bottom: 360 }) });
if (legacyContainer.scrollTop !== 112) throw new Error('Expected fallback scrollTop 112, got ' + legacyContainer.scrollTop);

// Missing container falls back to target.scrollIntoView({ behavior, block: 'end' })
app._scrollElementIntoModalView(null, mockPanelBelow);
if (intoViewCalls.length !== 1 || intoViewCalls[0].block !== 'end') {
  throw new Error('Expected scrollIntoView fallback: ' + JSON.stringify(intoViewCalls));
}

// Reduced motion preference switches behavior to 'auto'
ctx.matchMedia = () => ({ matches: true, addEventListener: () => {} });
if (app._resolveScrollBehavior() !== 'auto') throw new Error('Expected auto under prefers-reduced-motion');

// Null target & null editor are safe no-ops
app._scrollElementIntoModalView(mockContainer, null);
app.editor = null;
app.toggleEditorAdvanced();

// Promise fallback when $nextTick is absent
app.editor = Ed.createEditorState(mkvFile, cleanPrefs);
app.$nextTick = null;
app.$refs = { editorScrollBody: mockContainer, editorAdvancedPanel: mockPanelBelow };
app.toggleEditorAdvanced();

console.log('OK');
"""
        proc = subprocess.run(
            ["node", "-e", script],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
        assert "OK" in proc.stdout
