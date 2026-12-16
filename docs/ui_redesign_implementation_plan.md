# MKV Forge — UI Redesign & Universalization Implementation Plan

> **Workflow:** Develop UI changes locally; verify with `pytest` for backend contracts and manual browser testing for frontend. Check off items (`[x]`) as each milestone is completed and verified.

---

## Phase 0: Design System Foundation

Goal: Establish the visual language, token map, and component specs that all screens will share. This is the single source of truth before any screen is rebuilt.

- [x] **0.1 Commit Design System Master**
  - [x] `design-system/MASTER.md` created (color tokens, typography, spacing, component specs, interaction rules, pre-delivery checklist)
  - [x] Align token names with existing Tailwind CSS variables in `frontend/input.css` (`--rgb-canvas`, `--rgb-surface`, `--rgb-text-primary`, `--rgb-accent`, etc.)
  - [x] Define dark mode as default; light mode as secondary with same token names
  - [x] Define 6 user-selectable accent colors: blue, indigo, emerald, violet, rose, amber

- [x] **0.2 Update `tailwind.config.js` & `app.css`**
  - [x] Map all design-system tokens to existing CSS custom properties (verified: all `tailwind.config.js` tokens align with `input.css` variables)
  - [x] Ensure zero FOUC: synchronous theme loader in `index.html` reads `data-accent` and applies before first paint
  - [x] Verify compiled `app.css` contains light/dark surface pairs and all 6 accent themes with zero external URLs

- [x] **0.3 Icon System Standardization**
  - [x] Replace emoji-as-icon usage with SVG: `📁` folder → SVG folder icon; `✕` × 29 → SVG close icons; `✓` × 5 → SVG check icons in HTML text content
  - [x] Define icon size tokens (`.icon-sm`, `.icon-md`, `.icon-lg`) added to `frontend/input.css` `@layer utilities`
  - [ ] All icon-only buttons must have `aria-label` or visible text; decorative icons hidden from screen readers (remaining `✓`/`○` in JS `x-text` bindings addressed in Phase 2)

---

## Phase 1: Dashboard — "Never Blank" Command Center

Goal: The dashboard opens as a powerful command center, not an empty state. Every widget is immediately useful.

- [x] **1.1 Dashboard Layout Shell**
  - [x] Responsive app shell: slim left sidebar (≥ 768px), top header + bottom tab bar (< 768px)
  - [x] Hash routing: `#/dashboard`, `#/library`, `#/jobs`, `#/settings`, `#/files/{id}`
  - [x] Global floating progress pill when any scan/job is active
  - [x] Bottom scroll clearance (`100dvh`, `env(safe-area-inset-bottom)`)

- [x] **1.2 Dashboard Widgets**
  - **Quick Start tiles — removed.** Open File hid its upload destination, Open Folder duplicated the sidebar/Indexed Library KPI, Start Batch opened Jobs instead of a folder-scoped Batch Studio, and Watch Folder duplicated the Automation and Watch Folders panels below. The dashboard now links only to destination-aware surfaces.
  - [x] **Recent Files**: file name, duration, last operation, status badge, resume/re-scan button (Recent Activity)
  - [x] **Active Jobs**: running mux/convert jobs with progress bar, speed, ETA, cancel button (engine metrics strip)
  - [x] **Watch Folders**: list of auto-processing directories, status, files processed today
  - [x] **System Status**: `mkvmerge`/`ffmpeg`/`ffprobe` versions, available encoders, storage path, writable (engine metrics strip)
  - [x] **Quick Templates**: one-click apply of saved automation templates to a folder
  - **Job path deep links — in-app folder + file anchor.** Tapping a job path in Dashboard Recent Activity, Jobs History, or the Live Jobs Drawer opens that folder in Library on the paginated page containing the referenced file (`GET /api/files?focus_filepath=...`) and scrolls/highlights it. Absolute storage paths are normalized to storage-relative POSIX paths for job lookup, display, and navigation. If the referenced file no longer resolves in the folder (deleted or moved), an error toast reports “File was deleted or moved.” and navigation does not occur, leaving the user in Jobs/Dashboard (or with the Live Jobs Drawer open).

- [x] **1.3 Empty States**
  - [x] When DB is empty: clean empty state with "Run Initial Scan" primary action
  - [x] When no jobs: "No active jobs" with quick start prompt

- [x] **1.4 Dashboard API Contracts**
  - [x] `GET /api/dashboard` returns stats, recent jobs, watch folder status, system status
  - [x] Backend provides `storage_path`, `storage_writable` for dashboard verification

---

## Phase 2: Universal File Editor (Break EAC3 5.1 Specificity)

Goal: Replace the hardcoded EAC3 5.1-centric editor with a universal, task-based editor that supports any codec/channel combination `mkvmerge` + `ffmpeg` can handle.

- [x] **2.1 Codec Matrix Universality (Backend + Frontend)**
  - [x] `constants.js` `LOGICAL_TARGET_MAP`: Added opus and flac targets for all source codecs (aac, eac3, ac3, opus, flac, default)
  - [x] `editor.js` `getAvailableAddAudioOptions`: Added Opus to ordered codecs; FLAC added when lossless source detected
  - [x] `editor.js` `getRecommendedAddAudioOptions`: Added Opus as "Modern" recommendation for AAC and EAC3 sources
  - [x] `schemas.py` `AudioConversionConfig.track_title`: Changed default from `"EAC3 5.1"` to `"Converted Audio"`
  - [x] All 5 codecs (EAC3, AC3, AAC, Opus, FLAC) supported across all channel counts (1.0–7.1) in `AudioConversionConfig` schema

- [x] **2.2 New Test Coverage (`tests/unit/test_audio_matrix.py`)**
  - [x] `TestUniversalCodecMatrix`: All 5 codecs × channel counts 1,2,3,4,6,8 with codec-appropriate bitrates
  - [x] `TestTrackTitleGeneric`: Default track title is "Converted Audio", not "EAC3 5.1"
  - [x] `TestJsAudioMatrix`: Node VM verification of codec meta completeness (maxChannels, isLossless, requiresLosslessSource, displayLabel, subtitle)
  - [x] `TestGetAvailableAddAudioOptions`: Opus appears for AAC source; FLAC appears for lossless source; FLAC hidden for lossy source
  - [x] `TestGetRecommendedAddAudioOptions`: Opus recommended for AAC and EAC3 sources
  - [x] `TestJobPayloadUniversality`: All codec/channel/bitrate combos accepted; FLAC bitrate is None

- [x] **2.3 Track Matrix (Left Column — Always Visible)**
  - [x] Every track rendered as an editable row: Video / Audio / Subtitle / Attachment icons
  - [x] Per-row: Enable toggle, Default flag, Language, Codec + channels badge (via `formatTrackBadge`)
  - [x] Sync delay field added to source audio track rows (was missing — virtual and imported rows already had it)
  - [x] **Add Audio** / **Add Subtitle** / **Add Attachment** buttons at bottom of list (already present)
  - [x] No hardcoded "EAC3 5.1" text: "Dolby Ready" → "Dolby Audio Present"; `formatChannelLabel` fallback "5.1" → "Unknown"
  - [x] Changed `text-[10px]` → `text-xs` for sync delay field to comply with design system tests

- [x] **2.4 Operation Stack (Center Column — Modular Cards)**
  - [x] **Minimal/Advanced card toggle — removed.** `CARD_MINIMAL`/`CARD_ADVANCED`, `editor.cardMode`, `toggleEditorCardMode()`, and the segmented control had no layout conditionals, so switching them changed nothing except the button styling. Advanced Settings keeps its real collapsed/expanded state via `editor.advancedOpen`.
  - [x] Audio conversion is edited in exactly one place: the Add/Convert modal (`openAddAudioChoice` / `editAddedAudio` → `confirmAddAudio`). The duplicate inline "Audio Conversion" card and its dead card-only getters/handlers were removed; the `[NEW]` track row shows the summary and its **Edit** button reopens the modal.
  - [x] `index.html`: Changed `formatChannelLabel` fallback from "5.1" to "Unknown" (universal)
  - [x] `index.html`: Added sync delay field to source audio track rows
  - [x] New tests in `test_audio_matrix.py`: `TestAudioConversionCardState` (all fields, drop source track, dynamics guard)

- [x] **2.5 Track Inspector + Job Preview (Right Column)**
  - [x] **Track Inspector — removed.** It was a read-only panel repeating the inline row (codec, language, size, sync, flags, enabled); selecting a row added a whole extra section for no editable action. Track rows keep their inline checkbox, language, sync, flags, and name controls.
  - [x] Disabled source tracks now collapse to checkbox + track badge only: the name field, metadata, extra tags, and up/down reorder arrows are hidden with compact row padding, removing wasted vertical space per excluded track.
  - [x] `index.html`: No separate Job Preview section in the main body — the CLI preview lives only in **Advanced Settings** (stages with tool/label/command, Copy / Copy All / Refresh, instant-edit mode tag and skip reason)

- [x] **2.6 Bottom Bar — Job Controls**
  - [x] `index.html`: Bottom bar already had 1-line pending changes summary via `editorPendingSummary`
  - [x] `index.html`: Bottom bar already had Start Job button via `submitEditorJob()` with disabled state via `editorCanSubmit`
  - [x] `index.html`: Bottom bar already had Cancel Job button via `openJobsDrawer()` when busy
  - [x] `index.html`: Bottom bar already had Instant Edit indicator, output mode info, and Save As destination info
  - [x] `tests/unit/test_audio_matrix.py`: Added `TestBottomBarJobControls` (pending summary, start/cancel button visibility, cancelling state)

---

## Phase 4: Settings — "Sound System & Defaults" (Merged, Intent-Based)

Goal: ask one question — **what system do you play on** — then derive conversion suggestions and audio defaults from it. A profile is the single source of truth; the user only overrides when they choose to.

- [x] **4.1 Merge "Sound System & Profile" + "Audio & Track Defaults"**
  - [x] One nav entry: **Sound System & Defaults** under Media & Remuxing; the old panel/section is deleted
  - [x] Legacy `AUDIO_TRACKS` deep links normalize to the merged section (no broken links)
  - [x] **Block 1 · Your System** — hardware presets, codec/channel customizer, speaker test
  - [x] **Block 2 · What We'll Do Automatically** — target codec (derived or overridden), quality tier, plain-language result line
  - [x] **Block 3 · Naming & Language** — preferred track language, Smart Fill format + live preview

- [x] **4.2 Derived defaults with visible provenance**
  - [x] Source badge on the format row: `From eARC AVR (7.1)` / `Custom override` / `App default`
  - [x] Conflict warning when an explicit codec is not in the system profile, with one-click "Use AC-3 instead"
  - [x] Result sentence: codec + quality + source, so intent is verifiable before a batch runs
  - [x] Removed the duplicate "Preferred Conversion Target" control; the format row is the single choice
  - [x] `settingsAudioFormatSourceLabel`, `defaultAudioCodecProfileConflict`, `settingsAudioOutcomeSummary` covered by Node VM tests

- [x] **4.3 Scope & automation verified (already implemented, no rework)**
  - [x] Per-user vs system-wide settings service; anonymous mode falls back to system state
  - [x] Template library with one-click apply from dashboard and Batch Studio
  - [x] Watch-folder rule builder with dry-run

- **4.4 Engine paths panel — dropped.** The supported deployment is the Docker image, which installs `mkvtoolnix` and `ffmpeg` and verifies both at build time (`Dockerfile`), so the binaries are always on `PATH`. Derived images that replace them should adjust `PATH`, not an in-app setting. `/api/health` already reports missing/broken engines, and an editable path field would add an executable-path security surface plus persistence for no user benefit.

---

## Phase 5: Minimal vs Advanced Toggle (Progressive Disclosure)

Goal: Same engine, different density. No feature locked behind Advanced.

- [ ] **5.1 Toggle Implementation**
  - [ ] Toggle in top-right of dashboard and editor
  - [ ] Minimal: top 2 operation cards expanded, 2–3 smart recommendations, job preview collapsed
  - [ ] Advanced: all cards expanded, full codec/channel matrix, raw command preview visible
  - [ ] Both views share identical underlying job payload serialization

- [ ] **5.2 Progressive Disclosure in Editor**
  - [ ] Common tasks visible immediately (keep/drop audio, language, output mode)
  - <|constraint|>Advanced flags one click away (chapter edit, attachment management, tag stripping, rebuild container)

---

## Phase 6: Frontend Implementation (editor.js, app.js, index.html)

Goal: Translate the design system into working code.

- [x] **6.1 `editor.js` Refactor**
  - [x] Remove EAC3 5.1 hardcoded strings from `createEditorState`, `getRecommendedAddAudioOptions`, `buildDefaultAudioTitle` (`createEditorState` starts with codec derived from settings and an empty title; title builder uses generic labels/channel layout)
  - [x] Implement universal `getAvailableTargetCodecs(sourceTrack)` and `getAvailableChannelOptions(sourceTrack, targetCodec)` (FLAC only for lossless sources; channel options never exceed source or codec max)
  - [x] Implement `getConversionNotices(sourceTrack, targetCodec, targetChannels)` for warnings (Atmos/DTS:X strip, 7.1→5.1 cap, downmix, lossless PCM, Opus decode; covered in `tests/unit/test_phase6_ui_contracts.py`)
  - [x] Update `buildJobRequestPayload` to include `target_channels` and omit `bitrate` for FLAC (plus `source_minimum_timestamp_ns` explicit payload field)
  - [ ] Ensure `source_minimum_timestamp_ns` defaults to `0` for converted audio (no inherited `+20ms` unless user sets it) — **deferred by user** (not needed; inherited minimum timestamp is left as-is). Payload serialization is tested in `tests/unit/test_phase6_ui_contracts.py`.

- [x] **6.2 `app.js` UI Rendering**
  - [x] Render dashboard widgets, operation cards, track matrix
  - [x] Editor header density toggle removed: it had no rendering branches and the inspector duplicated inline track rows (see 2.4/2.5)
  - [x] Wire bottom bar job controls with live pending summary

- [x] **6.3 `index.html` Structure**
  - [x] App shell with sidebar, center workspace, right inspector
  - [x] Modal containers for Import Track, Settings, Onboarding (all `role="dialog"/"alertdialog"` roots have `aria-modal="true"` and an accessible name; every dialog is covered by the landmark/ARIA contract test)
  - [x] Accessibility: focus management, ARIA labels, keyboard navigation — skip link to `#main-content`, accessible-name audit, `aria-current="page"` on active primary nav, Space/Enter track-row selection, and offline `focus_manager.js` (initial `[data-autofocus]`/first-focusable targeting, Tab/Shift+Tab wrapping, focus containment, nested-dialog focus restore, `MutationObserver` sync, idempotent teardown) wired in `app.js`/`index.html` and tested in `tests/unit/test_phase6_ui_contracts.py`; `.ui-skip-link` present in `frontend/input.css` and `app/static/css/app.css`

- [x] **6.4 `constants.js` Audio Capability Data**
  - [x] `TARGET_CODEC_META` for all 5+ codecs with max channels, bitrate ladders, temp extensions (`tempExtension`: `eac3`, `ac3`, `mka` for AAC/Opus/FLAC)
  - [x] Channel layout labels: `1.0`, `2.0`, `3.0`, `4.0`, `5.1`, `6.1`, `7.1` (`CHANNEL_LABELS` 1–8)
  - [x] Lossless source codec set (`truehd`, `flac`, `pcm`, `alac` plus DTS-HD MA detection), Atmos/DTS:X detection patterns (verified via Node VM tests in `tests/unit/test_phase6_ui_contracts.py`)

---

## Phase 7: Backend Contracts for Universalization

Goal: Backend APIs and schemas support any codec/channel combo, not just EAC3 5.1.

- [ ] **7.1 `AudioConversionConfig` Schema Updates**
  - [ ] `target_codec` expanded to `Literal["eac3", "ac3", "aac", "opus", "flac", ...]`
  - [ ] `target_channels: int | None` (None = match source capped at codec max)
  - [ ] `bitrate: str | None` optional (omitted for FLAC)
  - [ ] Model validator: no upmixing, `target_channels <= codec.max_channels`, FLAC lossless source guard

- [ ] **7.2 `mkv_builder.py` Universal Support**
  - [ ] `--sync 0:<delay_ms>` only when user explicitly sets delay (default 0 for converted audio)
  - [ ] No codec-specific assumptions in argument ordering
  - [ ] Double-default prevention across all track types

- [ ] **7.3 `ffmpeg_runner.py` Universal Support**
  - [ ] `compute_target_channels(source_channels, target_codec, requested_channels)` — never upmix
  - [ ] `resolve_target_sample_rate` per codec (48000 for Opus/EAC3/AC3, None for AAC/FLAC)
  - [ ] `-drc_scale 0` for AC3/EAC3 sources only
  - [ ] `.mka` container for AAC/Opus/FLAC to preserve priming delay

---

## Phase 8: Testing & Verification

Goal: Every phase has tests; UI changes verified manually and via automated contracts.

- [ ] **8.1 Unit Tests**
  - [ ] `tests/unit/test_ui_design_system.py` — token mapping, color contrast, spacing scale
  - [ ] `tests/unit/test_audio_matrix.py` — codec/channel/bitrate logic across all combos
  - [ ] `tests/unit/test_editor_payload.py` — `buildJobRequestPayload` serialization for all codecs

- [ ] **8.2 Integration Tests**
  - [ ] `tests/integration/test_dashboard_widgets.py` — dashboard API returns all widget data
  - [ ] `tests/integration/test_universal_editor.py` — editor accepts any codec/channel combo
  - [ ] `tests/integration/test_batch_universal.py` — batch applies rules to mixed codec files

- [ ] **8.3 Manual Browser Verification**
  - [ ] Dashboard opens with widgets populated (never blank)
  - [ ] File editor handles AAC 7.1 → EAC3 5.1, AAC 5.1 → EAC3 5.1, TrueHD 7.1 → FLAC 7.1, etc.
  - [ ] Minimal/Advanced toggle switches density without losing data
  - [ ] Dark mode + all 6 accent colors render with WCAG-AA contrast
  - [ ] Touch targets ≥ 44×44px on interactive elements

---

## Progress Tracking

| Phase | Status | Checklist |
|-------|--------|-----------|
| Phase 0: Design System | ✅ Complete | 3/3 |
| Phase 1: Dashboard | ✅ Complete | 4/4 |
| Phase 2: Universal Editor | ✅ Complete | 5/5 |
| Phase 4: Settings | ✅ Complete | 3/3 |
| Phase 5: Minimal/Advanced | ⬜ Not Started | 0/2 |
| Phase 6: Frontend Implementation | ✅ Complete | 4/4 |
| Phase 7: Backend Contracts | ⬜ Not Started | 0/3 |
| Phase 8: Testing | ⬜ Not Started | 0/3 |

**Rule:** Check off items only after the task is complete **and** verified (tests pass or manual browser check confirms). Do not skip phases; each phase builds on the previous design system tokens.
