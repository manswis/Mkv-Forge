"""Phase 6 frontend contracts: accessibility shell, focus trap manager, and universal audio helpers."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
JS_DIR = ROOT_DIR / "app" / "static" / "js"
HTML_PATH = ROOT_DIR / "app" / "static" / "index.html"
INPUT_CSS_PATH = ROOT_DIR / "frontend" / "input.css"
COMPILED_CSS_PATH = ROOT_DIR / "app" / "static" / "css" / "app.css"


def _paths() -> str:
    return json.dumps(
        {
            "jsDir": str(JS_DIR),
            "focusManager": str(JS_DIR / "focus_manager.js"),
        }
    )


def _run_node_json(script: str) -> dict:
    proc = subprocess.run(
        ["node", "-e", script.replace("__PATHS__", _paths())],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, (
        f"Node failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    )
    return json.loads(proc.stdout.strip())


class TestPhase6AccessibleAppShell:
    """Verify skip link, landmarks, ARIA navigation state, dialog semantics, and modal focus script order."""

    def test_skip_link_is_first_focusable_inside_app_shell_and_targets_main(self) -> None:
        html = HTML_PATH.read_text(encoding="utf-8")
        sidebar_idx = html.index("<!-- Desktop Sidebar")
        skip_idx = html.index('class="ui-skip-link"')
        main_idx = html.index('<main id="main-content" tabindex="-1"')
        assert skip_idx < sidebar_idx
        assert 'href="#main-content"' in html
        assert '@click="skipToMain($event)"' in html
        assert "Skip to main content" in html
        assert main_idx > skip_idx

        # Skip-link styling exists in both editable source and compiled stylesheet.
        input_css = INPUT_CSS_PATH.read_text(encoding="utf-8")
        compiled_css = COMPILED_CSS_PATH.read_text(encoding="utf-8")
        for css in (input_css, compiled_css):
            assert ".ui-skip-link" in css
            assert ".ui-skip-link:focus" in css or ".ui-skip-link:focus," in css

    def test_primary_navigation_marks_active_route_and_editor_has_no_duplicate_density_toggle(
        self,
    ) -> None:
        html = HTML_PATH.read_text(encoding="utf-8")
        assert html.count(
            ':aria-current="route === C.ROUTES.JOBS ? \'page\' : \'false\'"'
        ) >= 2
        assert html.count(
            ':aria-current="(route === C.ROUTES.LIBRARY || route === C.ROUTES.EDITOR) ? \'page\' : \'false\'"'
        ) >= 2
        assert (
            ':aria-current="route === C.ROUTES.DASHBOARD ? \'page\' : \'false\'"'
            in html
        )
        # The Minimal/Advanced segmented control never changed layout and the
        # read-only Track Inspector duplicated the inline track rows. Both were
        # removed instead of leaving dead progressive-disclosure surfaces.
        assert "Editor card density" not in html
        assert "toggleEditorCardMode" not in html
        assert "Track Inspector" not in html
        assert "selectTrack(" not in html
        # Disabled tracks collapse to their summary line instead of keeping a
        # disabled metadata body in the layout. Unchecked rows shrink to the
        # checkbox + track badge, hide reorder arrows, and use compact padding.
        assert (
            'x-show="row.track.enabled &amp;&amp; !row.isDroppedByAudioFix" class="relative"'
            in html
            or 'x-show="row.track.enabled && !row.isDroppedByAudioFix" class="relative"'
            in html
        )
        assert "'py-2 opacity-50' : 'py-3.5'" in html
        assert (
            'x-show="row.track.enabled && !row.isDroppedByAudioFix && row.track.forced_track"'
            in html
        )
        move_up_idx = html.index('aria-label="Move track up"')
        assert (
            'x-show="row.track.enabled && !row.isDroppedByAudioFix"'
            in html[move_up_idx - 400 : move_up_idx]
        )

    def test_focus_manager_loads_locally_before_app_and_alpine(self) -> None:
        html = HTML_PATH.read_text(encoding="utf-8")
        focus_idx = html.index("/static/js/focus_manager.js")
        app_idx = html.index("/static/js/app.js")
        alpine_idx = html.index("/static/js/alpine.min.js")
        assert focus_idx < app_idx < alpine_idx
        assert '<script defer src="/static/js/focus_manager.js' in html

        focus_js = (JS_DIR / "focus_manager.js").read_text(encoding="utf-8")
        assert re.search(r"https?://", focus_js) is None
        app_js = (JS_DIR / "app.js").read_text(encoding="utf-8")
        assert "MKVForgeFocusManager" in app_js
        assert "FocusManager.install({ document, window })" in app_js
        assert "skipToMain(event)" in app_js

    def test_every_dialog_is_modal_and_has_an_accessible_name(self) -> None:
        html = HTML_PATH.read_text(encoding="utf-8")
        dialog_tags = re.findall(
            r'<[a-zA-Z][^>]*\brole="(?:dialog|alertdialog)"[^>]*>',
            html,
            re.S,
        )
        assert len(dialog_tags) >= 25
        for tag in dialog_tags:
            normalized = " ".join(tag.split())
            assert 'aria-modal="true"' in normalized, normalized[:180]
            assert (
                "aria-label=" in normalized or "aria-labelledby=" in normalized
            ), normalized[:180]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
class TestPhase6FocusManagerBehavior:
    """Exercise the injectable focus trap against a minimal fake DOM in Node."""

    def test_focus_trap_autofocus_tab_wrap_nested_restore_fallback_and_teardown(self) -> None:
        script = """
        const fs = require("fs");
        const vm = require("vm");
        const paths = __PATHS__;
        const ctx = { console, window: null, globalThis: null };
        ctx.window = ctx;
        ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(
          fs.readFileSync(paths.focusManager, "utf8"),
          ctx,
          { filename: "focus_manager.js" }
        );
        const FM = ctx.MKVForgeFocusManager;

        let focusLog = [];
        const doc = {
          activeElement: null,
          body: null,
          documentElement: null,
          _listeners: {},
          addEventListener(type, fn) {
            if (!this._listeners[type]) this._listeners[type] = [];
            if (this._listeners[type].indexOf(fn) === -1) this._listeners[type].push(fn);
          },
          removeEventListener(type, fn) {
            const list = this._listeners[type] || [];
            const idx = list.indexOf(fn);
            if (idx >= 0) list.splice(idx, 1);
          },
          emit(type, event) {
            (this._listeners[type] || []).slice().forEach((fn) => fn(event));
          },
          querySelectorAll(selector) {
            return queryAllDescendants(this.body, selector);
          },
        };

        function matchesPart(el, part) {
          if (!el || el.nodeType !== 1) return false;
          const s = String(part || "").trim();
          const tagMatch = s.match(/^([a-zA-Z][a-zA-Z0-9-]*)/);
          if (tagMatch && el.tagName !== tagMatch[1].toUpperCase()) return false;
          if (s.indexOf(":not([disabled])") !== -1 && el.hasAttribute("disabled")) {
            return false;
          }
          const attrRe = /\\[([a-zA-Z0-9_-]+)(?:="([^"]*)")?\\]/g;
          let m;
          while ((m = attrRe.exec(s))) {
            const idx = m.index;
            if (s.slice(Math.max(0, idx - 5), idx) === ":not(") continue;
            if (!el.hasAttribute(m[1])) return false;
            if (m[2] !== undefined && el.getAttribute(m[1]) !== m[2]) return false;
          }
          return true;
        }

        function matchesAny(el, selector) {
          return String(selector || "")
            .split(",")
            .some((part) => matchesPart(el, part));
        }

        function queryAllDescendants(root, selector) {
          const out = [];
          if (!root) return out;
          const visit = (node) => {
            (node.children || []).forEach((child) => {
              if (matchesAny(child, selector)) out.push(child);
              visit(child);
            });
          };
          visit(root);
          return out;
        }

        function makeEl(tag, attrs, children) {
          const el = {
            nodeType: 1,
            tagName: tag.toUpperCase(),
            attrs: {},
            style: {},
            parentElement: null,
            children: [],
            isConnected: true,
            disabled: false,
            getAttribute(name) {
              return Object.prototype.hasOwnProperty.call(this.attrs, name)
                ? this.attrs[name]
                : null;
            },
            setAttribute(name, value) {
              this.attrs[name] = String(value);
            },
            hasAttribute(name) {
              return Object.prototype.hasOwnProperty.call(this.attrs, name);
            },
            focus() {
              if (this.disabled || !this.isConnected) return;
              doc.activeElement = this;
              focusLog.push(this.attrs["data-name"] || this.tagName);
            },
            contains(other) {
              let node = other;
              while (node) {
                if (node === this) return true;
                node = node.parentElement;
              }
              return false;
            },
            querySelectorAll(selector) {
              return queryAllDescendants(this, selector);
            },
            appendChild(child) {
              child.parentElement = this;
              this.children.push(child);
              return child;
            },
          };
          Object.keys(attrs || {}).forEach((key) => {
            if (key === "disabled") {
              el.disabled = true;
              el.attrs[key] = "";
            } else {
              el.attrs[key] = String(attrs[key]);
            }
          });
          (children || []).forEach((child) => el.appendChild(child));
          return el;
        }

        const main = makeEl("main", { "data-name": "main" });
        const trigger = makeEl("button", { "data-name": "trigger" });
        const disabledBtn = makeEl("button", { disabled: "", "data-name": "disabled" });
        const hiddenWrap = makeEl("div", { hidden: "" });
        hiddenWrap.appendChild(makeEl("button", { "data-name": "hidden" }));
        const second = makeEl("button", { "data-name": "second" });
        const auto = makeEl("button", { "data-autofocus": "", "data-name": "auto" });
        const negative = makeEl("button", { tabindex: "-1", "data-name": "negative" });
        const dialogA = makeEl(
          "div",
          { role: "dialog", "aria-modal": "true", "data-name": "dialogA" },
          [second, auto, disabledBtn, negative, hiddenWrap]
        );
        dialogA.style.display = "none";

        const bFirst = makeEl("button", { "data-name": "b-first" });
        const bSecond = makeEl("button", { "data-name": "b-second" });
        const dialogB = makeEl(
          "div",
          { role: "dialog", "aria-modal": "true", "data-name": "dialogB" },
          [bFirst, bSecond]
        );
        dialogB.style.display = "none";

        const heading = makeEl("h2", { "data-name": "heading" });
        const dialogC = makeEl(
          "div",
          { role: "alertdialog", "aria-modal": "true", "data-name": "dialogC" },
          [heading]
        );
        dialogC.style.display = "none";

        doc.body = makeEl("body", {});
        doc.documentElement = doc.body;
        [main, trigger, dialogA, dialogB, dialogC].forEach((node) => {
          doc.body.appendChild(node);
        });

        let observerCallback = null;
        let observeTarget = null;
        let observerDisconnected = false;
        function FakeMutationObserver(cb) {
          observerCallback = cb;
          this.observe = (target) => {
            observeTarget = target;
          };
          this.disconnect = () => {
            observerDisconnected = true;
          };
        }

        function activeName() {
          return doc.activeElement ? doc.activeElement.getAttribute("data-name") : null;
        }
        function dispatchTab(shiftKey) {
          const ev = {
            key: "Tab",
            shiftKey: Boolean(shiftKey),
            prevented: 0,
            preventDefault() {
              this.prevented += 1;
            },
          };
          doc.emit("keydown", ev);
          return ev;
        }

        const pure = {
          wrapForward: FM.getNextTabIndex(["a", "b", "c"], "c", false),
          wrapBackward: FM.getNextTabIndex(["a", "b", "c"], "a", true),
          outsideForward: FM.getNextTabIndex(["a", "b"], null, false),
          outsideBackward: FM.getNextTabIndex(["a", "b"], null, true),
          empty: FM.getNextTabIndex([], null, false),
        };

        const manager = FM.createFocusManager({
          document: doc,
          MutationObserver: FakeMutationObserver,
        });
        trigger.focus();
        focusLog = [];
        manager.start();
        const started = manager.isStarted();
        const initialStackLength = manager.getStack().length;
        const observerAttached = typeof observerCallback === "function";
        const observedBody = observeTarget === doc.body;
        const activeAfterStart = activeName();

        // Primary dialog opens: data-autofocus wins, disabled/hidden/tabindex=-1 items are skipped.
        dialogA.style.display = "";
        manager.sync();
        const stackAfterOpenA = manager.getStack().map((e) => e.dialog.getAttribute("data-name"));
        const activeAfterOpenA = activeName();
        const tabForward = dispatchTab(false);
        const activeAfterForward = activeName();
        const tabBackward = dispatchTab(true);
        const activeAfterBackward = activeName();

        // Focus escaping outside the modal is pulled back to the dialog's initial target.
        trigger.focus();
        doc.emit("focusin", { target: trigger });
        const activeAfterFocusInEscape = activeName();

        // Nested dialog captures and restores focus to the inner control that opened it.
        second.focus();
        dialogB.style.display = "";
        manager.sync();
        const stackAfterOpenB = manager.getStack().map((e) => e.dialog.getAttribute("data-name"));
        const activeAfterOpenB = activeName();
        const tabFromBFirst = dispatchTab(false);
        const activeAfterBFirstTab = activeName();
        const tabFromBSecond = dispatchTab(false);
        const activeAfterBSecondTab = activeName();
        dialogB.style.display = "none";
        manager.sync();
        const stackAfterCloseB = manager.getStack().map((e) => e.dialog.getAttribute("data-name"));
        const activeAfterCloseB = activeName();

        dialogA.style.display = "none";
        manager.sync();
        const stackAfterCloseA = manager.getStack().length;
        const activeAfterCloseA = activeName();

        // Dialog with no focusable controls receives tabindex=-1 and traps Tab on itself.
        dialogC.style.display = "";
        manager.sync();
        const stackAfterOpenC = manager.getStack().map((e) => e.dialog.getAttribute("data-name"));
        const fallbackTabindex = dialogC.getAttribute("tabindex");
        const activeAfterOpenC = activeName();
        const tabInEmptyDialog = dispatchTab(false);
        const activeAfterEmptyTab = activeName();
        dialogC.style.display = "none";
        manager.sync();
        const activeAfterCloseC = activeName();

        manager.stop();
        const startedAfterStop = manager.isStarted();
        const remainingListeners = Object.keys(doc._listeners).reduce(
          (sum, key) => sum + doc._listeners[key].length,
          0
        );
        dialogA.style.display = "";
        trigger.focus();
        const stoppedTab = dispatchTab(false);
        const activeAfterStoppedTab = activeName();

        console.log(JSON.stringify({
          pure,
          started,
          initialStackLength,
          observerAttached,
          observedBody,
          activeAfterStart,
          stackAfterOpenA,
          activeAfterOpenA,
          tabForwardPrevented: tabForward.prevented,
          activeAfterForward,
          tabBackwardPrevented: tabBackward.prevented,
          activeAfterBackward,
          activeAfterFocusInEscape,
          stackAfterOpenB,
          activeAfterOpenB,
          tabFromBFirstPrevented: tabFromBFirst.prevented,
          activeAfterBFirstTab,
          tabFromBSecondPrevented: tabFromBSecond.prevented,
          activeAfterBSecondTab,
          stackAfterCloseB,
          activeAfterCloseB,
          stackAfterCloseA,
          activeAfterCloseA,
          stackAfterOpenC,
          fallbackTabindex,
          activeAfterOpenC,
          tabInEmptyDialogPrevented: tabInEmptyDialog.prevented,
          activeAfterEmptyTab,
          activeAfterCloseC,
          startedAfterStop,
          remainingListeners,
          observerDisconnected,
          stoppedTabPrevented: stoppedTab.prevented,
          activeAfterStoppedTab,
          focusLogSample: focusLog.slice(0, 8),
        }));
        """
        out = _run_node_json(script)

        assert out["pure"] == {
            "wrapForward": 0,
            "wrapBackward": 2,
            "outsideForward": 0,
            "outsideBackward": 1,
            "empty": -1,
        }
        assert out["started"] is True
        assert out["initialStackLength"] == 0
        assert out["observerAttached"] is True
        assert out["observedBody"] is True
        assert out["activeAfterStart"] == "trigger"

        assert out["stackAfterOpenA"] == ["dialogA"]
        assert out["activeAfterOpenA"] == "auto"
        assert out["tabForwardPrevented"] == 1
        assert out["activeAfterForward"] == "second"
        assert out["tabBackwardPrevented"] == 1
        assert out["activeAfterBackward"] == "auto"
        assert out["activeAfterFocusInEscape"] == "auto"

        assert out["stackAfterOpenB"] == ["dialogA", "dialogB"]
        assert out["activeAfterOpenB"] == "b-first"
        assert out["tabFromBFirstPrevented"] == 1
        assert out["activeAfterBFirstTab"] == "b-second"
        assert out["tabFromBSecondPrevented"] == 1
        assert out["activeAfterBSecondTab"] == "b-first"
        assert out["stackAfterCloseB"] == ["dialogA"]
        assert out["activeAfterCloseB"] == "second"

        assert out["stackAfterCloseA"] == 0
        assert out["activeAfterCloseA"] == "trigger"

        assert out["stackAfterOpenC"] == ["dialogC"]
        assert out["fallbackTabindex"] == "-1"
        assert out["activeAfterOpenC"] == "dialogC"
        assert out["tabInEmptyDialogPrevented"] == 1
        assert out["activeAfterEmptyTab"] == "dialogC"
        assert out["activeAfterCloseC"] == "trigger"

        assert out["startedAfterStop"] is False
        assert out["remainingListeners"] == 0
        assert out["observerDisconnected"] is True
        assert out["stoppedTabPrevented"] == 0
        assert out["activeAfterStoppedTab"] == "trigger"

    def test_app_skip_to_main_focuses_main_target_and_sets_tabindex_once(self) -> None:
        script = """
        const fs = require("fs");
        const vm = require("vm");
        const paths = __PATHS__;
        const target = {
          attrs: {},
          setCount: 0,
          focused: 0,
          hasAttribute(name) {
            return Object.prototype.hasOwnProperty.call(this.attrs, name);
          },
          setAttribute(name, value) {
            this.attrs[name] = String(value);
            this.setCount += 1;
          },
          focus() {
            this.focused += 1;
          },
        };
        const ctx = {
          console,
          setTimeout,
          clearTimeout,
          setInterval: () => 1,
          clearInterval: () => {},
          URL,
          URLSearchParams,
          AbortController,
          EventSource: function () {
            this.addEventListener = () => {};
            this.close = () => {};
          },
          localStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
          location: { hash: "#/library", origin: "http://localhost" },
          history: { replaceState: () => {} },
          document: {
            visibilityState: "visible",
            readyState: "loading",
            addEventListener: () => {},
            getElementById: (id) => (id === "main-content" ? target : null),
          },
          addEventListener: () => {},
          innerWidth: 1440,
          innerHeight: 900,
          fetch: async () => ({ ok: true, status: 200, json: async () => ({}) }),
        };
        ctx.window = ctx;
        ctx.globalThis = ctx;
        vm.createContext(ctx);
        for (const f of [
          "constants.js",
          "formatters.js",
          "api.js",
          "folder_tree.js",
          "editor.js",
          "toast_stack.js",
          "focus_manager.js",
          "app.js",
        ]) {
          vm.runInContext(
            fs.readFileSync(paths.jsDir + "/" + f, "utf8"),
            ctx,
            { filename: f }
          );
        }
        const app = ctx.mkvForgeApp();
        let prevented = 0;
        let events = 0;
        app.skipToMain({ preventDefault() { prevented += 1; events += 1; } });
        app.skipToMain({ preventDefault() { prevented += 1; events += 1; } });
        const tabindex = target.attrs.tabindex;
        const missingTargetSafe = (() => {
          ctx.document.getElementById = () => null;
          try {
            app.skipToMain({ preventDefault() { prevented += 1; } });
            return true;
          } catch (_err) {
            return false;
          }
        })();
        console.log(JSON.stringify({
          prevented,
          events,
          focused: target.focused,
          setCount: target.setCount,
          tabindex,
          missingTargetSafe,
        }));
        """
        out = _run_node_json(script)
        assert out == {
            "prevented": 3,
            "events": 2,
            "focused": 2,
            "setCount": 1,
            "tabindex": "-1",
            "missingTargetSafe": True,
        }


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
class TestPhase6EditorAudioCapabilities:
    """Verify universal editor helpers cover codec/channel/notice/title/payload behavior."""

    def test_codec_capability_matrix_channel_options_and_conversion_notices(self) -> None:
        script = """
        const fs = require("fs");
        const vm = require("vm");
        const paths = __PATHS__;
        const ctx = { window: null, globalThis: null };
        ctx.window = ctx;
        ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(
          fs.readFileSync(paths.jsDir + "/constants.js", "utf8"),
          ctx,
          { filename: "constants.js" }
        );
        vm.runInContext(
          fs.readFileSync(paths.jsDir + "/editor.js", "utf8"),
          ctx,
          { filename: "editor.js" }
        );
        const C = ctx.MKVForgeConstants;
        const Ed = ctx.MKVForgeEditor;
        const meta = {};
        C.EDITOR.ALL_TARGET_CODECS.forEach((codec) => {
          const m = Ed.getCodecMeta(codec);
          meta[codec] = {
            maxChannels: m.maxChannels,
            isLossless: m.isLossless,
            requiresLosslessSource: m.requiresLosslessSource,
            tempExtension: m.tempExtension,
            defaultBitrate: m.defaultBitrate,
            bitrates: Array.from(m.bitrates || []),
          };
        });
        const losslessChecks = {
          truehd: Ed.isLosslessAudioTrack({ type: "audio", codec: "TrueHD", codec_id: "A_TRUEHD" }),
          dtshdma: Ed.isLosslessAudioTrack({ type: "audio", codec: "DTS-HD MA", codec_id: "A_DTS" }),
          dtshdhra: Ed.isLosslessAudioTrack({ type: "audio", codec: "DTS-HD High Resolution", codec_id: "A_DTS" }),
          dts: Ed.isLosslessAudioTrack({ type: "audio", codec: "DTS", codec_id: "A_DTS" }),
          aac: Ed.isLosslessAudioTrack({ type: "audio", codec: "AAC", codec_id: "A_AAC" }),
          flac: Ed.isLosslessAudioTrack({ type: "audio", codec: "FLAC", codec_id: "A_FLAC" }),
          pcm: Ed.isLosslessAudioTrack({ type: "audio", codec: "PCM", codec_id: "A_PCM/INT/LIT" }),
          alac: Ed.isLosslessAudioTrack({ type: "audio", codec: "ALAC", codec_id: "A_ALAC" }),
          video: Ed.isLosslessAudioTrack({ type: "video", codec: "FLAC" }),
        };
        const objectAudioChecks = {
          atmosName: Ed.hasObjectAudioMetadata({ type: "audio", codec: "E-AC-3", track_name: "English Atmos" }),
          atmosCodec: Ed.hasObjectAudioMetadata({ type: "audio", codec: "TrueHD Atmos" }),
          joc: Ed.hasObjectAudioMetadata({ type: "audio", codec: "E-AC-3", track_name: "JOC" }),
          dtsx: Ed.hasObjectAudioMetadata({ type: "audio", codec: "DTS", track_name: "DTS:X" }),
          dtsxSlug: Ed.hasObjectAudioMetadata({ type: "audio", codec: "DTS-X" }),
          plain: Ed.hasObjectAudioMetadata({ type: "audio", codec: "AC-3", track_name: "English" }),
          videoAtmos: Ed.hasObjectAudioMetadata({ type: "video", codec: "Atmos" }),
        };
        const lossyTrack = {
          type: "audio",
          id: 1,
          codec: "AAC",
          codec_id: "A_AAC",
          audio_channels: 6,
          language: "eng",
          default_track: true,
        };
        const truehdTrack = {
          type: "audio",
          id: 1,
          codec: "TrueHD",
          codec_id: "A_TRUEHD",
          audio_channels: 8,
          language: "eng",
          track_name: "TrueHD Atmos",
          default_track: true,
        };
        const outputs = {
          codecs: {
            lossy: Ed.getAvailableTargetCodecs(lossyTrack).map((m) => m.codec),
            lossless: Ed.getAvailableTargetCodecs(truehdTrack).map((m) => m.codec),
            nullTrack: Ed.getAvailableTargetCodecs(null).map((m) => m.codec),
          },
          channelLabels: C.EDITOR.CHANNEL_LABELS,
          losslessSourceCodecs: Array.from(C.EDITOR.LOSSLESS_SOURCE_CODECS),
          channels: {
            eightToEac3: Ed.getAvailableChannelOptions({ audio_channels: 8 }, "eac3"),
            twoToAac: Ed.getAvailableChannelOptions({ audio_channels: 2 }, "aac"),
            sixToAac: Ed.getAvailableChannelOptions({ audio_channels: 6 }, "aac"),
            missingToEac3: Ed.getAvailableChannelOptions({ audio_channels: null }, "eac3"),
          },
          notices: {
            atmosCap: Ed.getConversionNotices(
              { type: "audio", codec: "E-AC-3", track_name: "Dolby Atmos", audio_channels: 8 },
              "eac3",
              null
            ),
            losslessCap: Ed.getConversionNotices(truehdTrack, "eac3", null),
            downmix: Ed.getConversionNotices(
              { type: "audio", codec: "AAC", audio_channels: 8 },
              "aac",
              2
            ),
            flac: Ed.getConversionNotices(
              { type: "audio", codec: "TrueHD", codec_id: "A_TRUEHD", audio_channels: 8 },
              "flac",
              8
            ),
            opus: Ed.getConversionNotices(
              { type: "audio", codec: "AAC", audio_channels: 6 },
              "opus",
              null
            ),
            plain: Ed.getConversionNotices(
              { type: "audio", codec: "AC-3", audio_channels: 2 },
              "aac",
              null
            ),
          },
          titles: {
            eac3Cap: Ed.buildDefaultAudioTitle("eng", "eac3", 8, "640k", "detailed"),
            aac71: Ed.buildDefaultAudioTitle("eng", "aac", 8, "640k", "detailed"),
            flac71: Ed.buildDefaultAudioTitle("eng", "flac", 8, "640k", "detailed"),
            aac20Compact: Ed.buildDefaultAudioTitle("eng", "aac", 2, "256k", "compact"),
            opus20LangCodec: Ed.buildDefaultAudioTitle("und", "opus", 2, "192k", "lang_codec"),
          },
        };
        console.log(JSON.stringify({
          meta,
          losslessChecks,
          objectAudioChecks,
          outputs,
        }));
        """
        out = _run_node_json(script)

        meta = out["meta"]
        assert set(meta) == {"eac3", "ac3", "aac", "opus", "flac"}
        assert meta["eac3"]["maxChannels"] == 6
        assert meta["ac3"]["maxChannels"] == 6
        assert meta["aac"]["maxChannels"] == 8
        assert meta["opus"]["maxChannels"] == 8
        assert meta["flac"]["maxChannels"] == 8
        assert meta["flac"]["isLossless"] is True
        assert meta["flac"]["requiresLosslessSource"] is True
        assert meta["flac"]["defaultBitrate"] is None
        assert meta["flac"]["bitrates"] == []
        assert meta["eac3"]["tempExtension"] == "eac3"
        assert meta["ac3"]["tempExtension"] == "ac3"
        assert meta["aac"]["tempExtension"] == "mka"
        assert meta["opus"]["tempExtension"] == "mka"
        assert meta["flac"]["tempExtension"] == "mka"
        for codec in ("eac3", "ac3", "aac", "opus"):
            assert meta[codec]["bitrates"], codec

        assert out["losslessChecks"] == {
            "truehd": True,
            "dtshdma": True,
            "dtshdhra": False,
            "dts": False,
            "aac": False,
            "flac": True,
            "pcm": True,
            "alac": True,
            "video": False,
        }
        assert out["objectAudioChecks"] == {
            "atmosName": True,
            "atmosCodec": True,
            "joc": True,
            "dtsx": True,
            "dtsxSlug": True,
            "plain": False,
            "videoAtmos": False,
        }

        outputs = out["outputs"]
        assert outputs["codecs"] == {
            "lossy": ["eac3", "ac3", "aac", "opus"],
            "lossless": ["eac3", "ac3", "aac", "opus", "flac"],
            "nullTrack": ["eac3", "ac3", "aac", "opus"],
        }
        assert outputs["channelLabels"] == {
            "1": "1.0",
            "2": "2.0",
            "3": "3.0",
            "4": "4.0",
            "5": "5.0",
            "6": "5.1",
            "7": "6.1",
            "8": "7.1",
        }
        assert outputs["losslessSourceCodecs"] == ["truehd", "flac", "pcm", "alac"]

        eight_to_eac3 = outputs["channels"]["eightToEac3"]
        assert [opt["value"] for opt in eight_to_eac3] == [None, 2, 1]
        assert [opt["resolvedChannels"] for opt in eight_to_eac3] == [6, 2, 1]
        assert eight_to_eac3[0]["label"] == "5.1 (Max)"
        assert eight_to_eac3[0]["isMatch"] is False
        assert all(opt["resolvedChannels"] <= 8 for opt in eight_to_eac3)

        two_to_aac = outputs["channels"]["twoToAac"]
        assert [opt["value"] for opt in two_to_aac] == [None, 1]
        assert [opt["resolvedChannels"] for opt in two_to_aac] == [2, 1]
        assert two_to_aac[0]["label"] == "Match (2.0)"
        assert two_to_aac[0]["isMatch"] is True
        # Never offer upmix targets above the source channel count.
        assert all(opt["resolvedChannels"] <= 2 for opt in two_to_aac)

        six_to_aac = outputs["channels"]["sixToAac"]
        assert [opt["resolvedChannels"] for opt in six_to_aac] == [6, 2, 1]
        assert six_to_aac[0]["label"] == "Match (5.1)"

        missing = outputs["channels"]["missingToEac3"]
        assert len(missing) == 1
        assert missing[0]["value"] is None
        assert missing[0]["resolvedChannels"] == 6
        assert missing[0]["label"] == "Match Source (max 5.1)"
        assert missing[0]["isMatch"] is True

        notices = outputs["notices"]
        assert [n["severity"] for n in notices["atmosCap"]] == ["warning", "warning"]
        assert "Dolby Atmos / DTS:X" in notices["atmosCap"][0]["message"]
        assert "7.1 → 5.1" in notices["atmosCap"][1]["message"]
        assert "Opus or AAC" in notices["atmosCap"][1]["message"]

        assert len(notices["losslessCap"]) == 2
        assert "FLAC (lossless), Opus, or AAC" in notices["losslessCap"][1]["message"]

        assert len(notices["downmix"]) == 1
        assert notices["downmix"][0]["severity"] == "info"
        assert "Downmixing 7.1 → 2.0 Stereo" in notices["downmix"][0]["message"]

        assert len(notices["flac"]) == 1
        assert notices["flac"][0]["severity"] == "success"
        assert "Lossless 7.1 PCM conversion" in notices["flac"][0]["message"]

        assert len(notices["opus"]) == 1
        assert notices["opus"][0]["severity"] == "info"
        assert "Opus 5.1 is decoded to LPCM" in notices["opus"][0]["message"]
        assert notices["plain"] == []

        titles = outputs["titles"]
        assert titles["eac3Cap"] == "EAC3 5.1 • 640k • eng • muxed"
        assert titles["aac71"] == "AAC 7.1 • 640k • eng • muxed"
        assert titles["flac71"] == "FLAC 7.1 • eng • muxed"
        assert titles["aac20Compact"] == "AAC 2.0"
        assert titles["opus20LangCodec"] == "Opus 2.0"

    def test_editor_state_defaults_and_payload_serialization_are_universal(self) -> None:
        script = """
        const fs = require("fs");
        const vm = require("vm");
        const paths = __PATHS__;
        const ctx = { window: null, globalThis: null };
        ctx.window = ctx;
        ctx.globalThis = ctx;
        vm.createContext(ctx);
        vm.runInContext(
          fs.readFileSync(paths.jsDir + "/constants.js", "utf8"),
          ctx,
          { filename: "constants.js" }
        );
        vm.runInContext(
          fs.readFileSync(paths.jsDir + "/editor.js", "utf8"),
          ctx,
          { filename: "editor.js" }
        );
        const Ed = ctx.MKVForgeEditor;

        function makeFile(filename, audioTrack) {
          return {
            id: 7,
            filepath: "movies/" + filename,
            filename,
            folder: "/movies",
            tracks: [
              {
                id: 0,
                type: "video",
                codec: "HEVC",
                language: "und",
                track_name: "",
                default_track: true,
                forced_track: false,
                pixel_dimensions: "1920x1080",
                minimum_timestamp_ns: 0,
                sync_delay_ms: 0,
              },
              audioTrack,
            ],
          };
        }

        const aacTrack = {
          id: 1,
          type: "audio",
          codec: "AAC",
          codec_id: "A_AAC",
          language: "eng",
          track_name: "English",
          default_track: true,
          forced_track: false,
          audio_channels: 6,
          audio_index: 0,
          minimum_timestamp_ns: 0,
          sync_delay_ms: 0,
        };
        const truehdTrack = {
          id: 1,
          type: "audio",
          codec: "TrueHD",
          codec_id: "A_TRUEHD",
          language: "eng",
          track_name: "TrueHD Atmos",
          default_track: true,
          forced_track: false,
          audio_channels: 8,
          audio_index: 0,
          minimum_timestamp_ns: 0,
          sync_delay_ms: 0,
        };
        const aacFile = makeFile("aac51.mkv", aacTrack);
        const truehdFile = makeFile("truehd71.mkv", truehdTrack);

        const defaultState = Ed.createEditorState(aacFile);
        const aacPrefState = Ed.createEditorState(aacFile, {
          default_audio_codec: "aac",
          default_audio_quality: "balanced",
          preferred_language: "hin",
        });
        const flacState = Ed.createEditorState(truehdFile, {
          default_audio_codec: "flac",
          default_audio_quality: "high",
        });
        const flacPrefInitial = {
          codec: flacState.audioFix.targetCodec,
          bitrate: flacState.audioFix.bitrate,
        };
        flacState.audioFix = {
          enabled: true,
          sourceTrackId: 1,
          targetCodec: "flac",
          targetChannels: 8,
          bitrate: "640k",
          audioDynamics: "night_mode",
          language: "eng",
          trackTitle: "TrueHD Lossless",
          titleManuallyEdited: true,
          setAsDefault: true,
          dropSourceTrack: false,
        };
        flacState.audioFix.trackTitle = Ed.buildDefaultAudioTitle(
          "eng",
          "flac",
          8,
          "640k",
          "detailed",
          flacState.audioFix.audioDynamics
        );
        const flacPayload = Ed.buildJobRequestPayload(flacState, truehdFile);

        const cappedState = Ed.createEditorState(truehdFile, {
          default_audio_codec: "eac3",
        });
        cappedState.audioFix = {
          enabled: true,
          sourceTrackId: 1,
          targetCodec: "eac3",
          targetChannels: 8,
          bitrate: "640k",
          audioDynamics: "night_mode",
          language: "eng",
          trackTitle: "TrueHD AC3",
          titleManuallyEdited: true,
          setAsDefault: true,
          dropSourceTrack: true,
        };
        const cappedPayload = Ed.buildJobRequestPayload(cappedState, truehdFile);

        const matchState = Ed.createEditorState(aacFile, {
          default_audio_codec: "aac",
        });
        matchState.audioFix = {
          enabled: true,
          sourceTrackId: 1,
          targetCodec: "aac",
          targetChannels: null,
          bitrate: "384k",
          language: "eng",
          trackTitle: "AAC Match",
          titleManuallyEdited: true,
          setAsDefault: true,
          dropSourceTrack: false,
        };
        const matchPayload = Ed.buildJobRequestPayload(matchState, aacFile);

        const disabledPayload = Ed.buildJobRequestPayload(
          Ed.createEditorState(aacFile),
          aacFile
        );

        console.log(JSON.stringify({
          defaultState: {
            codec: defaultState.audioFix.targetCodec,
            trackTitle: defaultState.audioFix.trackTitle,
            hasEac3Title: JSON.stringify(defaultState).indexOf("EAC3 5.1") !== -1,
            hasTargetChannels: Object.prototype.hasOwnProperty.call(
              defaultState.audioFix,
              "targetChannels"
            ),
          },
          aacPrefState: {
            codec: aacPrefState.audioFix.targetCodec,
            bitrate: aacPrefState.audioFix.bitrate,
            language: aacPrefState.audioFix.language,
          },
          flacPrefState: flacPrefInitial,
          flacPayload: flacPayload.config.audio_conversion,
          cappedPayload: cappedPayload.config.audio_conversion,
          matchPayload: matchPayload.config.audio_conversion,
          disabledPayload: disabledPayload.config.audio_conversion,
        }));
        """
        out = _run_node_json(script)

        assert out["defaultState"]["codec"] == "eac3"
        assert out["defaultState"]["trackTitle"] == ""
        assert out["defaultState"]["hasEac3Title"] is False
        assert out["defaultState"]["hasTargetChannels"] is True
        assert out["aacPrefState"] == {
            "codec": "aac",
            "bitrate": "384k",
            "language": "hin",
        }
        assert out["flacPrefState"]["codec"] == "flac"
        assert out["flacPrefState"]["bitrate"] is None

        flac_audio = out["flacPayload"]
        assert flac_audio["enabled"] is True
        assert flac_audio["source_track_id"] == 1
        assert flac_audio["source_channels"] == 8
        assert flac_audio["target_codec"] == "flac"
        assert flac_audio["target_channels"] == 8
        assert flac_audio["bitrate"] is None
        assert flac_audio["audio_dynamics"] == "original"
        assert flac_audio["track_title"] == "FLAC 7.1 • eng • muxed"

        capped_audio = out["cappedPayload"]
        assert capped_audio["target_codec"] == "eac3"
        assert capped_audio["target_channels"] == 6
        assert capped_audio["bitrate"] == "640k"
        assert capped_audio["audio_dynamics"] == "night_mode"
        assert capped_audio["drop_source_track"] is True

        match_audio = out["matchPayload"]
        assert match_audio["target_codec"] == "aac"
        assert "target_channels" in match_audio
        assert match_audio["target_channels"] is None
        assert match_audio["bitrate"] == "384k"
        assert match_audio["source_minimum_timestamp_ns"] == 0

        disabled_audio = out["disabledPayload"]
        assert disabled_audio["enabled"] is False
        assert disabled_audio["source_track_id"] is None
        assert disabled_audio["source_minimum_timestamp_ns"] == 0
        assert disabled_audio["bitrate"] == "640k"
