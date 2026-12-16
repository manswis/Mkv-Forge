"""Unit & Node VM tests for clickable job history folder navigation and fallbacks."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

JS_DIR = Path(__file__).resolve().parents[2] / "app" / "static" / "js"


def _run_node(script: str) -> dict:
    proc = subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


class TestJobFolderFormattingAndNavigation:
    """Verify folder resolution, root-level rendering, drawer close, and deleted-folder fallback."""

    def test_folder_of_and_resolve_job_folder_positive_and_edge_cases(self) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");
        const ctx = {{ window: null, globalThis: null }};
        ctx.window = ctx;
        ctx.globalThis = ctx;
        vm.createContext(ctx);
        for (const f of ["constants.js", "formatters.js"]) {{
          vm.runInContext(fs.readFileSync({json.dumps(str(JS_DIR))} + "/" + f, "utf8"), ctx, {{ filename: f }});
        }}
        const Fmt = ctx.MKVForgeFormatters;

        console.log(JSON.stringify({{
          nestedRel: Fmt.folderOf("Shows/Season 1/Ep01.mkv"),
          nestedLeadingSlash: Fmt.folderOf("/Shows/Season 1/Ep01.mkv"),
          windowsSlashes: Fmt.folderOf("Shows\\\\Season 1\\\\Ep01.mkv"),
          rootBare: Fmt.folderOf("Movie.mkv"),
          rootSlash: Fmt.folderOf("/Movie.mkv"),
          rootDotSlash: Fmt.folderOf("./Movie.mkv"),
          emptyStr: Fmt.folderOf(""),
          nullPath: Fmt.folderOf(null),
          nonString: Fmt.folderOf(42),
          completedMoved: Fmt.resolveJobFolder({{
            status: "completed",
            filepath: "Inbox/Ep01.mkv",
            output_filepath: "Shows/S1/Ep01.mkv",
          }}),
          failedUsesSource: Fmt.resolveJobFolder({{
            status: "failed",
            filepath: "Shows/S1/Ep05.mkv",
            output_filepath: "Output/Ep05.mkv",
          }}),
          cancelledUsesSource: Fmt.resolveJobFolder({{
            status: "cancelled",
            filepath: "Movies/Film.mkv",
            output_filepath: null,
          }}),
          completedRootFile: Fmt.resolveJobFolder({{
            status: "completed",
            filepath: "Standalone.mkv",
            output_filepath: "Standalone.remux.mkv",
          }}),
          nullJob: Fmt.resolveJobFolder(null),
          focusCompleted: Fmt.resolveJobFocusPath({{
            status: "completed",
            filepath: "Inbox/Ep01.mkv",
            output_filepath: "Shows/S1/Ep01.mkv",
          }}),
          focusFailed: Fmt.resolveJobFocusPath({{
            status: "failed",
            filepath: "Shows/S1/Ep05.mkv",
            output_filepath: "Output/Ep05.mkv",
          }}),
          focusNull: Fmt.resolveJobFocusPath(null),
        }}));
        """
        out = _run_node(script)
        assert out["nestedRel"] == "/Shows/Season 1"
        assert out["nestedLeadingSlash"] == "/Shows/Season 1"
        assert out["windowsSlashes"] == "/Shows/Season 1"
        assert out["rootBare"] == "/"
        assert out["rootSlash"] == "/"
        assert out["rootDotSlash"] == "/"
        assert out["emptyStr"] == "/"
        assert out["nullPath"] == "/"
        assert out["nonString"] == "/"
        assert out["completedMoved"] == "/Shows/S1"
        assert out["failedUsesSource"] == "/Shows/S1"
        assert out["cancelledUsesSource"] == "/Movies"
        assert out["completedRootFile"] == "/"
        assert out["nullJob"] == "/"
        assert out["focusCompleted"] == "Shows/S1/Ep01.mkv"
        assert out["focusFailed"] == "Shows/S1/Ep05.mkv"
        assert out["focusNull"] == ""

    def test_open_job_folder_stays_put_when_target_missing_and_fallback_survives(
        self,
    ) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");

        const entries = [{{ state: null, hash: "#/" }}];
        let idx = 0;
        const listeners = {{ popstate: [], hashchange: [] }};
        const toasts = [];
        const existingDirs = new Set(["/", "/Shows"]);

        const ctx = {{
          console,
          setTimeout,
          clearTimeout,
          queueMicrotask,
          URLSearchParams,
          Intl,
          Date,
          Math,
          JSON,
          Promise,
          innerWidth: 390,
          innerHeight: 844,
          document: {{
            documentElement: {{ classList: {{ add() {{}}, remove() {{}} }}, setAttribute() {{}} }},
            querySelector: () => null,
            addEventListener: () => {{}},
            readyState: "complete",
            hidden: false,
          }},
          localStorage: {{
            _m: new Map(),
            getItem(k) {{ return this._m.has(k) ? this._m.get(k) : null; }},
            setItem(k, v) {{ this._m.set(k, String(v)); }},
            removeItem(k) {{ this._m.delete(k); }},
          }},
          sessionStorage: {{
            _m: new Map(),
            getItem(k) {{ return this._m.has(k) ? this._m.get(k) : null; }},
            setItem(k, v) {{ this._m.set(k, String(v)); }},
            removeItem(k) {{ this._m.delete(k); }},
          }},
          location: {{
            get hash() {{ return entries[idx].hash; }},
            set hash(v) {{
              entries.splice(idx + 1);
              entries.push({{ state: null, hash: String(v) }});
              idx = entries.length - 1;
            }},
          }},
          history: {{
            get state() {{ return entries[idx].state; }},
            pushState(state, _t, url) {{
              entries.splice(idx + 1);
              entries.push({{ state, hash: String(url) }});
              idx = entries.length - 1;
            }},
            replaceState(state, _t, url) {{
              entries[idx] = {{ state, hash: String(url) }};
            }},
            go(delta) {{
              const target = idx + delta;
              if (target < 0 || target >= entries.length) return;
              idx = target;
              const ev = {{ state: entries[idx].state }};
              for (const fn of listeners.popstate) fn(ev);
            }},
            back() {{ this.go(-1); }},
          }},
          addEventListener(name, fn) {{
            if (!listeners[name]) listeners[name] = [];
            listeners[name].push(fn);
          }},
          removeEventListener() {{}},
          scrollTo() {{}},
          scrollY: 0,
          EventSource: class {{ close() {{}} addEventListener() {{}} }},
          fetch: async (url) => {{
            const u = new URL(String(url), "http://localhost");
            if (u.pathname === "/api/files") {{
              const folder = u.searchParams.get("folder") || "/";
              const exists = existingDirs.has(folder);
              const focusPath = u.searchParams.get("focus_filepath") || "";
              const foundFocus =
                focusPath && exists && focusPath === "RootFilm.remux.mkv" ? 9 : null;
              return {{
                ok: true,
                status: 200,
                json: async () => ({{
                  items: [],
                  folders: ["/Shows"],
                  subfolders: [],
                  other_files: [],
                  folder_counts: {{}},
                  audio_types: [],
                  facets: {{}},
                  total: 0,
                  total_pages: 0,
                  folder_exists: exists,
                  focus_file_id: foundFocus,
                  focus_index: foundFocus ? 0 : null,
                }}),
              }};
            }}
            return {{ ok: true, status: 200, json: async () => ({{}}) }};
          }},
        }};
        ctx.window = ctx;
        ctx.globalThis = ctx;
        ctx.URL = URL;
        vm.createContext(ctx);

        for (const f of [
          "constants.js",
          "formatters.js",
          "api.js",
          "folder_tree.js",
          "editor.js",
          "pull_refresh.js",
          "toast_stack.js",
          "library_return.js",
          "playback_profile.js",
          "batch.js",
          "nav_history.js",
          "app.js",
        ]) {{
          vm.runInContext(fs.readFileSync({json.dumps(str(JS_DIR))} + "/" + f, "utf8"), ctx, {{ filename: f }});
        }}

        const app = ctx.mkvForgeApp();
        app.$nextTick = (cb) => cb();
        app.$refs = {{}};
        app.loadDashboard = async () => {{}};
        app.loadJobs = async () => {{}};
        app.showToast = (msg, kind) => toasts.push({{ msg, kind }});
        app.init();

        (async () => {{
          const flush = () => new Promise((r) => setTimeout(r, 25));
          const routeBeforeMissing = app.route;
          const hashBeforeMissing = ctx.window.location.hash;

          // 1. Missing job target: error toast, no navigation, drawer stays open
          app.openJobsDrawer();
          await flush();
          app.openJobFolder({{
            status: "failed",
            filepath: "Shows/S1/Specials/Ep05.mkv",
          }});
          await flush();

          const drawerOpenAfterMissing = app.jobsDrawerOpen;
          const routeAfterMissing = app.route;
          const hashAfterMissing = ctx.window.location.hash;
          const dirAfterMissing = app.currentDir;
          const toastsAfterMissing = [...toasts];

          // 2. Existing root-level job file navigates cleanly to "/" and closes drawer
          toasts.length = 0;
          app.openJobFolder({{
            status: "completed",
            filepath: "RootFilm.mkv",
            output_filepath: "RootFilm.remux.mkv",
          }});
          await flush();

          const drawerClosedAfterSuccess = !app.jobsDrawerOpen;
          const routeAfterRoot = app.route;
          const dirAfterRoot = app.currentDir;
          const toastsAfterRoot = [...toasts];

          // 3. Direct folder open on deleted folder still falls back to "/Shows"
          toasts.length = 0;
          app.openFolderInLibrary("/Shows/S1/Specials");
          await flush();

          const dirAfterDirectMissing = app.currentDir;
          const toastsAfterDirectMissing = [...toasts];

          // 4. Null job safely no-ops
          const toastCountBeforeNull = toasts.length;
          app.openJobFolder(null);
          await flush();
          const nullJobAddedToast = toasts.length !== toastCountBeforeNull;

          console.log(JSON.stringify({{
            routeBeforeMissing,
            drawerOpenAfterMissing,
            routeAfterMissing,
            hashAfterMissing,
            hashBeforeMissing,
            dirAfterMissing,
            toastsAfterMissing,
            drawerClosedAfterSuccess,
            routeAfterRoot,
            dirAfterRoot,
            toastsAfterRoot,
            dirAfterDirectMissing,
            toastsAfterDirectMissing,
            nullJobAddedToast,
          }}));
        }})().catch((err) => {{
          console.error(err);
          process.exit(1);
        }});
        """
        out = _run_node(script)
        assert out["drawerOpenAfterMissing"] is True
        assert out["routeAfterMissing"] == out["routeBeforeMissing"]
        assert out["routeAfterMissing"] != "library"
        assert out["hashAfterMissing"] == out["hashBeforeMissing"]
        assert out["dirAfterMissing"] == "/"
        assert out["toastsAfterMissing"] == [
            {"msg": "File was deleted or moved.", "kind": "error"}
        ]
        assert out["drawerClosedAfterSuccess"] is True
        assert out["routeAfterRoot"] == "library"
        assert out["dirAfterRoot"] == "/"
        assert out["toastsAfterRoot"] == []
        assert out["dirAfterDirectMissing"] == "/Shows"
        assert len(out["toastsAfterDirectMissing"]) == 1
        assert "/Shows/S1/Specials" in out["toastsAfterDirectMissing"][0]["msg"]
        assert "opened /Shows." in out["toastsAfterDirectMissing"][0]["msg"]
        assert out["nullJobAddedToast"] is False

    def test_open_job_folder_deep_links_to_focused_file_page_and_scrolls(
        self,
    ) -> None:
        script = f"""
        const fs = require("fs");
        const vm = require("vm");

        const entries = [{{ state: null, hash: "#/library" }}];
        let idx = 0;
        const listeners = {{ popstate: [], hashchange: [] }};
        const focusRequests = [];
        const toasts = [];
        let scrolled = false;
        const focusTarget = {{
          offsetParent: {{}},
          scrollIntoView(opts) {{ scrolled = Boolean(opts && opts.block === "center"); }},
        }};

        const ctx = {{
          console,
          setTimeout,
          clearTimeout,
          queueMicrotask,
          URLSearchParams,
          Intl,
          Date,
          Math,
          JSON,
          Promise,
          innerWidth: 390,
          innerHeight: 844,
          document: {{
            documentElement: {{ classList: {{ add() {{}}, remove() {{}} }}, setAttribute() {{}} }},
            querySelector: () => null,
            querySelectorAll: (sel) =>
              String(sel).includes('[data-file-id="77"]') ? [focusTarget] : [],
            addEventListener: () => {{}},
            readyState: "complete",
            hidden: false,
          }},
          localStorage: {{
            _m: new Map(),
            getItem(k) {{ return this._m.has(k) ? this._m.get(k) : null; }},
            setItem(k, v) {{ this._m.set(k, String(v)); }},
            removeItem(k) {{ this._m.delete(k); }},
          }},
          sessionStorage: {{
            _m: new Map(),
            getItem(k) {{ return this._m.has(k) ? this._m.get(k) : null; }},
            setItem(k, v) {{ this._m.set(k, String(v)); }},
            removeItem(k) {{ this._m.delete(k); }},
          }},
          location: {{
            get hash() {{ return entries[idx].hash; }},
            set hash(v) {{
              entries.splice(idx + 1);
              entries.push({{ state: null, hash: String(v) }});
              idx = entries.length - 1;
            }},
          }},
          history: {{
            get state() {{ return entries[idx].state; }},
            pushState(state, _t, url) {{
              entries.splice(idx + 1);
              entries.push({{ state, hash: String(url) }});
              idx = entries.length - 1;
            }},
            replaceState(state, _t, url) {{
              entries[idx] = {{ state, hash: String(url) }};
            }},
            go(delta) {{
              const target = idx + delta;
              if (target < 0 || target >= entries.length) return;
              idx = target;
              const ev = {{ state: entries[idx].state }};
              for (const fn of listeners.popstate) fn(ev);
            }},
            back() {{ this.go(-1); }},
          }},
          addEventListener(name, fn) {{
            if (!listeners[name]) listeners[name] = [];
            listeners[name].push(fn);
          }},
          removeEventListener() {{}},
          scrollTo() {{}},
          scrollY: 0,
          EventSource: class {{ close() {{}} addEventListener() {{}} }},
          fetch: async (url) => {{
            const u = new URL(String(url), "http://localhost");
            if (u.pathname === "/api/files") {{
              const focusPath = u.searchParams.get("focus_filepath") || "";
              const folder = u.searchParams.get("folder") || "/";
              if (focusPath) {{
                focusRequests.push({{
                  folder,
                  focusPath,
                  page: u.searchParams.get("page"),
                  limit: u.searchParams.get("limit"),
                }});
                if (focusPath.includes("Gone")) {{
                  return {{
                    ok: true,
                    status: 200,
                    json: async () => ({{
                      items: [],
                      folders: [],
                      subfolders: [],
                      other_files: [],
                      folder_counts: {{}},
                      audio_types: [],
                      facets: {{}},
                      total: 0,
                      page: 1,
                      limit: 2,
                      total_pages: 0,
                      folder_exists: true,
                      focus_file_id: null,
                      focus_index: null,
                    }}),
                  }};
                }}
                return {{
                  ok: true,
                  status: 200,
                  json: async () => ({{
                    items: [{{ id: 77, filename: "Ep01.remux.mkv", filepath: "Shows/S1/Ep01.remux.mkv" }}],
                    folders: [],
                    subfolders: [],
                    other_files: [],
                    folder_counts: {{}},
                    audio_types: [],
                    facets: {{}},
                    total: 9,
                    page: 3,
                    limit: 2,
                    total_pages: 5,
                    folder_exists: true,
                    focus_file_id: 77,
                    focus_index: 4,
                  }}),
                }};
              }}
              return {{
                ok: true,
                status: 200,
                json: async () => ({{
                  items: [],
                  folders: [],
                  subfolders: [],
                  other_files: [],
                  folder_counts: {{}},
                  audio_types: [],
                  facets: {{}},
                  total: 0,
                  page: 1,
                  total_pages: 0,
                  folder_exists: true,
                }}),
              }};
            }}
            return {{ ok: true, status: 200, json: async () => ({{}}) }};
          }},
        }};
        ctx.window = ctx;
        ctx.globalThis = ctx;
        ctx.URL = URL;
        vm.createContext(ctx);

        for (const f of [
          "constants.js",
          "formatters.js",
          "api.js",
          "folder_tree.js",
          "editor.js",
          "pull_refresh.js",
          "toast_stack.js",
          "library_return.js",
          "playback_profile.js",
          "batch.js",
          "nav_history.js",
          "app.js",
        ]) {{
          vm.runInContext(fs.readFileSync({json.dumps(str(JS_DIR))} + "/" + f, "utf8"), ctx, {{ filename: f }});
        }}

        const app = ctx.mkvForgeApp();
        app.$nextTick = (cb) => cb();
        app.$refs = {{}};
        app.loadDashboard = async () => {{}};
        app.loadJobs = async () => {{}};
        app.showToast = (message, type) => toasts.push({{ message, type }});
        app.limit = 2;
        app.init();

        (async () => {{
          const flush = () => new Promise((r) => setTimeout(r, 40));
          await flush();
          app.openJobFolder({{
            status: "completed",
            filepath: "Inbox/Ep01.mkv",
            output_filepath: "Shows/S1/Ep01.remux.mkv",
          }});
          await flush();
          const pageAfter = app.page;
          const highlighted = app.highlightedFileId;
          const urlHashAfterFocus = ctx.window.location.hash;
          if (app._fileFocusTimer !== null) {{
            clearTimeout(app._fileFocusTimer);
            app._fileFocusTimer = null;
          }}
          const urlHashBeforeMissing = ctx.window.location.hash;
          app.openJobFolder({{
            status: "completed",
            filepath: "Inbox/Gone.mkv",
            output_filepath: "Shows/S1/Gone.remux.mkv",
          }});
          await flush();
          const pageAfterMissing = app.page;
          const highlightedAfterMissing = app.highlightedFileId;
          const urlHashAfterMissing = ctx.window.location.hash;
          if (app._libraryChangedTimer !== null) clearTimeout(app._libraryChangedTimer);
          console.log(JSON.stringify({{
            focusRequests,
            pageAfter,
            highlighted,
            scrolled,
            urlHashAfterFocus,
            pageAfterMissing,
            highlightedAfterMissing,
            urlHashBeforeMissing,
            urlHashAfterMissing,
            toasts,
          }}));
        }})().catch((err) => {{
          console.error(err);
          process.exit(1);
        }});
        """
        out = _run_node(script)
        assert len(out["focusRequests"]) == 3
        assert out["focusRequests"][0]["folder"] == "/Shows/S1"
        assert out["focusRequests"][0]["focusPath"] == "Shows/S1/Ep01.remux.mkv"
        assert out["focusRequests"][0]["limit"] == "1"
        assert out["focusRequests"][1]["folder"] == "/Shows/S1"
        assert out["focusRequests"][1]["focusPath"] == "Shows/S1/Ep01.remux.mkv"
        assert out["focusRequests"][1]["limit"] == "2"
        assert out["focusRequests"][2]["focusPath"] == "Shows/S1/Gone.remux.mkv"
        assert out["focusRequests"][2]["limit"] == "1"
        assert out["pageAfter"] == 3
        assert out["highlighted"] == 77
        assert out["scrolled"] is True
        assert "page=3" in out["urlHashAfterFocus"]
        assert out["pageAfterMissing"] == 3
        assert out["highlightedAfterMissing"] == 77
        assert out["urlHashAfterMissing"] == out["urlHashBeforeMissing"]
        assert out["toasts"] == [
            {"message": "File was deleted or moved.", "type": "error"}
        ]

    def test_list_view_file_folder_navigation_and_edge_cases(self) -> None:
        html = (JS_DIR.parent / "index.html").read_text(encoding="utf-8")
        # Both mobile list view and desktop list view wire clickable openFileFolder(file)
        assert html.count('@click.stop="openFileFolder(file)"') == 2
        assert html.count("Fmt.resolveFileFolder(file)") >= 4

        script = f"""
        const fs = require("fs");
        const vm = require("vm");

        const entries = [{{ state: null, hash: "#/library?view=list" }}];
        let idx = 0;
        const toasts = [];
        const existingDirs = new Set(["/", "/shows", "/shows/Gram Chikitsalay 2025", "/movies"]);

        const ctx = {{
          console,
          setTimeout,
          clearTimeout,
          queueMicrotask,
          URLSearchParams,
          Intl,
          Date,
          Math,
          JSON,
          Promise,
          innerWidth: 390,
          innerHeight: 844,
          document: {{
            documentElement: {{ classList: {{ add() {{}}, remove() {{}} }}, setAttribute() {{}} }},
            querySelector: () => null,
            addEventListener: () => {{}},
            readyState: "complete",
            hidden: false,
          }},
          localStorage: {{
            _m: new Map(),
            getItem(k) {{ return this._m.has(k) ? this._m.get(k) : null; }},
            setItem(k, v) {{ this._m.set(k, String(v)); }},
            removeItem(k) {{ this._m.delete(k); }},
          }},
          sessionStorage: {{
            _m: new Map(),
            getItem(k) {{ return this._m.has(k) ? this._m.get(k) : null; }},
            setItem(k, v) {{ this._m.set(k, String(v)); }},
            removeItem(k) {{ this._m.delete(k); }},
          }},
          location: {{
            get hash() {{ return entries[idx].hash; }},
            set hash(v) {{
              entries.splice(idx + 1);
              entries.push({{ state: null, hash: v }});
              idx = entries.length - 1;
            }},
          }},
          history: {{
            get state() {{ return entries[idx].state; }},
            pushState(state, _t, url) {{
              entries.splice(idx + 1);
              entries.push({{ state, hash: url || entries[idx].hash }});
              idx = entries.length - 1;
            }},
            replaceState(state, _t, url) {{
              entries[idx] = {{ state, hash: url || entries[idx].hash }};
            }},
            go(delta) {{
              idx = Math.max(0, Math.min(entries.length - 1, idx + delta));
            }},
          }},
          addEventListener() {{}},
          matchMedia: () => ({{ matches: false, addEventListener() {{}} }}),
          scrollTo() {{}},
        }};
        ctx.window = ctx;
        ctx.globalThis = ctx;
        vm.createContext(ctx);

        for (const f of [
          "constants.js",
          "formatters.js",
          "folder_tree.js",
          "toast_stack.js",
          "editor.js",
          "nav_history.js",
          "api.js",
          "app.js",
        ]) {{
          vm.runInContext(fs.readFileSync({json.dumps(str(JS_DIR))} + "/" + f, "utf8"), ctx, {{ filename: f }});
        }}

        const Fmt = ctx.MKVForgeFormatters;
        const resolvedCases = {{
          normal: Fmt.resolveFileFolder({{ folder: "/shows/Gram Chikitsalay 2025", filepath: "shows/Gram Chikitsalay 2025/S02E03.mkv" }}),
          trailingSlash: Fmt.resolveFileFolder({{ folder: "movies/", filepath: "movies/Film.mkv" }}),
          rootExplicit: Fmt.resolveFileFolder({{ folder: "/", filepath: "Root.mkv" }}),
          rootDotFallback: Fmt.resolveFileFolder({{ folder: ".", filepath: "Root.mkv" }}),
          emptyFolderUsesFilepath: Fmt.resolveFileFolder({{ folder: "", filepath: "shows/S1/Ep01.mkv" }}),
          nullFile: Fmt.resolveFileFolder(null),
          emptyObj: Fmt.resolveFileFolder({{}}),
        }};

        const app = ctx.mkvForgeApp();
        app.$nextTick = (fn) => Promise.resolve().then(fn);
        app.$watch = () => {{}};
        app.$refs = {{}};
        app.showToast = (msg, type) => toasts.push({{ msg, type }});
        app.loadJobs = async () => {{}};
        app.loadDashboard = async () => {{}};
        app._connectStreams = () => {{}};
        app._bootApp = async () => {{}};

        const origLoadLibrary = app.loadLibrary.bind(app);
        ctx.MKVForgeApi = {{
          ...ctx.MKVForgeApi,
          listFiles: async (params) => {{
            const folder = params.folder || "/";
            return {{
              items: [],
              total: 0,
              total_pages: 0,
              folders: [],
              subfolders: [],
              other_files: [],
              folder_counts: {{}},
              audio_types: [],
              facets: {{ aac51_only: 0, has_metadata: 0, no_dolby: 0, audio_types: [] }},
              folder_exists: existingDirs.has(folder),
            }};
          }},
        }};
        // Re-create app after stubbing Api
        vm.runInContext(fs.readFileSync({json.dumps(str(JS_DIR))} + "/app.js", "utf8"), ctx, {{ filename: "app.js" }});
        const ctrl = ctx.mkvForgeApp();
        ctrl.$nextTick = (fn) => Promise.resolve().then(fn);
        ctrl.$watch = () => {{}};
        ctrl.$refs = {{}};
        ctrl.showToast = (msg, type) => toasts.push({{ msg, type }});
        ctrl.loadJobs = async () => {{}};
        ctrl.loadDashboard = async () => {{}};
        ctrl._connectStreams = () => {{}};
        ctrl._bootApp = async () => {{}};
        ctrl.init();

        (async () => {{
          const flush = () => new Promise((r) => setTimeout(r, 25));

          // 1. From All Files list view, tap folder path -> switches to Folders view at containing folder
          ctrl.libraryView = "list";
          ctrl.searchQuery = "Gram";
          ctrl.openFileFolder({{
            id: 10,
            filename: "Gram.Chikitsalay.S02E03.mkv",
            folder: "/shows/Gram Chikitsalay 2025",
            filepath: "shows/Gram Chikitsalay 2025/Gram.Chikitsalay.S02E03.mkv",
          }});
          await flush();
          const afterNormal = {{
            view: ctrl.libraryView,
            dir: ctrl.currentDir,
            search: ctrl.searchQuery,
          }};

          // 2. While in mobileSelectMode, tapping folder path toggles selection instead of navigating away
          ctrl.mobileSelectMode = true;
          ctrl.selectedFileIds = [];
          ctrl.openFileFolder({{
            id: 42,
            filename: "Movie.mkv",
            folder: "/movies",
            filepath: "movies/Movie.mkv",
            scan_status: "ready",
          }});
          await flush();
          const afterSelectTap = {{
            dir: ctrl.currentDir,
            selected: [...ctrl.selectedFileIds],
          }};
          ctrl.mobileSelectMode = false;

          // 3. Long-press ghost click suppression blocks accidental navigation
          ctrl._suppressClickFileId = 42;
          ctrl._suppressClickUntilMs = Date.now() + 5000;
          ctrl.openFileFolder({{
            id: 42,
            filename: "Movie.mkv",
            folder: "/movies",
            filepath: "movies/Movie.mkv",
          }});
          await flush();
          const dirAfterGhostClick = ctrl.currentDir;

          // 4. Root-level file opens "/" cleanly
          ctrl.openFileFolder({{
            id: 99,
            filename: "RootOnly.mkv",
            folder: "/",
            filepath: "RootOnly.mkv",
          }});
          await flush();
          const dirAfterRoot = ctrl.currentDir;

          // 5. Null input safely no-ops
          ctrl.openFileFolder(null);

          console.log(JSON.stringify({{
            resolvedCases,
            afterNormal,
            afterSelectTap,
            dirAfterGhostClick,
            dirAfterRoot,
          }}));
        }})().catch((err) => {{
          console.error(err);
          process.exit(1);
        }});
        """
        out = _run_node(script)
        assert out["resolvedCases"] == {
            "normal": "/shows/Gram Chikitsalay 2025",
            "trailingSlash": "/movies",
            "rootExplicit": "/",
            "rootDotFallback": "/",
            "emptyFolderUsesFilepath": "/shows/S1",
            "nullFile": "/",
            "emptyObj": "/",
        }
        assert out["afterNormal"] == {
            "view": "dir",
            "dir": "/shows/Gram Chikitsalay 2025",
            "search": "",
        }
        assert out["afterSelectTap"] == {
            "dir": "/shows/Gram Chikitsalay 2025",
            "selected": [42],
        }
        assert out["dirAfterGhostClick"] == "/shows/Gram Chikitsalay 2025"
        assert out["dirAfterRoot"] == "/"
