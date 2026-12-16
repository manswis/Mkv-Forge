/* Thin HTTP API client and auto-reconnecting SSE manager for MKV Forge. */

(function attachApiClient(global) {
  const { API, TIMINGS_MS, SCENE_PICKER, MEDIA_UPLOAD } = global.MKVForgeConstants;

  const AUTH_ENDPOINTS_PREFIX = `${API.AUTH}/`;
  let _unauthorizedHandler = null;

  function setUnauthorizedHandler(fn) {
    _unauthorizedHandler = typeof fn === "function" ? fn : null;
  }

  class ApiError extends Error {
    constructor(message, status, detail) {
      super(message);
      this.name = "ApiError";
      this.status = status;
      this.detail = detail;
    }
  }

  async function requestJson(url, options = {}) {
    let controller = null;
    let timeoutId = null;
    let timedOut = false;
    const externalSignal = options.signal || null;
    const fetchOptions = {
      cache: "no-store",
      headers: {
        Accept: "application/json",
        ...(options.headers || {}),
      },
      ...options,
    };

    if (typeof AbortController === "function") {
      controller = new AbortController();
      fetchOptions.signal = controller.signal;
      if (externalSignal) {
        if (externalSignal.aborted) {
          controller.abort();
        } else {
          externalSignal.addEventListener("abort", () => controller.abort(), {
            once: true,
          });
        }
      }
      timeoutId = setTimeout(() => {
        timedOut = true;
        controller.abort();
      }, TIMINGS_MS.REQUEST_TIMEOUT);
    }

    let response;
    try {
      response = await fetch(url, fetchOptions);
    } catch (err) {
      if (err && err.name === "AbortError") {
        if (timedOut) {
          throw new ApiError("Request timed out. Click Retry to refresh.", 0, "timeout");
        }
        throw new ApiError("Request cancelled", 0, "aborted");
      }
      throw err;
    } finally {
      if (timeoutId !== null) clearTimeout(timeoutId);
    }

    let body = null;
    try {
      body = await response.json();
    } catch (_err) {
      body = null;
    }

    if (!response.ok) {
      const detail =
        body && typeof body.detail === "string"
          ? body.detail
          : `Request failed (${response.status})`;
      const err = new ApiError(detail, response.status, detail);
      if (
        response.status === 401 &&
        typeof url === "string" &&
        !url.startsWith(AUTH_ENDPOINTS_PREFIX) &&
        typeof _unauthorizedHandler === "function"
      ) {
        try {
          _unauthorizedHandler(err, url);
        } catch (_handlerErr) {
          // Never mask original ApiError
        }
      }
      throw err;
    }
    return body;
  }

  async function preflightDownload(url) {
    let controller = null;
    let timeoutId = null;
    let timedOut = false;
    const fetchOptions = {
      method: "HEAD",
      cache: "no-store",
    };

    if (typeof AbortController === "function") {
      controller = new AbortController();
      fetchOptions.signal = controller.signal;
      timeoutId = setTimeout(() => {
        timedOut = true;
        controller.abort();
      }, TIMINGS_MS.REQUEST_TIMEOUT);
    }

    let response;
    try {
      response = await fetch(url, fetchOptions);
    } catch (err) {
      if (err && err.name === "AbortError") {
        if (timedOut) {
          throw new ApiError("Download check timed out. Please try again.", 0, "timeout");
        }
        throw new ApiError("Download cancelled", 0, "aborted");
      }
      throw err;
    } finally {
      if (timeoutId !== null) clearTimeout(timeoutId);
    }

    if (!response.ok) {
      let detail;
      if (response.status === 401) {
        detail = "Session expired. Please sign in again.";
      } else if (response.status === 409) {
        detail = "File is currently busy or being processed — try again once it completes.";
      } else if (response.status === 404) {
        detail = "File is no longer available on disk.";
      } else if (response.status === 403) {
        detail = "Temporary or hidden files cannot be downloaded.";
      } else if (response.status === 400) {
        detail = "Invalid file path for download.";
      } else {
        detail = `Download failed (${response.status})`;
      }
      const err = new ApiError(detail, response.status, detail);
      if (
        response.status === 401 &&
        typeof url === "string" &&
        !url.startsWith(AUTH_ENDPOINTS_PREFIX) &&
        typeof _unauthorizedHandler === "function"
      ) {
        try {
          _unauthorizedHandler(err, url);
        } catch (_handlerErr) {
          // Never mask original ApiError
        }
      }
      throw err;
    }
    return {
      ok: true,
      status: response.status,
      contentLength:
        response.headers && typeof response.headers.get === "function"
          ? response.headers.get("content-length")
          : null,
    };
  }

  function buildFilesQuery(params) {
    const qs = new URLSearchParams();
    if (params.q && params.q.trim()) qs.set("q", params.q.trim());
    if (params.folder && params.folder.trim()) qs.set("folder", params.folder.trim());
    if (params.focus_filepath && params.focus_filepath.trim()) {
      qs.set("focus_filepath", params.focus_filepath.trim());
    }
    if (params.audio_type && params.audio_type.trim()) {
      qs.set("audio_type", params.audio_type.trim());
    }
    if (params.audio_codec && params.audio_codec.trim()) {
      qs.set("audio_codec", params.audio_codec.trim());
    }
    if (params.video_codec && params.video_codec.trim()) {
      qs.set("video_codec", params.video_codec.trim());
    }
    if (params.resolution && params.resolution.trim()) {
      qs.set("resolution", params.resolution.trim());
    }
    if (params.dynamic_range && params.dynamic_range.trim()) {
      qs.set("dynamic_range", params.dynamic_range.trim());
    }
    if (params.audio_channels && params.audio_channels.trim()) {
      qs.set("audio_channels", params.audio_channels.trim());
    }
    if (params.audio_language && params.audio_language.trim()) {
      qs.set("audio_language", params.audio_language.trim());
    }
    if (params.no_subtitles) qs.set("no_subtitles", "true");
    if (params.aac51_only) qs.set("aac51_only", "true");
    if (params.aac51) qs.set("aac51", "true");
    if (params.has_metadata) qs.set("has_metadata", "true");
    if (params.no_dolby) qs.set("no_dolby", "true");
    if (params.needs_conversion) qs.set("needs_conversion", "true");
    if (params.sort) qs.set("sort", params.sort);
    if (params.order) qs.set("order", params.order);
    if (params.page) qs.set("page", String(params.page));
    if (params.limit) qs.set("limit", String(params.limit));
    const encoded = qs.toString();
    return encoded ? `${API.FILES}?${encoded}` : API.FILES;
  }

  class ManagedEventSource {
    constructor(url, eventNameOrHandlers, onMessage) {
      this._url = url;
      if (typeof eventNameOrHandlers === "string") {
        this._handlers = { [eventNameOrHandlers]: onMessage };
      } else {
        this._handlers = eventNameOrHandlers || {};
      }
      this._source = null;
      this._retryTimer = null;
      this._retryDelay = TIMINGS_MS.SSE_RECONNECT_BASE;
      this._closed = false;
    }

    connect() {
      this._closed = false;
      this._clearRetryTimer();
      this._closeCurrent();

      const source = new EventSource(this._url);
      this._source = source;

      source.addEventListener("open", () => {
        this._retryDelay = TIMINGS_MS.SSE_RECONNECT_BASE;
      });

      Object.entries(this._handlers).forEach(([eventName, handler]) => {
        if (typeof handler !== "function") return;
        source.addEventListener(eventName, (event) => {
          try {
            const parsed = JSON.parse(event.data);
            handler(parsed);
          } catch (_err) {
            // Ignore malformed frames cleanly
          }
        });
      });

      source.addEventListener("error", () => {
        if (this._closed) return;
        if (source.readyState === EventSource.CLOSED) {
          this._scheduleReconnect();
        }
      });
    }

    ensureConnected() {
      if (this._closed) return;
      if (
        !this._source ||
        this._source.readyState === EventSource.CLOSED
      ) {
        this._retryDelay = TIMINGS_MS.SSE_RECONNECT_BASE;
        this.connect();
      }
    }

    forceReconnect() {
      if (this._closed) return;
      this._retryDelay = TIMINGS_MS.SSE_RECONNECT_BASE;
      this.connect();
    }

    close() {
      this._closed = true;
      this._clearRetryTimer();
      this._closeCurrent();
    }

    _closeCurrent() {
      if (this._source) {
        try {
          this._source.close();
        } catch (_err) {
          // Safe cleanup
        }
        this._source = null;
      }
    }

    _clearRetryTimer() {
      if (this._retryTimer !== null) {
        clearTimeout(this._retryTimer);
        this._retryTimer = null;
      }
    }

    _scheduleReconnect() {
      if (this._retryTimer !== null || this._closed) return;
      const delay = this._retryDelay;
      this._retryDelay = Math.min(
        this._retryDelay * 2,
        TIMINGS_MS.SSE_RECONNECT_MAX
      );
      this._retryTimer = setTimeout(() => {
        this._retryTimer = null;
        if (!this._closed) {
          this.connect();
        }
      }, delay);
    }
  }

  global.MKVForgeApi = Object.freeze({
    ApiError,
    ManagedEventSource,
    setUnauthorizedHandler,
    getHealth: () => requestJson(API.HEALTH),
    getDashboard: () => requestJson(API.DASHBOARD),
    getFileDownloadUrl: (fileId) => `${API.FILES}/${fileId}/download`,
    getOtherFileDownloadUrl: (filepath) =>
      `${API.FILES}/other/download?filepath=${encodeURIComponent(String(filepath || ""))}`,
    preflightDownload,
    listFiles: (params = {}, options = {}) =>
      requestJson(buildFilesQuery(params), options),
    listFolders: (path = "/", options = {}) => {
      const qs = new URLSearchParams({ path: path || "/" });
      if (options && options.includeFiles) qs.set("include_files", "true");
      if (options && options.kind) qs.set("kind", options.kind);
      return requestJson(`${API.FOLDERS}?${qs.toString()}`);
    },
    createFolder: (parent, name) =>
      requestJson(API.FOLDERS, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ parent: parent || "/", name }),
      }),
    renameFolder: (path, newName) =>
      requestJson(`${API.FOLDERS}/rename`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path, new_name: newName }),
      }),
    moveFolder: (path, destinationFolder) =>
      requestJson(`${API.FOLDERS}/move`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path, destination_folder: destinationFolder }),
      }),
    deleteFolder: (path, recursive = false) =>
      requestJson(`${API.FOLDERS}/delete`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path, recursive: Boolean(recursive) }),
      }),
    renameFile: (fileId, newName) =>
      requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/rename`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ new_name: newName }),
      }),
    duplicateFile: (fileId) =>
      requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/duplicate`, {
        method: "POST",
      }),
    copyFiles: (fileIds, destinationFolder) =>
      requestJson(`${API.FILES}/copy`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          file_ids: fileIds,
          destination_folder: destinationFolder,
        }),
      }),
    verifyFiles: (fileIds, mode = "quick") =>
      requestJson(`${API.FILES}/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          file_ids: fileIds,
          mode,
        }),
      }),
    exportSubtitles: (fileId, trackIds) =>
      requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/subtitles/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          track_ids: Array.isArray(trackIds) ? trackIds : [trackIds],
        }),
      }),
    previewSplitFile: (fileId, splitConfig) =>
      requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/split/preview`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ split_config: splitConfig }),
      }),
    enqueueSplitFile: (fileId, splitConfig) =>
      requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/split`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ split_config: splitConfig }),
      }),
    previewJoinFiles: (payload) =>
      requestJson(`${API.FILES}/join/preview`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }),
    enqueueJoinFiles: (payload) =>
      requestJson(`${API.FILES}/join`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }),
    moveFiles: (fileIds, destinationFolder) =>
      requestJson(`${API.FILES}/move`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          file_ids: fileIds,
          destination_folder: destinationFolder,
        }),
      }),
    deleteFiles: (fileIds) =>
      requestJson(`${API.FILES}/delete`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ file_ids: fileIds }),
      }),
    renameOtherFile: (filepath, newName) =>
      requestJson(`${API.FILES}/other/rename`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filepath, new_name: newName }),
      }),
    moveOtherFile: (filepath, destinationFolder) =>
      requestJson(`${API.FILES}/other/move`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filepath, destination_folder: destinationFolder }),
      }),
    deleteOtherFile: (filepath) =>
      requestJson(`${API.FILES}/other/delete`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filepath }),
      }),
    getFileDetail: (fileId) => requestJson(`${API.FILES}/${encodeURIComponent(fileId)}`),
    getFileInfo: (fileId) => requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/info`),
    getFileChapters: (fileId, options = {}) =>
      requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/chapters`, options),
    parseFileChapters: (fileId, rawText, filename = null) =>
      requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/chapters/parse`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          raw_text: String(rawText ?? ""),
          filename: filename ? String(filename) : null,
        }),
      }),
    buildSceneFrameUrl: (
      fileId,
      tsMs,
      mode = SCENE_PICKER.MODE_FAST,
      videoFingerprint = ""
    ) => {
      const safeTs = Math.max(0, Math.round(Number(tsMs) || 0));
      const safeMode =
        mode === SCENE_PICKER.MODE_ACCURATE
          ? SCENE_PICKER.MODE_ACCURATE
          : SCENE_PICKER.MODE_FAST;
      const qs = new URLSearchParams({
        ts_ms: String(safeTs),
        mode: safeMode,
      });
      const fp = String(videoFingerprint || "").trim();
      if (fp) qs.set("v", fp);
      return `${API.FILES}/${encodeURIComponent(fileId)}/frame?${qs.toString()}`;
    },
    rescanFile: (fileId) =>
      requestJson(`${API.FILES}/${encodeURIComponent(fileId)}/rescan`, {
        method: "POST",
      }),
    triggerScan: (full = false) =>
      requestJson(`${API.SCAN}?full=${full ? "true" : "false"}`, {
        method: "POST",
      }),
    getJobs: () => requestJson(API.JOBS),
    createJob: (payload) =>
      requestJson(API.JOBS, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }),
    previewJobCommand: (payload) =>
      requestJson(`${API.JOBS}/preview-command`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }),
    buildAttachmentPreviewUrl: (fileId, attId, version = "") => {
      const base = `${API.FILES}/${encodeURIComponent(fileId)}/attachments/${encodeURIComponent(attId)}/preview`;
      const v = String(version ?? "").trim();
      return v ? `${base}?v=${encodeURIComponent(v)}` : base;
    },
    buildOtherFileThumbnailUrl: (relPath) => {
      const cleaned = String(relPath || "").trim().replace(/^\/+/, "");
      return `${API.FILES}/other/thumbnail?filepath=${encodeURIComponent(cleaned)}`;
    },
    cancelJob: (jobId) =>
      requestJson(`${API.JOBS}/${encodeURIComponent(jobId)}`, {
        method: "DELETE",
      }),
    deleteJobHistoryItem: (jobId) =>
      requestJson(`${API.JOBS}/history/${encodeURIComponent(jobId)}`, {
        method: "DELETE",
      }),
    clearJobHistory: () =>
      requestJson(`${API.JOBS}/history`, {
        method: "DELETE",
      }),
    previewBatchJobs: (payload) =>
      requestJson(API.JOBS_BATCH_PREVIEW, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
      }),
    enqueueBatchJobs: (payload) =>
      requestJson(API.JOBS_BATCH, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
      }),
    listTemplates: () => requestJson(API.TEMPLATES),
    createTemplate: (payload) =>
      requestJson(API.TEMPLATES, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
      }),
    updateTemplate: (templateId, payload) =>
      requestJson(`${API.TEMPLATES}/${encodeURIComponent(templateId)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
      }),
    deleteTemplate: (templateId) =>
      requestJson(`${API.TEMPLATES}/${encodeURIComponent(templateId)}`, {
        method: "DELETE",
      }),
    getInboxRules: () => requestJson(API.INBOX_RULES),
    createInboxRule: (payload) =>
      requestJson(API.INBOX_RULES, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }),
    updateInboxRule: (ruleId, payload) =>
      requestJson(`${API.INBOX_RULES}/${encodeURIComponent(ruleId)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }),
    toggleInboxRule: (ruleId, enabled) =>
      requestJson(`${API.INBOX_RULES}/${encodeURIComponent(ruleId)}/toggle`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: Boolean(enabled) }),
      }),
    deleteInboxRule: (ruleId) =>
      requestJson(`${API.INBOX_RULES}/${encodeURIComponent(ruleId)}`, {
        method: "DELETE",
      }),
    dryRunInboxRule: (ruleId) =>
      requestJson(`${API.INBOX_RULES}/${encodeURIComponent(ruleId)}/dry-run`, {
        method: "POST",
      }),
    runInboxRuleNow: (ruleId, excludedFileIds = []) =>
      requestJson(`${API.INBOX_RULES}/${encodeURIComponent(ruleId)}/run-now`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ excluded_file_ids: excludedFileIds }),
      }),
    getInboxRuleRuns: (ruleId, limit = 50) =>
      requestJson(
        `${API.INBOX_RULES}/${encodeURIComponent(ruleId)}/runs?limit=${encodeURIComponent(limit)}`
      ),
    getSettings: () => requestJson(API.SETTINGS),
    getSettingsRuntime: () => requestJson(API.SETTINGS_RUNTIME),
    getSystemMetrics: () => requestJson(API.SYSTEM_METRICS),
    updateSettings: (patch) =>
      requestJson(API.SETTINGS, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(patch || {}),
      }),
    getMaintenanceStatus: () => requestJson(`${API.MAINTENANCE}/status`),
    runMaintenanceAction: (action) =>
      requestJson(`${API.MAINTENANCE}/${encodeURIComponent(action)}`, {
        method: "POST",
      }),
    factoryReset: (payload) =>
      requestJson(API.MAINTENANCE_FACTORY_RESET, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
      }),
    getAuthStatus: () => requestJson(`${API.AUTH}/status`),
    setupAuth: (payload) =>
      requestJson(`${API.AUTH}/setup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
      }),
    login: (username, password) =>
      requestJson(`${API.AUTH}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      }),
    logout: () =>
      requestJson(`${API.AUTH}/logout`, {
        method: "POST",
      }),
    getAuthUsers: () => requestJson(`${API.AUTH}/users`),
    createAuthUser: (payload) =>
      requestJson(`${API.AUTH}/users`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
      }),
    changePassword: (currentPassword, newPassword) =>
      requestJson(`${API.AUTH}/password`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      }),
    deleteAuthUser: (userId) =>
      requestJson(`${API.AUTH}/users/${encodeURIComponent(userId)}`, {
        method: "DELETE",
      }),
    disableAuth: (password) =>
      requestJson(`${API.AUTH}/disable`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password }),
      }),
    getApiKeys: () => requestJson(`${API.AUTH}/api-keys`),
    createApiKey: (name) =>
      requestJson(`${API.AUTH}/api-keys`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name || "Default" }),
      }),
    deleteApiKey: (keyId) =>
      requestJson(`${API.AUTH}/api-keys/${encodeURIComponent(keyId)}`, {
        method: "DELETE",
      }),
    uploadExternalTrack: (kind, file, onProgress = null) =>
      new Promise((resolve, reject) => {
        if (!file) {
          reject(new Error("No file selected."));
          return;
        }
        const qs = new URLSearchParams({
          kind: String(kind || ""),
          filename: String(file.name || "track"),
        });
        const xhr = new XMLHttpRequest();
        xhr.open("POST", `${API.UPLOADS_TRACK}?${qs.toString()}`);
        xhr.setRequestHeader("Content-Type", "application/octet-stream");
        xhr.setRequestHeader("Accept", "application/json");

        xhr.upload.onprogress = (evt) => {
          if (typeof onProgress === "function" && evt.lengthComputable && evt.total > 0) {
            const pct = Math.min(100, Math.round((evt.loaded / evt.total) * 100));
            onProgress(pct, evt.loaded, evt.total);
          }
        };

        xhr.onload = () => {
          let payload = null;
          try {
            payload = JSON.parse(xhr.responseText || "null");
          } catch (_err) {
            payload = null;
          }
          if (xhr.status >= 200 && xhr.status < 300 && payload) {
            resolve(payload);
            return;
          }
          let message = `Upload failed (HTTP ${xhr.status})`;
          if (payload && typeof payload.detail === "string") {
            message = payload.detail;
          } else if (xhr.status === 413) {
            message =
              "File exceeds upload size limit (check reverse proxy client_max_body_size if behind Nginx Proxy Manager).";
          }
          const err = new Error(message);
          err.status = xhr.status;
          reject(err);
        };

        xhr.onerror = () => {
          reject(new Error("Network error while uploading file."));
        };

        xhr.send(file);
      }),
    deleteUploadedTrack: (uploadId) =>
      requestJson(`${API.UPLOADS}/${encodeURIComponent(uploadId)}`, {
        method: "DELETE",
      }),
    getPendingMediaUploads: () => requestJson(`${API.UPLOADS_MEDIA}/pending`),
    initMediaUpload: (payload) =>
      requestJson(`${API.UPLOADS_MEDIA}/init`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
      }),
    getMediaUploadStatus: (sessionId) =>
      requestJson(`${API.UPLOADS_MEDIA}/${encodeURIComponent(sessionId)}`),
    completeMediaUpload: (sessionId) =>
      requestJson(`${API.UPLOADS_MEDIA}/${encodeURIComponent(sessionId)}/complete`, {
        method: "POST",
      }),
    cancelMediaUpload: (sessionId) =>
      requestJson(`${API.UPLOADS_MEDIA}/${encodeURIComponent(sessionId)}`, {
        method: "DELETE",
      }),
    shouldUseFetchForMediaUpload: (
      userAgent = typeof navigator !== "undefined" ? String(navigator.userAgent || "") : "",
      hasFetch = typeof fetch === "function"
    ) => {
      if (!hasFetch) return false;
      const ua = String(userAgent || "");
      // Every browser on iOS / iPadOS (Safari, CriOS, FxiOS, EdgiOS, WKWebView) uses WebKit.
      if (/iphone|ipad|ipod/i.test(ua)) return true;
      // macOS / iPadOS desktop-mode Safari uses WebKit without Chrome/Chromium/Edge/Firefox tokens.
      return (
        (/safari/i.test(ua) || /applewebkit/i.test(ua)) &&
        !/chrome|chromium|android|edg|firefox/i.test(ua)
      );
    },
    computeMediaChunkFetchTimeoutMs: (bodySizeBytes) => {
      const minMs = TIMINGS_MS.MEDIA_UPLOAD_FETCH_MIN_TIMEOUT;
      const maxMs = TIMINGS_MS.MEDIA_UPLOAD_FETCH_MAX_TIMEOUT;
      const minRate = MEDIA_UPLOAD.FETCH_MIN_RATE_BYTES_PER_SEC;
      const size = Math.max(0, Number(bodySizeBytes || 0));
      const estimatedMs = minRate > 0 ? Math.ceil((size / minRate) * 1000) : minMs;
      return Math.min(maxMs, Math.max(minMs, estimatedMs));
    },
    uploadMediaChunk: (sessionId, offset, body, { onProgress, onXhr } = {}) => {
      const url = `${API.UPLOADS_MEDIA}/${encodeURIComponent(sessionId)}/chunk?offset=${encodeURIComponent(offset)}`;
      const bodySize =
        (body && typeof body.byteLength === "number" ? body.byteLength : null) ??
        (body && typeof body.size === "number" ? body.size : 0);

      const formatChunkHttpError = (status, payload) => {
        if (payload && typeof payload.detail === "string" && payload.detail) {
          return payload.detail;
        }
        if (status === 413) {
          return "Chunk rejected by server/proxy (HTTP 413) — lower Chunk Size in Settings → Uploads & Transfers or raise client_max_body_size in your reverse proxy.";
        }
        return `Chunk upload failed (HTTP ${status})`;
      };

      // Route ALL WebKit browsers (macOS Safari + all iOS/iPadOS browsers) through FetchLoader
      // to bypass WebKit's XMLHttpRequest + upload.onprogress readyState=3 hang bug.
      const useFetch = global.MKVForgeApi.shouldUseFetchForMediaUpload();

      if (useFetch) {
        const fetchTimeoutMs = global.MKVForgeApi.computeMediaChunkFetchTimeoutMs(bodySize);
        return new Promise((resolve, reject) => {
          const controller =
            typeof AbortController === "function" ? new AbortController() : null;
          let timedOut = false;
          let abortedByCaller = false;
          const timerId = controller
            ? setTimeout(() => {
                timedOut = true;
                controller.abort();
              }, fetchTimeoutMs)
            : null;
          if (typeof onXhr === "function" && controller) {
            onXhr({
              abort() {
                abortedByCaller = true;
                controller.abort();
              },
            });
          }

          const sendFetch = async () => {
            // Safari/WebKit requires an in-memory ArrayBuffer (not a disk-backed File.slice Blob)
            // for reliable fetch() chunk uploads; scoping it here ensures immediate GC after send.
            const fetchBody =
              body && typeof body.arrayBuffer === "function"
                ? await body.arrayBuffer()
                : body;
            if (abortedByCaller) {
              const err = new Error("Upload paused or cancelled.");
              err.aborted = true;
              throw err;
            }
            return fetch(url, {
              method: "POST",
              credentials: "same-origin",
              headers: {
                "Content-Type": "application/octet-stream",
                Accept: "application/json",
              },
              body: fetchBody,
              signal: controller ? controller.signal : undefined,
            });
          };

          sendFetch()
            .then(async (res) => {
              if (timerId !== null) clearTimeout(timerId);
              let payload = null;
              try {
                payload = JSON.parse((await res.text()) || "null");
              } catch (_err) {
                payload = null;
              }
              if (res.ok && payload) {
                if (typeof onProgress === "function") {
                  onProgress(bodySize, bodySize);
                }
                resolve(payload);
                return;
              }
              const err = new Error(formatChunkHttpError(res.status, payload));
              err.status = res.status;
              err.payload = payload;
              reject(err);
            })
            .catch((fetchErr) => {
              if (timerId !== null) clearTimeout(timerId);
              if (abortedByCaller) {
                const err = new Error("Upload paused or cancelled.");
                err.aborted = true;
                reject(err);
                return;
              }
              if (timedOut) {
                const err = new Error("Chunk upload timed out.");
                err.status = 408;
                err.transient = true;
                reject(err);
                return;
              }
              const err = new Error(
                (fetchErr && fetchErr.message) || "Network error while uploading chunk."
              );
              err.status = 0;
              err.transient = true;
              reject(err);
            });
        });
      }

      // Chromium / Gecko: XMLHttpRequest with intra-chunk progress + inactivity stall watchdog
      // (resets whenever bytes advance so slow legitimate links never hit a fixed total cap).
      return new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        let settled = false;
        let stalledOut = false;
        let lastLoadedBytes = -1;
        let stallTimerId = null;

        const clearStallTimer = () => {
          if (stallTimerId !== null) {
            clearTimeout(stallTimerId);
            stallTimerId = null;
          }
        };

        const armStallTimer = () => {
          clearStallTimer();
          stallTimerId = setTimeout(() => {
            if (settled) return;
            stalledOut = true;
            try {
              xhr.abort();
            } catch (_err) {
              // Ignore abort errors on already-closed XHR
            }
          }, TIMINGS_MS.MEDIA_UPLOAD_STALL_TIMEOUT);
        };

        if (typeof onXhr === "function") onXhr(xhr);
        xhr.open("POST", url, true);
        xhr.setRequestHeader("Content-Type", "application/octet-stream");
        xhr.setRequestHeader("Accept", "application/json");

        xhr.upload.onprogress = (evt) => {
          if (evt && Number(evt.loaded) > lastLoadedBytes) {
            lastLoadedBytes = Number(evt.loaded);
            armStallTimer();
          }
          if (typeof onProgress === "function") {
            onProgress(evt.loaded, evt.total || bodySize || 0);
          }
        };

        xhr.onload = () => {
          if (settled) return;
          settled = true;
          clearStallTimer();
          let payload = null;
          try {
            payload = JSON.parse(xhr.responseText || "null");
          } catch (_err) {
            payload = null;
          }
          if (xhr.status >= 200 && xhr.status < 300 && payload) {
            resolve(payload);
            return;
          }
          const err = new Error(formatChunkHttpError(xhr.status, payload));
          err.status = xhr.status;
          err.payload = payload;
          reject(err);
        };

        xhr.onerror = () => {
          if (settled) return;
          settled = true;
          clearStallTimer();
          const err = new Error("Network error while uploading chunk.");
          err.status = 0;
          err.transient = true;
          reject(err);
        };

        xhr.ontimeout = () => {
          if (settled) return;
          settled = true;
          clearStallTimer();
          const err = new Error("Chunk upload timed out.");
          err.status = 408;
          err.transient = true;
          reject(err);
        };

        xhr.onabort = () => {
          if (settled) return;
          settled = true;
          clearStallTimer();
          if (stalledOut) {
            const err = new Error("Chunk upload stalled with no progress.");
            err.status = 408;
            err.transient = true;
            reject(err);
            return;
          }
          const err = new Error("Upload paused or cancelled.");
          err.aborted = true;
          reject(err);
        };

        armStallTimer();
        xhr.send(body);
      });
    },
    generateTestMedia: (payload) =>
      requestJson(API.TOOLS_GENERATE_TEST_MEDIA, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload || {}),
        timeoutMs: TIMINGS_MS.TEST_MEDIA_REQUEST_TIMEOUT,
      }),
  });
})(window);
