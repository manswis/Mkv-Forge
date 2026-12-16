"""Unit tests guarding static HTML tag integrity and critical UI affordances."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

INDEX_HTML_PATH = Path(__file__).resolve(
).parents[2] / "app" / "static" / "index.html"
APP_JS_PATH = Path(__file__).resolve(
).parents[2] / "app" / "static" / "js" / "app.js"

HTML_VOID_TAGS: frozenset[str] = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
        # Self-closing SVG primitives commonly written without explicit end tags
        "circle",
        "line",
        "path",
        "polygon",
        "polyline",
        "rect",
    }
)


class _TagBalanceParser(HTMLParser):
    """Lightweight HTML/SVG tag-stack validator for detecting unclosed/mismatched elements."""

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, int]] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in HTML_VOID_TAGS:
            self.stack.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        return

    def handle_endtag(self, tag: str) -> None:
        if tag in HTML_VOID_TAGS:
            return
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
        else:
            top = self.stack[-1] if self.stack else None
            self.errors.append(
                f"Mismatched closing </{tag}> at line {self.getpos()[0]} (top={top})"
            )


def _read_index_html() -> str:
    return INDEX_HTML_PATH.read_text(encoding="utf-8")


def _normalize_ws(text: str) -> str:
    return " ".join(text.split())


class TestIndexHtmlStructure:
    """Verify DOM tag balance and key navigation/confirmation modal structure."""

    def test_index_html_has_balanced_tags(self) -> None:
        parser = _TagBalanceParser()
        parser.feed(_read_index_html())

        assert parser.errors == [
        ], f"HTML tag mismatches found: {parser.errors[:5]}"
        assert parser.stack == [
        ], f"Unclosed HTML tags remaining: {parser.stack[-5:]}"

    def test_logout_uses_modal_popup_instead_of_inline_sidebar_confirm(self) -> None:
        html = _read_index_html()
        app_js = APP_JS_PATH.read_text(encoding="utf-8")

        # Modal popup with alertdialog semantics exists
        assert 'id="logout-confirm-title"' in html
        assert 'aria-labelledby="logout-confirm-title"' in html
        assert 'x-show="logoutConfirmOpen"' in html
        assert '@keydown.escape.window="closeLogoutConfirm()"' in html

        # Inline sidebar confirmation state has been removed
        assert 'x-show="!logoutConfirmOpen"' not in html

        # Controller helpers exist in app.js
        assert "openLogoutConfirm()" in app_js
        assert "closeLogoutConfirm()" in app_js

    def test_mobile_menu_ends_with_user_profile_and_logout(self) -> None:
        html = _read_index_html()
        menu_start = html.index('aria-label="Navigation and actions"')
        menu_end = html.index("Docked Mobile Live Activity Strip", menu_start)
        menu_block = html[menu_start:menu_end]

        about_pos = menu_block.index("About &amp; Legal Terms")
        user_pos = menu_block.index("currentUserDisplayName")
        logout_pos = menu_block.index('openLogoutConfirm()')

        assert about_pos < user_pos < logout_pos
        assert "overflow-y-auto" in menu_block

    def test_about_section_has_settings_icon_and_dedicated_category(self) -> None:
        html = _read_index_html()
        readme = (INDEX_HTML_PATH.parents[2] /
                  "README.md").read_text(encoding="utf-8")

        assert 'x-show="sec.id === C.SETTINGS_SECTIONS.ABOUT"' in html
        assert "CATEGORY 4: ABOUT & LEGAL TERMS" in html
        normalized_html = _normalize_ws(html)
        assert "7. Trademarks, Non-Affiliation &amp; Codec Licensing Notice" in normalized_html
        assert "Dolby Laboratories Licensing Corporation" in normalized_html
        assert "Dolby Laboratories Licensing Corporation" in readme

    def test_editor_displays_video_and_audio_track_sizes_when_available(self) -> None:
        html = _read_index_html()

        assert (
            "(row.track.type === 'video' || row.track.type === 'audio') && row.track.size_bytes > 0"
            in html
        )
        assert 'x-text="Fmt.formatBytes(row.track.size_bytes)"' in html

    def test_api_keys_card_is_inside_local_auth_panel_and_uses_fmt_formatter(self) -> None:
        html = _read_index_html()

        local_panel_start = html.index('<!-- Local Auth Mode Panel -->')
        api_keys_card_pos = html.index(
            '<!-- API Keys & Integrations -->', local_panel_start)
        disable_card_pos = html.index(
            '<!-- Switch Back to No-Auth Mode -->', local_panel_start)

        # API Keys card is scoped inside Local Auth Mode Panel (hidden in Anonymous mode)
        assert local_panel_start < api_keys_card_pos < disable_card_pos
        assert "F.formatDateTime(" not in html
        assert "Fmt.formatDateTime(k.created_at)" in html
        assert "Fmt.formatDateTime(k.last_used_at)" in html
        assert "Fmt.formatDateTime(createdApiKeyModal.created_at)" in html

    def test_phase14_convert_audio_progressive_disclosure_landmarks(self) -> None:
        html = _read_index_html()
        app_js = APP_JS_PATH.read_text(encoding="utf-8")

        # + Add / Convert dropdown renders source-aware recommendations + Custom conversion
        assert "editorRecommendedAudioOptions" in html
        assert "openCustomAddAudio()" in html

        # Progressive disclosure Convert Audio modal landmarks
        assert "addAudioDraft && editorDraftCodecMeta" in html
        assert "addAudioDraft.advancedOpen = !addAudioDraft.advancedOpen" in html
        assert "editorDraftAdvancedSummary" in html
        assert "editorDraftAvailableCodecs" in html
        assert "editorDraftChannelOptions" in html
        assert "editorDraftBitrateConfig" in html
        assert "editorDraftNotices" in html
        assert "editorDraftBlockStatus" in html
        assert "max-h-[90dvh] overflow-y-auto" in html

        # Controller handlers exist in app.js
        assert "openCustomAddAudio()" in app_js
        assert "onDraftTargetCodecChange(" in app_js
        assert "onDraftChannelsChange(" in app_js

    def test_phase15_three_step_onboarding_and_playback_profile_landmarks(self) -> None:
        html = _read_index_html()
        app_js = APP_JS_PATH.read_text(encoding="utf-8")

        # Playback Profile script loaded before app.js
        assert html.index(
            "/static/js/playback_profile.js") < html.index("/static/js/app.js")

        # 3-Step Apple-style Onboarding Wizard landmarks (uniform shell + direct Step 1 form)
        css_text = (INDEX_HTML_PATH.parent / "css" /
                    "app.css").read_text(encoding="utf-8")
        input_css = (
            INDEX_HTML_PATH.parents[2] / "frontend" / "input.css"
        ).read_text(encoding="utf-8")
        assert "/static/css/app.css?v=0.1.0-p19.14" in html
        assert "/static/js/constants.js?v=0.1.0-p19.29" in html
        assert "/static/js/api.js?v=0.1.0-p19.23" in html
        assert "/static/js/chapters.js?v=0.1.0-p19.2" in html
        assert "/static/js/chapters_controller.js?v=0.1.0-p19.10" in html
        assert "/static/js/split_join_engine.js?v=0.1.0-p19.2" in html
        assert "/static/js/split_join_controller.js?v=0.1.0-p19.5" in html
        assert "/static/js/nav_history.js?v=0.1.0-p19.7" in html
        assert "/static/js/job_lanes.js?v=0.1.0-p19.8" in html
        assert "/static/js/inbox_controller.js?v=0.1.0-p19.4" in html
        assert "/static/js/templates_controller.js?v=0.1.0-p19.3" in html
        assert "/static/js/system_metrics_controller.js?v=0.1.0-p19.2" in html
        assert "/static/js/upload_controller.js?v=0.1.0-p19.6" in html
        assert "/static/js/formatters.js?v=0.1.0-p19.9" in html
        assert "/static/js/playback_profile.js?v=0.1.0-p18.23" in html
        assert "/static/js/editor.js?v=0.1.0-p19.16" in html
        assert "/static/js/app.js?v=0.1.0-p19.34" in html
        assert "/static/js/batch.js?v=0.1.0-p19.15" in html
        assert html.index(
            "/static/js/upload_controller.js") < html.index("/static/js/app.js")
        assert html.index(
            "/static/js/system_metrics_controller.js") < html.index("/static/js/app.js")
        assert html.index(
            "/static/js/inbox_controller.js") < html.index("/static/js/app.js")
        assert html.index(
            "/static/js/templates_controller.js") < html.index("/static/js/app.js")
        assert html.index(
            "/static/js/split_join_engine.js") < html.index("/static/js/split_join_controller.js")
        assert html.index(
            "/static/js/split_join_controller.js") < html.index("/static/js/app.js")
        assert html.index(
            "/static/js/job_lanes.js") < html.index("/static/js/app.js")
        assert html.index(
            "/static/js/chapters.js") < html.index("/static/js/editor.js")
        assert html.index(
            "/static/js/chapters_controller.js") < html.index("/static/js/app.js")
        assert html.index(
            "/static/js/nav_history.js") < html.index("/static/js/app.js")
        assert "/static/js/charts.js?v=0.1.0-p17.7" in html
        assert html.index(
            "/static/js/test_media.js") < html.index("/static/js/app.js")
        assert "testMediaActivePresetId === preset.id" in html

        # Phase 16 Speaker & Audio System Test Generator entrypoints & exact ordering
        # Desktop sidebar: Library -> Audio Test -> Jobs
        lib_nav_idx = html.index("<span>Library</span>")
        audio_test_nav_idx = html.index("<span>Audio Test</span>")
        jobs_nav_idx = html.index("<span>Jobs</span>")
        assert lib_nav_idx < audio_test_nav_idx < jobs_nav_idx

        # Mobile 3-dot menu: Full Re-scan -> Audio Test Generator -> Select
        full_rescan_idx = html.index("<span>Full Re-scan</span>")
        mobile_audio_test_idx = html.index("<span>Audio Test Generator</span>")
        mobile_select_idx = html.index("toggleMobileSelectFromMenu()")
        assert full_rescan_idx < mobile_audio_test_idx < mobile_select_idx

        # Contextual Settings & Library entrypoints + Modal landmark
        assert "Generate Speaker Test File…" in html
        assert 'aria-label="Speaker &amp; Audio System Test Generator"' in html
        assert "submitTestMediaGenerate()" in html
        assert "submitTestMediaGenerate()" in app_js
        assert "onboarding-wizard-shell" in html
        for selector in (
            ".onboarding-wizard-shell",
            ".onboarding-header-row",
            ".onboarding-header-slot",
            ".onboarding-body",
            ".onboarding-step-center",
            ".onboarding-step-inner",
            ".onboarding-footer",
            ".onboarding-chevron-open",
            ".onboarding-step-fwd",
            ".onboarding-step-back",
            "@keyframes onboarding-slide-fwd",
            "@keyframes onboarding-slide-back",
            "scrollbar-gutter",
        ):
            assert selector in input_css, f"Missing {selector} in frontend/input.css (Docker CSS source)"
            assert selector in css_text, f"Missing {selector} in app/static/css/app.css"
        assert "onboarding-header-row" in html
        assert 'x-ref="onboardingBody"' in html
        assert "onboarding-footer" in html
        assert "C.ONBOARDING.STEP_ACCESS" in html
        assert "C.ONBOARDING.STEP_SOUND_SYSTEM" in html
        assert "C.ONBOARDING.STEP_INITIALIZE" in html
        assert "onboardingStepAnimClass" in html
        assert "Create Admin Account" not in html
        assert "onboardingNextFromAccess()" in html
        assert "onboardingContinueAnonymous()" in html
        assert "Continue Without Sign-In" in html
        assert "Re-enter Password" in html
        assert "Start Scanning Library" in html
        assert "Enter Dashboard without scanning" not in html

        # Settings Sound System & Playback Profile section
        assert "C.SETTINGS_SECTIONS.PLAYBACK_PROFILE" in html
        assert "selectSettingsPlaybackPreset(" in html
        assert "toggleSettingsPlaybackCodec(" in html

        # Dashboard generic profile-driven KPI replaces hardcoded AAC 5.1 Only card
        assert "dashboard.stats.playback_profile_configured" in html
        assert "dashboard.stats.needs_conversion" in html
        assert "AAC 5.1 Only" not in html

        # Controller handlers exist
        assert "finishOnboarding(" in app_js
        assert "selectSettingsPlaybackPreset(" in app_js

        # Factory Reset Danger Zone + plain-language alertdialog modal landmarks
        normalized_html = _normalize_ws(html)
        assert "Development Transparency" in normalized_html
        assert "MKV Forge is built with LLM assistance." in normalized_html
        assert "makes no outbound network calls at runtime." in normalized_html
        assert "Danger Zone · Factory Reset" in normalized_html
        assert "openFactoryResetModal()" in html
        assert 'id="factory-reset-title"' in html
        assert 'aria-labelledby="factory-reset-title"' in html
        assert "Your Media Files Are 100% Safe" in normalized_html
        assert "submitFactoryReset()" in html
        assert "submitFactoryReset()" in app_js

        # Phase 18: Sign-In screen closes before createdApiKeyModal & batchModal (never nests modals inside isLoginRequired)
        login_idx = html.index('x-show="isLoginRequired"')
        api_key_modal_idx = html.index('x-show="createdApiKeyModal !== null"')
        batch_modal_idx = html.index('x-show="batchModal !== null"')
        assert login_idx < api_key_modal_idx < batch_modal_idx
        login_to_apikey_slice = html[login_idx:api_key_modal_idx]
        assert "</form>" in login_to_apikey_slice
        assert "openBatchModalForSelection()" in html
        assert "runContextMenuAction('batch_folder')" in html

    def test_media_tap_opens_info_modal_and_context_menu_exposes_info_and_process(self) -> None:
        html = _read_index_html()
        app_js = APP_JS_PATH.read_text(encoding="utf-8")

        # All 3 Library Explorer media surfaces (Grid, Mobile List, Desktop Table) open Info Modal on tap
        assert '@click="onFileTileClick(file)"' in html
        assert '@click="openFileInfoModal(file)"' in html
        assert "toggleFileSelection(file.id) : openEditor(file)" not in html
        assert '@click="openEditor(file)"' not in html
        assert "this.openFileInfoModal(file);" in app_js

        # Hybrid Touch + Desktop Grid Selection landmarks (Toolbar Select/Done + 400ms Long-Press + pointer-events fix)
        input_css = (
            INDEX_HTML_PATH.parents[2] / "frontend" / "input.css").read_text(encoding="utf-8")
        css_text = (INDEX_HTML_PATH.parent / "css" /
                    "app.css").read_text(encoding="utf-8")
        assert ".ui-touch-tile" in input_css
        assert "-webkit-touch-callout: none;" in input_css
        assert ".ui-job-badge" in input_css and ".ui-job-badge" in css_text
        assert ".ui-table-actions-col" in input_css and ".ui-table-actions-col" in css_text
        assert html.count("ui-job-badge font-mono transition") == 3
        assert "ui-table-actions-col pl-2 pr-3.5 py-2.5 text-right" in html
        assert 'w-[56px] px-3 py-2.5 text-right' not in html
        assert "ui-touch-tile select-none" in html
        assert "startFileLongPress(file, $event)" in html
        assert "moveFileLongPress($event)" in html
        assert "endFileLongPress()" in html
        assert "handleFileCardContextMenu(file, $event)" in html
        assert "opacity-0 pointer-events-none group-hover:opacity-100 group-hover:pointer-events-auto focus-within:opacity-100 focus-within:pointer-events-auto" in html
        assert "x-text=\"mobileSelectMode ? 'Done' : 'Select'\"" in html

        # Info modal footer retains Open in Editor button
        assert "Open in Editor →" in html
        assert "openEditor(target)" in html

        # File context menu 3-group Finder/HIG ordering:
        # Group 1 (Open & Read): Process -> Chapters -> Info -> Download
        # Group 2 (Organize & Maintain): Rename -> Move -> Copy -> Refresh
        # Group 3 (Destructive): Delete
        menu_start = html.index('aria-label="Item actions"')
        menu_end = html.index(
            "<!-- File Info / Full Media Metadata Modal", menu_start)
        file_menu_slice = html[menu_start:menu_end]
        process_pos = file_menu_slice.index("runContextMenuAction('process')")
        chapters_pos = file_menu_slice.index(
            "runContextMenuAction('chapters')")
        info_pos = file_menu_slice.index("runContextMenuAction('info')")
        download_pos = file_menu_slice.index(
            "runContextMenuAction('download')")
        rename_pos = file_menu_slice.index("runContextMenuAction('rename')")
        move_pos = file_menu_slice.index("runContextMenuAction('move')")
        copy_pos = file_menu_slice.index("runContextMenuAction('copy')")
        rescan_pos = file_menu_slice.index("runContextMenuAction('rescan')")
        delete_pos = file_menu_slice.index("runContextMenuAction('delete')")
        assert (
            process_pos
            < chapters_pos
            < info_pos
            < download_pos
            < rename_pos
            < move_pos
            < copy_pos
            < rescan_pos
            < delete_pos
        )
        assert "runContextMenuAction('duplicate')" not in file_menu_slice
        assert "<span>Copy…</span>" in file_menu_slice
        assert file_menu_slice.count('class="ui-menu-divider"') == 2
        assert "<span>Process</span>" in file_menu_slice
        assert "<span>Chapters</span>" in file_menu_slice
        assert "<span>Info</span>" in file_menu_slice
        assert "<span>Download</span>" in file_menu_slice
        assert 'if (action === "process")' in app_js
        assert 'if (action === "chapters")' in app_js
        assert 'if (action === "download")' in app_js

    def test_batch_studio_user_templates_retag_dropdown_and_selectable_chips(self) -> None:
        html = _read_index_html()
        constants_js = (INDEX_HTML_PATH.parent / "js" /
                        "constants.js").read_text(encoding="utf-8")

        # User-owned templates only + pre-checked Update Template on Queue checkbox + non-overlapping responsive bar
        tpl_bar_start = html.index("User Templates Bar")
        tpl_bar_end = html.index("Compact 3-Tab Rules Panel", tpl_bar_start)
        tpl_bar_html = html[tpl_bar_start:tpl_bar_end]
        assert "flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between" in tpl_bar_html
        assert "ui-select select-dark min-w-0 flex-1 text-xs" in tpl_bar_html
        assert "min-w-[200px]" not in tpl_bar_html
        assert "No template (Custom rules)" in html
        assert "batchModal.updateTemplateOnQueue" in html
        assert "isBatchTemplateDirty" in html
        assert "(Starter)" not in html

        # Retag primary audio uses explicit language dropdown (disabled when checkbox unchecked) & inline diff badge
        assert 'id="batch-retag-lang-select"' in html
        assert ':disabled="!batchModal.rule.track_filter.retag_und_audio_to_preferred"' in html
        assert "batchRetagLanguageOptions" in html
        assert "onBatchRetagLanguageChange()" in html
        assert "Keep untagged (und)" in constants_js
        assert "chip.diff_from && chip.diff_to" in html
        assert "line-through text-[var(--color-status-err)]" in html
        assert "text-[var(--color-status-ok)]" in html

        # Compact 3-Tab Rules Panel (Audio | Metadata & Subs | Output & Rename) + Save As + Inline Rename
        tab_panel_start = html.index('aria-label="Batch rule categories"')
        tab_strip_end = html.index(
            "<!-- Tab 1: Smart Audio Conversion -->", tab_panel_start)
        tab_strip_html = html[tab_panel_start:tab_strip_end]
        assert "flex-nowrap" in tab_strip_html
        assert "overflow-x-auto" in tab_strip_html
        assert "overscroll-x-contain" in tab_strip_html
        assert "no-scrollbar" in tab_strip_html
        assert "touch-pan-x" in tab_strip_html
        assert "min-w-0" in tab_strip_html
        assert "flex-wrap" not in tab_strip_html
        assert tab_strip_html.count("shrink-0 whitespace-nowrap") == 3
        assert "selectBatchTab(C.BATCH.TAB_AUDIO, $el)" in tab_strip_html
        assert "selectBatchTab(C.BATCH.TAB_METADATA, $el)" in tab_strip_html
        assert "selectBatchTab(C.BATCH.TAB_OUTPUT, $el)" in tab_strip_html

        preview_start = html.index(
            "Live Per-File Dry-Run Preview Matrix", tab_panel_start)
        tab_panel_html = html[tab_panel_start:preview_start]
        assert tab_panel_html.count(">Subtitles:</label>") == 1
        assert "C.BATCH.TAB_AUDIO" in tab_panel_html
        assert "C.BATCH.TAB_METADATA" in tab_panel_html
        assert "C.BATCH.TAB_OUTPUT" in tab_panel_html
        assert "Smart Fill clean track names on all kept tracks" in tab_panel_html
        assert "Strip all attachments (fonts, covers)" in tab_panel_html
        assert tab_panel_html.index("Smart Fill clean track names on all kept tracks") < tab_panel_html.index(
            "Strip all attachments (fonts, covers)"
        )
        assert 'x-model="batchModal.rule.container.strip_attachments"' in tab_panel_html
        assert "onBatchRuleChange(C.BATCH.OVERRIDE_STRIP_ATTACHMENTS)" in tab_panel_html
        assert 'id="batch-audio-apply-to"' in tab_panel_html
        assert 'id="batch-output-mode-select"' in tab_panel_html
        assert 'id="batch-rename-pattern-input"' in tab_panel_html
        assert "openBatchDestinationFolderPicker()" in tab_panel_html
        assert "insertBatchRenameToken(tok.token)" in tab_panel_html
        assert "batchAudioApplyToOptions" in tab_panel_html
        assert "onBatchTargetCodecChange()" in tab_panel_html
        assert "Lossless sources only (TrueHD, DTS-HD, PCM)" in tab_panel_html
        assert "Convert When Source Track Is" not in html
        assert "Skip conversion if episode already has Dolby" not in html

        # Folder Picker renders at z-[60] (strictly above z-50 batchModal)
        fp_idx = html.index('x-show="folderPickerOpen && folderTree"')
        assert "z-[60]" in html[fp_idx: fp_idx + 180]

        # Selectable per-file chips + inline rename + collision guard in Dry-Run Preview
        assert "toggleBatchFileChip(item.file_id, chip)" in html
        assert "resetBatchFileOverrides(item.file_id)" in html
        assert "startInlineBatchRename(item)" in html
        assert "commitInlineBatchRename(item.file_id)" in html
        assert "item.is_renamed ? 'line-through text-[var(--color-status-err)]' : 'text-ink-primary'" in html
        assert "batchHasCollisions" in html
        assert ':aria-pressed="chip.selected ? \'true\' : \'false\'"' in html
        preview_html = html[preview_start:]
        assert "C.BATCH.CHIP_CAT_VIDEO" in preview_html
        assert "C.BATCH.CHIP_CAT_AUDIO" in preview_html
        assert preview_html.index("C.BATCH.CHIP_CAT_VIDEO") < preview_html.index(
            "C.BATCH.CHIP_CAT_AUDIO")
        assert "C.BATCH.CHIP_CAT_SUBTITLE" in preview_html
        assert "C.BATCH.CHIP_CAT_TAG" in preview_html

        # Multi-select bar uses industry-standard Select All / Deselect All terminology and groups Clear next to Select All (away from Delete)
        assert "allPageFilesSelected ? 'Deselect All' : 'Select All'" in html
        assert "Unselect page" not in html
        assert "Select page" not in html
        ms_start = html.index("Multi-Select Bulk Action Bar")
        ms_end = html.index("<!-- Library Error -->", ms_start)
        ms_html = html[ms_start:ms_end]
        assert ms_html.index("toggleSelectAllPage()") < ms_html.index("clearSelection()") < ms_html.index(
            "openBatchModalForSelection()") < ms_html.index("openDeleteSelectedFilesModal()")
        assert "sm:hidden" in ms_html
        assert "sm:inline" in ms_html
        assert "bulkActionsMenuOpen" in ms_html
        assert "openCopyFilesModal(selectedFileIds)" in ms_html

        # Clickable job folder path appears across all 3 history surfaces (Dashboard, Jobs Page, Live Jobs Drawer)
        assert html.count('openJobFolder(') == 3
        # title + aria-label + x-text x 3 surfaces
        assert html.count('Fmt.resolveJobFolder(') == 9

    def test_no_duplicate_static_js_script_tags_and_dynamic_language_selects(self) -> None:
        import re

        html = _read_index_html()
        scripts = re.findall(r'src="(/static/js/[^"?]+)(?:\?[^"]*)?"', html)
        assert len(scripts) == len(set(scripts)), (
            f"Duplicate JS script tags found in index.html: {scripts}"
        )

        # Every track/modal/settings language dropdown preserves arbitrary ISO 639-2/B & BCP-47 codes
        assert "Ed.getStandardLanguageOptionsFor(row.track.language, row.track.original_language)" in html
        assert "Ed.getRegionalLanguageOptions()" in html
        assert "Ed.getLanguageOptionsFor(userSettings.preferred_language)" in html
        assert "Ed.getStandardLanguageOptionsFor(addAudioDraft.language)" in html
        assert "Ed.getStandardLanguageOptionsFor(importTrackModal.language)" in html
        assert "x-for=\"lang in C.EDITOR.LANGUAGE_OPTIONS\"" not in html

    def test_phase_c5_chapters_sheet_entry_points_and_serial_frame_guardrails(self) -> None:
        html = _read_index_html()
        app_js = APP_JS_PATH.read_text(encoding="utf-8")
        ch_ctrl_js = (
            INDEX_HTML_PATH.parent / "js" / "chapters_controller.js"
        ).read_text(encoding="utf-8")

        # 1. All 3 entry points exist
        assert "openChaptersModal()" in html
        assert "openEditor(target, { openChapters: true })" in html
        assert "runContextMenuAction('chapters')" in html
        assert "openEditor(file, { openChapters = false } = {})" in app_js

        # 2. Editor Section 1 Chapters row is always visible (single source of truth; no duplicate in Advanced)
        assert "Ed.setStripChapters(editor, !$event.target.checked)" in html
        assert "Deep Container Stripping" not in html
        assert "+ Add Chapters" in html
        assert "Will Clear" in html

        # 3. Unified Chapters Sheet landmarks
        assert 'id="chapters-modal-title"' in html
        assert 'x-show="chaptersModal !== null"' in html
        assert "chaptersModal.hasComplexChapters" in html
        assert "chaptersModal.conflictMessage" in html
        assert 'aria-label="Movie timeline scrubber"' in html
        assert "onChapterScrubberClick($event)" in html
        assert "Not added yet" in html
        assert "+ Add Chapter" in html
        assert "C.CHAPTERS.NUDGE_STEPS_SEC" in html
        assert "C.CHAPTERS.QUICK_NAME_CHIPS" in html
        assert "toggleChapterRailPreviews()" in html
        assert "Show Previews" in html
        assert "Hide Previews" in html
        assert "toggleChapterRowPreview(row._key)" in html
        assert "End of movie" in html
        assert "C.SCENE_PICKER.SCAN_DENSITY_PRESETS" in html
        assert "Compact · 12" in html
        assert "Balanced · 24" in html
        assert "Detailed · 40" in html
        assert "stopScanScenesGrid()" in html
        assert "parseAndApplyPastedChapters('replace')" in html
        assert "renumberChapters()" in html
        assert "applyShiftAllChapters()" in html
        assert "exportChaptersFile('txt')" in html
        assert "exportChaptersFile('xml')" in html
        assert "resetChaptersToOriginal()" in html
        assert "clearAllChapters()" in html
        assert "undoChapterEdit()" in html
        assert "commitChaptersModal()" in html

        # 4. Strict Guardrail: AbortController + URL.revokeObjectURL + ZERO parallel /frame <img> tags
        assert "new AbortController()" in ch_ctrl_js
        assert "revokeObjectURL" in ch_ctrl_js
        assert "/api/files/" not in html or "/frame" not in html
        assert 'buildSceneFrameUrl' not in html
        # Material Design inline SVG visibility icon instead of raw eye emoji
        assert "👁" not in html
        assert "M12 4.5C7 4.5 2.73 7.61 1 12" in html
        # In-frame loading spinner overlays, centered nudge bars with center divider, and live scrubber time readout
        assert 'x-show="frame.loading"' in html
        assert 'x-show="chaptersModal.expandedFrameLoading"' in html
        assert "flex flex-wrap items-center justify-center gap-1.5" in html
        assert "Math.floor(C.CHAPTERS.NUDGE_STEPS_SEC.length / 2)" in html
        assert "chaptersModal.draftPeek ? chaptersModal.draftPeek.timeText : ''" in html
        # Mutually-exclusive chapter toolbar toggles (never allow multiple toolbar panels active simultaneously)
        assert '@click="toggleChapterQuickSkip()"' in html
        assert '@click="toggleChapterShiftBar()"' in html
        assert "chaptersModal.quickSkipOpen = !chaptersModal.quickSkipOpen" not in html
        # Done button disabled until chapters modified; Cancel always active; Instant Edit pill & CTA have no unicode flash icon
        assert ':disabled="!chaptersModalHasChanges()"' in html
        assert "⚡ Apply Instant Edit" not in html
        assert "⚡ Instant Edit" not in html
        assert "'Apply Instant Edit'" in html
        assert "Instant Edit (&lt;1s · no rewrite)" in html
        # Zero Unicode pictographic emoji icons anywhere in index.html (use offline Material inline SVGs instead)
        for bad_icon in ("⚡", "📋", "🎬", "🖼", "👁", "✎"):
            assert bad_icon not in html, f"Unexpected Unicode icon {bad_icon!r} found in index.html"

    def test_single_file_editor_popup_shell_parity_and_z_index_stacking(self) -> None:
        """Single File Editor matches Batch Studio popup shell (max-w-4xl, z-40) with safe child stacking."""
        html = INDEX_HTML_PATH.read_text(encoding="utf-8")

        ed_start = html.index("<!-- SCREEN 3: FILE EDITOR")
        ed_end = html.index("<!-- SCREEN 4: JOBS PAGE", ed_start)
        ed_block = html[ed_start:ed_end]

        # 1. Popup shell parity with Batch Studio (dialog, z-40, ui-sheet, max-h-[92dvh], max-w-4xl, blurred backdrop)
        assert 'role="dialog"' in ed_block
        assert 'aria-modal="true"' in ed_block
        assert 'aria-label="File Editor"' in ed_block
        assert "fixed inset-0 z-40 flex items-end justify-center p-0 sm:items-center sm:p-4" in ed_block
        assert "bg-black/75 backdrop-blur-xs" in ed_block
        assert "ui-sheet relative z-10 flex max-h-[92dvh] w-full max-w-4xl flex-col overflow-hidden" in ed_block
        assert "<!-- Sticky Bottom Action Bar (File Editor Only)" in ed_block

        # 2. Unsaved-changes guard wired to backdrop and single top-right Close (✕) button (no redundant Back link) + z-[55] confirm alertdialog
        assert "@click=\"requestCloseEditor('backdrop')\"" in ed_block
        assert "@click=\"requestCloseEditor('button')\"" in ed_block
        assert 'aria-label="Close File Editor"' in ed_block
        assert ':title="editorBackLabel"' in ed_block
        assert 'x-text="editorBackLabel"' not in ed_block
        assert 'x-show="editorDiscardConfirmOpen"' in html
        discard_idx = html.index('x-show="editorDiscardConfirmOpen"')
        discard_block = html[discard_idx : discard_idx + 2600]
        assert "z-[55]" in discard_block
        assert 'role="alertdialog"' in discard_block
        assert "cancelDiscardEditorChanges()" in discard_block
        assert "confirmDiscardEditorChanges()" in discard_block

        # 3. Library stays visible behind blurred backdrop and locks internal scroll while any modal is active
        assert 'x-show="showLibraryViewport"' in html
        assert ":class=\"hasActiveModalOverlay ? 'overflow-hidden' : 'overflow-y-auto'\"" in html

        # 4. Child modals stack strictly above z-40 Single File Editor (z-50 / z-[55] / z-[60])
        for marker, expected_z in (
            ('x-show="addAudioModalOpen && addAudioDraft"', "z-50"),
            ('x-show="importTrackModal !== null"', "z-50"),
            ('x-show="chaptersModal !== null"', "z-50"),
            ('x-show="jobsDrawerOpen"', "z-50"),
            ('x-show="folderPickerOpen && folderTree"', "z-[60]"),
        ):
            idx = html.index(marker)
            assert expected_z in html[idx : idx + 220], f"Expected {expected_z} on {marker}"

    def test_embedded_attachment_preview_uses_component_method_not_unexposed_api_global(
        self,
    ) -> None:
        """Alpine templates must never call unexposed `Api.*` directly; existing image previews use `attachmentPreviewUrl(att)`."""
        html = _read_index_html()
        app_js = APP_JS_PATH.read_text(encoding="utf-8")

        assert "Api." not in html, "Unexposed `Api.` reference found in index.html Alpine template"
        assert '<template x-if="Ed.isImageAttachmentMeta(att) && !editorIsMp4">' in html
        assert ':src="attachmentPreviewUrl(att)"' in html
        assert '<template x-if="Ed.isImageAttachmentMeta(att) && !Ed.isMp4File(infoModal.data)">' in html
        assert ':src="attachmentPreviewUrl(att, infoModal.data)"' in html
        assert '@error="previewFailed = true"' in html
        assert "attachmentPreviewUrl(att, targetFile = null)" in app_js

    def test_chapter_text_import_drawer_landmarks_and_empty_disable_guards(self) -> None:
        """Chapter Text / Import drawer uses source-aware CTAs, textarea ref, and empty-text disable guards."""
        html = _read_index_html()

        assert "<span>Text / Import</span>" in html
        assert "<span>Paste / Upload</span>" not in html
        assert 'x-ref="chapterPasteTextarea"' in html
        assert '@input="onChapterPasteInput()"' in html
        assert '@click="copyChapterPasteText()"' in html
        assert '@click="clearChapterPasteText()"' in html
        assert '@click="resetChapterPasteToCurrent()"' in html
        assert 'x-show="chapterPasteShowsAppendAndReplace()"' in html
        assert ':disabled="chaptersModal.pasteBusy || !chapterPasteHasText()"' in html
        assert "Apply Changes" in html
        assert "Import Chapters" in html

    def test_split_and_join_sheets_landmarks_and_guardrails(self) -> None:
        """Split / Trim and Join / Append modals obey z-index layering, separate By Size UI, and strict compatibility UI."""
        html = _read_index_html()

        # Entry points: context menu, bulk selection menu, File Info footer
        assert "runContextMenuAction('split')" in html
        assert "openSplitModal(singleSelectedFile)" in html
        assert "openJoinModal(selectedFileIds)" in html
        assert "openSplitModal(target)" in html

        # Stacking above Editor (z-50) and proper ARIA dialog semantics
        for marker in ('x-show="splitModal !== null"', 'x-show="joinModal !== null"'):
            idx = html.index(marker)
            snippet = html[idx : idx + 240]
            assert "z-50" in snippet
            assert 'role="dialog"' in snippet

        # Guardrail #1: Completely separate By Size mode UI vs Timeline Cuts mode UI
        assert 'x-show="splitModal.mode === C.SPLIT_JOIN.MODE_TIMELINE"' in html
        assert 'x-show="splitModal.mode === C.SPLIT_JOIN.MODE_SIZE"' in html
        assert "switchSplitToSizeMode()" in html
        assert "switchSplitToTimelineMode()" in html
        assert "onSplitTimelineClick($event)" in html
        assert '@click.stop="onSplitScissorTap(cutMs)"' in html
        assert "toggleSplitScanScenes()" in html
        assert "applySplitAllChapters()" in html
        assert "submitSplitJob()" in html

        # Guardrail #3: Strict Join compatibility banner + blocking CTA
        assert "joinModal.preview.status === C.SPLIT_JOIN.COMPAT_INCOMPATIBLE" in html
        assert "Incompatible streams — cannot append losslessly" in html
        assert "joinModal.preview.output_rel_filepath" in html
        assert ':disabled="!joinCanSubmit()"' in html
        assert "submitJoinJob()" in html
        assert "copySplitCliCommand()" in html
        assert "copyJoinCliCommand()" in html

        # UX upgrades + app-styled delete confirmation modal
        assert "openSplitModal(editorFile)" in html
        assert "handleSplitKeydown($event)" in html
        assert "onSplitTimelineMove($event)" in html
        assert "clearAllSplitCuts()" in html
        assert "splitSizeExceedsFile()" in html
        assert "splitSubmitLabel()" in html
        assert "autoRenameSplitCollisions()" in html
        assert "autoRenameJoinCollision()" in html
        assert "sortJoinPartsNatural()" in html
        assert "reverseJoinParts()" in html
        assert "onJoinPartDrop(pi, $event)" in html
        assert "joinPartHasError(pi)" in html
        assert "joinPartPreviewInfo(part.id)" in html
        confirm_idx = html.index('x-show="splitJoinConfirmModal !== null"')
        confirm_snippet = html[confirm_idx : confirm_idx + 280]
        assert 'role="alertdialog"' in confirm_snippet
        assert "z-[60]" in confirm_snippet

    def test_phase19_inbox_rules_ui_landmarks(self) -> None:
        html = _read_index_html()
        app_js = APP_JS_PATH.read_text(encoding="utf-8")

        # 3 Approved UI Touchpoints:
        # 1. Settings -> Automation
        assert "C.SETTINGS_SECTIONS.AUTOMATION" in html
        assert ">Watch-Folder Auto-Processing</h2>" in html
        assert "<span>New Rule</span>" in html
        assert "No rules configured yet" in html
        assert "New Inbox Rule" not in html
        assert "No inbox rules configured yet" not in html
        assert "Automation (Inbox Rules)" not in (INDEX_HTML_PATH.parent / "js" / "constants.js").read_text(encoding="utf-8")
        assert "openInboxRuleEditor(null)" in html
        assert "toggleInboxRuleEnabled(rule)" in html
        assert "openInboxRuleDryRun(rule)" in html
        assert "openInboxRuleRunsModal(rule)" in html
        assert "requestDeleteInboxRule(rule)" in html

        # 2. Folder Context Menu
        assert "runContextMenuAction('inbox_rule')" in html

        # 3. Library Folder Header pill
        assert "inboxActiveFolderRule()" in html

        # All 4 Inbox Modals with proper z-index layering & ARIA semantics
        for marker in (
            'x-show="inboxRuleModal"',
            'x-show="inboxDryRunModal"',
            'x-show="inboxRunsModal"',
        ):
            idx = html.index(marker)
            snippet = html[idx : idx + 240]
            assert "z-[55]" in snippet
            assert 'role="dialog"' in snippet

        del_idx = html.index('x-show="inboxDeleteModal"')
        del_snippet = html[del_idx : del_idx + 260]
        assert 'role="alertdialog"' in del_snippet
        assert "z-[60]" in del_snippet

        # Guardrail #4 surfaced clearly in UI & app.js folder picker
        assert "storage root" in html.lower()
        assert 'folderPickerPurpose === "inbox_folder"' in app_js
        assert 'folderPickerPurpose === "inbox_dest"' in app_js
        assert 'folderPickerPurpose === "template_dest"' in app_js
        assert "...InboxCtrl.createMethods()" in app_js
        assert "...TemplatesCtrl.createMethods()" in app_js

        # Phase 19b: Standalone Settings -> Templates (under Media & Remuxing) + stacked modal & per-rule output overrides
        assert "C.SETTINGS_SECTIONS.TEMPLATES" in html
        assert ">Processing Templates</h2>" in html
        assert "openNewTemplateFromInboxRule()" in html
        assert "editSelectedTemplateFromInboxRule()" in html
        assert "inboxRuleModal.outputModeOverride" in html
        assert "Use template default" in html
        assert "Save to folder" in html
        assert "Replace in place" in html
        assert "Keep both (.remux.mkv)" in html
        assert "inboxRuleEffectiveSummary(" in html

        tpl_idx = html.index('x-show="templateModal"')
        tpl_snippet = html[tpl_idx : tpl_idx + 240]
        assert "z-[58]" in tpl_snippet
        assert 'role="dialog"' in tpl_snippet

        tpl_del_idx = html.index('x-show="templateDeleteModal"')
        tpl_del_snippet = html[tpl_del_idx : tpl_del_idx + 260]
        assert "z-[60]" in tpl_del_snippet
        assert 'role="alertdialog"' in tpl_del_snippet

        constants_js = (INDEX_HTML_PATH.parent / "js" / "constants.js").read_text(encoding="utf-8")
        assert constants_js.index('"inbox_rule_modal"') < constants_js.index('"template_modal"')
        assert constants_js.index('"template_modal"') < constants_js.index('"template_delete_modal"')
        assert constants_js.index('"template_delete_modal"') < constants_js.index('"folder_picker"')

        # Schema contract guard: templateModal MUST bind canonical BatchRuleSpec nested fields
        tpl_modal_html = html[tpl_idx : tpl_del_idx]
        for expected_binding in (
            "templateModal.rule.audio.enabled",
            "templateModal.rule.audio.target_codec",
            "templateModal.rule.audio.match_condition",
            "templateModal.rule.audio.bitrate",
            "templateModal.rule.container.title_action",
            "templateModal.rule.container.strip_global_tags",
            "templateModal.rule.container.strip_track_tags",
            "templateModal.rule.container.strip_attachments",
            "templateModal.rule.container.strip_chapters",
            "templateModal.rule.container.clear_track_names",
            "templateModal.rule.container.smart_fill_track_names",
            "templateModal.rule.container.rebuild_container",
            "templateAudioSupportsDolbySkip()",
        ):
            assert expected_binding in tpl_modal_html
        for forbidden_binding in (
            "templateModal.rule.audio_convert",
            "templateModal.rule.clear_container_title",
            "templateModal.rule.strip_global_tags",
            "templateModal.rule.strip_track_tags",
        ):
            assert forbidden_binding not in tpl_modal_html

        # Phase 19c UX upgrades: Effective Output strip, Source Audio, Live Preview, Cross-links, Folder missing, Quick actions
        assert "inboxRuleDraftEffectiveSummary()" in html
        assert "openAutomationSettingsSection()" in html
        assert "openTemplatesSettingsSection()" in html
        assert "templateUsageTooltip(" in html
        assert "Folder missing" in html
        assert "executeInboxRuleRunNow(rule.id)" in html
        assert "executeInboxRuleRunNow(inboxRunsModal.rule.id)" in html
        assert "toggleInboxRuleEnabled(inboxRunsModal.rule)" in html
        assert "templateModal.rule.audio.source_language_mode" in tpl_modal_html
        assert "templateModal.rule.audio.custom_source_language" in tpl_modal_html
        assert "templateSummaryChips({ rule: templateModal.rule })" in tpl_modal_html

        # Hybrid Engine Status Strip (Dashboard) + Live Engine Pills (Jobs) — Option 2 3-segment bars
        assert "...SystemMetricsCtrl.createMethods()" in app_js
        assert "metricsCpuBars().appWidthPct" in html
        assert "metricsCpuBars().otherWidthPct" in html
        assert "metricsCpuBars().showSeam" in html
        assert "metricsCpuOtherBarClass()" in html
        assert "metricsRamBars().appWidthPct" in html
        assert "metricsRamBars().otherWidthPct" in html
        assert "metricsRamBars().showSeam" in html
        assert "metricsRamOtherBarClass()" in html
        assert "metricsEnginePillLabel(eng)" in html
        assert "metricsScratchLabel()" in html
        assert "Other host" in html
        assert "min-width: 3px;" in html
        assert "Engine Active" in html
        assert "Engine Idle" in html
        assert "dash-eng-" in html
        assert "jobs-eng-" in html

    def test_phase19_library_upload_ui_landmarks(self) -> None:
        html = _read_index_html()
        app_js = APP_JS_PATH.read_text(encoding="utf-8")
        constants_js = (INDEX_HTML_PATH.parent / "js" / "constants.js").read_text(encoding="utf-8")

        # Controller spread & nav history layer registration
        assert "...UploadCtrl.createMethods()" in app_js
        assert 'folderPickerPurpose === "upload_dest"' in app_js
        assert 'action === "upload_folder"' in app_js
        assert 'UPLOAD_DRAWER: "upload_drawer"' in constants_js
        assert "L.UPLOAD_DRAWER" in app_js

        # Hidden native file + recursive folder pickers
        assert 'id="library-upload-file-input"' in html
        assert 'id="library-upload-folder-input"' in html
        assert "webkitdirectory" in html

        # Docked Sidebar Upload Card + Mobile Slim Upload Banner
        assert "showUploadActivityWidget()" in html
        assert "openUploadDrawer()" in html
        assert "Open Upload Drawer →" in html

        # Full-area & per-folder-tile drag-and-drop handlers
        assert "onLibraryDragEnter($event)" in html
        assert "onLibraryDrop($event)" in html
        assert "onFolderTileDragEnter($event, sub.path)" in html
        assert "onFolderTileDragOver($event, sub.path)" in html
        assert "onFolderTileDragLeave($event, sub.path)" in html
        assert "onFolderTileDrop($event, sub.path)" in html
        assert "uploadDropFolder === sub.path" in html

        # Folder context menu Upload Here action
        assert "runContextMenuAction('upload_folder')" in html
        assert "Upload Here…" in html

        # Slide-Over Upload Drawer accessibility, policy selector, interrupted recovery, automation notice
        drawer_idx = html.index('x-show="uploadDrawerOpen"')
        drawer_snippet = html[drawer_idx : drawer_idx + 240]
        assert "z-50" in drawer_snippet
        assert 'role="dialog"' in drawer_snippet
        assert 'aria-label="Upload Manager Drawer"' in drawer_snippet
        assert 'id="upload-conflict-policy"' in html
        assert "Interrupted Uploads" in html
        assert "Uploading on Another Device" in html
        assert "remoteActiveUploads()" in html
        assert "interruptedUploads()" in html
        assert "Read-only · active elsewhere" not in html
        assert "ui-switch" not in html
        assert "discardPendingMediaUpload(sess.session_id)" in html
        assert "uploadAutomationRuleForFolder(" in html

        # Guardrail: Read-only remote active upload section must NEVER expose Resume or Discard controls
        rem_start = html.index("<!-- Active Uploads on Another Tab / Device")
        rem_end = html.index("<!-- Interrupted Uploads Recovery Section", rem_start)
        rem_block = html[rem_start:rem_end]
        assert "openUploadFilePicker" not in rem_block
        assert "discardPendingMediaUpload" not in rem_block
        assert ">Resume<" not in rem_block

        # Uploads & Transfers Settings section under General & Display
        assert "C.SETTINGS_SECTIONS.UPLOADS_TRANSFERS" in html
        assert ">Uploads &amp; Transfers</h2>" in html
        assert "UPLOAD_CONCURRENCY_OPTIONS" in html
        assert "UPLOAD_CHUNK_SIZE_OPTIONS_MB" in html
        assert 'id="settings-upload-conflict-policy"' in html
        assert "upload_auto_open_drawer" in html
        assert "upload_keep_screen_awake" in html
        assert "isPlainHttpUploadWarningVisible()" in html
