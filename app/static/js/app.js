/* Alpine.js application controller for MKV Forge (Phases 5 & 6). */

(function attachAppController(global) {
  const C = global.MKVForgeConstants;
  const Api = global.MKVForgeApi;
  const Fmt = global.MKVForgeFormatters;
  const Ed = global.MKVForgeEditor;
  const FocusManager = global.MKVForgeFocusManager || null;
  const Ch = global.MKVForgeChapters || null;
  const ChCtrl = global.MKVForgeChaptersController || {
    createMethods: () => ({}),
  };
  const SJ = global.MKVForgeSplitJoin || null;
  const SJCtrl = global.MKVForgeSplitJoinController || {
    createMethods: () => ({}),
  };
  const InboxCtrl = global.MKVForgeInboxController || {
    createMethods: () => ({
      loadInboxRules: () => Promise.resolve(),
      closeInboxRuleModal() {
        this.inboxRuleModal = null;
      },
      closeInboxDryRunModal() {
        this.inboxDryRunModal = null;
      },
      closeInboxRunsModal() {
        this.inboxRunsModal = null;
      },
      closeInboxDeleteModal() {
        this.inboxDeleteModal = null;
      },
      openInboxRuleEditorForFolder: () => Promise.resolve(),
      openTemplatesSettingsSection() {},
      inboxRuleDraftEffectiveSummary: () => ({
        label: "Replace in place",
        deleteOriginal: false,
        isOverride: false,
      }),
    }),
  };
  const TemplatesCtrl = global.MKVForgeTemplatesController || {
    createMethods: () => ({
      closeTemplateModal() {
        this.templateModal = null;
      },
      closeTemplateDeleteModal() {
        this.templateDeleteModal = null;
      },
      openTemplateEditor() {},
      templateUsageCount: () => 0,
      templateUsageRules: () => [],
      templateUsageTooltip: () => "",
      openAutomationSettingsSection() {},
      templateSummaryChips: () => [],
    }),
  };
  const SystemMetricsCtrl = global.MKVForgeSystemMetricsController || {
    createMethods: () => ({
      isSystemMetricsBusy: () => false,
      stopSystemMetricsPolling() {},
      loadSystemMetrics: () => Promise.resolve(),
      syncSystemMetricsPolling() {},
      metricsCpuBars: () => ({
        appWidthPct: 0,
        otherWidthPct: 0,
        freeWidthPct: 100,
        hostWidthPct: 0,
        showSeam: false,
      }),
      metricsRamBars: () => ({
        appWidthPct: 0,
        otherWidthPct: 0,
        freeWidthPct: 100,
        hostWidthPct: 0,
        showSeam: false,
      }),
      metricsCpuPressureLevel: () => "normal",
      metricsRamPressureLevel: () => "normal",
      metricsCpuOtherBarClass: () => "bg-ink-secondary/60",
      metricsRamOtherBarClass: () => "bg-ink-secondary/60",
      metricsCpuTextClass: () => "text-ink-primary",
      metricsRamTextClass: () => "text-ink-primary",
      metricsHostCpuHigh: () => false,
      metricsHostRamHigh: () => false,
      metricsCpuLabel: () => "CPU —",
      metricsCpuTooltip: () => "",
      metricsRamLabel: () => "RAM —",
      metricsRamTooltip: () => "",
      metricsEnginePillLabel: () => "",
      metricsScratchLabel: () => "",
    }),
  };
  const UploadCtrl = global.MKVForgeUploadController || {
    loadConflictPolicyPreference: () => "auto_rename",
    saveConflictPolicyPreference: () => {},
    createMethods: () => ({
      hasActiveMediaUploads: () => false,
      remoteActiveUploads: () => [],
      interruptedUploads: () => [],
      hasRemoteActiveUploads: () => false,
      hasInterruptedUploads: () => false,
      remoteActiveUploadSummary: () => ({
        count: 0,
        totalBytes: 0,
        uploadedBytes: 0,
        percent: 0,
      }),
      showUploadActivityWidget: () => false,
      isPlainHttpUploadWarningVisible: () => false,
      uploadSummary: () => ({
        totalCount: 0,
        activeCount: 0,
        queuedCount: 0,
        pausedCount: 0,
        doneCount: 0,
        failedCount: 0,
        skippedCount: 0,
        totalBytes: 0,
        uploadedBytes: 0,
        percent: 0,
        speedBps: 0,
        etaSec: null,
      }),
      uploadAutomationRuleForFolder: () => null,
      formatUploadSpeed: () => "",
      formatUploadEta: () => "",
      openUploadDrawer() {},
      closeUploadDrawer() {
        this.uploadDrawerOpen = false;
      },
      setUploadConflictPolicy() {},
      openUploadFilePicker() {},
      onUploadInputChange() {},
      onLibraryDragEnter() {},
      onLibraryDragOver() {},
      onLibraryDragLeave() {},
      onLibraryDrop() {},
      onFolderTileDragEnter() {},
      onFolderTileDragOver() {},
      onFolderTileDragLeave() {},
      onFolderTileDrop() {},
      loadPendingMediaUploads: () => Promise.resolve(),
      discardPendingMediaUpload: () => Promise.resolve(),
      pauseUploadItem() {},
      resumeUploadItem() {},
      retryUploadItem() {},
      cancelUploadItem: () => Promise.resolve(),
      clearFinishedUploads() {},
      handleUploadNetworkOffline() {},
      handleUploadNetworkOnline() {},
      handleUploadAuthExpired() {},
    }),
  };
  const FT = global.MKVForgeFolderTree;
  const TS = global.MKVForgeToastStack;
  const NavHistory = global.MKVForgeNavHistory || null;
  const JL = global.MKVForgeJobLanes || null;
  const PP = global.MKVForgePlaybackProfile || {
    PRESETS: [],
    CODEC_OPTIONS: [],
    CHANNEL_CAP_OPTIONS: [],
    PREFERRED_TARGET_OPTIONS: [],
    getPresetById: () => null,
    createProfileDraftFromSettings: () => ({
      preset: "neutral",
      supportedCodecs: [],
      maxChannels: 6,
      preferredCodec: "eac3",
      customOpen: false,
    }),
    applyPresetToDraft: (d) => d,
    toggleCodecInDraft: (d) => d,
    formatChannelCapLabel: () => "5.1",
    formatProfileSummary: () => "Not configured",
    buildSettingsPatchFromDraft: () => ({
      playback_profile_preset: "neutral",
      playback_supported_codecs: [],
    }),
  };
  const Charts = global.MKVForgeCharts || {
    buildPieSlices: () => [],
    renderPieSvg: () => "",
    patchPieSvg: () => false,
  };
  const TM = global.MKVForgeTestMedia || {
    createTestMediaDraft: () => ({
      outputMode: "video",
      codec: "eac3",
      layout: "5.1",
      container: "mkv",
      bitrate: "640k",
      signalType: "tones",
      destinationDir: "/",
      filename: "MKVForge_Test_EAC3_5.1.mkv",
      filenameEdited: false,
      advancedOpen: false,
    }),
    applyTestMediaPreset: (d) => d,
    buildDefaultTestFilename: () => "MKVForge_Test_EAC3_5.1.mkv",
    getAllowedContainers: () => ["mkv"],
    getBitrateConfig: () => ({ options: ["640k"], defaultBitrate: "640k" }),
    resolveProfileRecommendedSpec: () => null,
    detectMatchingPresetId: () => null,
    evaluateTestMediaConfig: () => ({
      valid: true,
      blockReason: null,
      warnings: [],
      summary: "",
      effectiveContainer: "mkv",
      effectiveBitrate: "640k",
      channels: 6,
      estimatedDurationSec: 16.5,
    }),
    buildTestMediaPayload: (d) => d,
  };
  const Batch = global.MKVForgeBatch || {
    createDefaultBatchRule: () => ({}),
    cloneBatchRule: (r) => r || {},
    formatPlanStageBadge: () => ({ label: "Pending", statusClass: "ui-tag" }),
  };
  const Theme = global.MKVForgeTheme || {
    normalizeThemeMode: (m) => m || "dark",
    normalizeAccentColor: (a) => a || "blue",
    normalizeFontScale: (s) => Number(s) || 100,
    resolveEffectiveTheme: (m) => (m === "light" ? "light" : "dark"),
    loadStoredThemePrefs: () => ({ mode: "dark", accent: "blue", fontScale: 100 }),
    applyFontScale: (s) => Number(s) || 100,
    applyTheme: () => ({ mode: "dark", accent: "blue", effective: "dark" }),
    bindSystemThemeListener: () => null,
  };
  const I18n = global.MKVForgeI18n || {
    DEFAULT_LOCALE: "en",
    normalizeLocale: () => "en",
    t: (key, _loc, fallback) => fallback || key,
  };
  const PR = global.MKVForgePullRefresh || {
    createPullRefreshState: () => ({
      tracking: false,
      pulling: false,
      refreshing: false,
      startX: 0,
      startY: 0,
      distancePx: 0,
      progress: 0,
      ready: false,
      rotationDeg: 0,
    }),
    isInteractiveOrScrollableTarget: () => false,
    shouldStartPull: () => false,
    shouldCancelForHorizontal: () => false,
    computePullMetrics: () => ({
      distancePx: 0,
      progress: 0,
      ready: false,
      rotationDeg: 0,
    }),
  };
  const LR = global.MKVForgeLibraryReturn || {
    normalizeOffset: (v) => {
      const n = Number(v);
      return Number.isFinite(n) && n >= 0 ? Math.round(n) : 0;
    },
    normalizeHash: (h) => (typeof h === "string" ? h.trim() : ""),
    isLibraryHash: (h) =>
      typeof h === "string" &&
      (h.trim() === "#/library" || h.trim().startsWith("#/library?")),
    hashesMatch: (a, b) =>
      typeof a === "string" && typeof b === "string" && a.trim() === b.trim(),
    createOriginSnapshot: (input) =>
      input && input.hash
        ? {
            hash: String(input.hash).trim(),
            page: Math.max(1, parseInt(String(input.page || 1), 10) || 1),
            view:
              input.view === C.LIBRARY_VIEWS.LIST
                ? C.LIBRARY_VIEWS.LIST
                : C.LIBRARY_VIEWS.DIR,
            folder: input.folder || C.FOLDER_TREE.ROOT_PATH,
            scrollTop: Math.max(0, Math.round(Number(input.scrollTop) || 0)),
            windowScrollY: Math.max(
              0,
              Math.round(Number(input.windowScrollY) || 0)
            ),
            fileId: input.fileId || null,
          }
        : null,
    saveOrigin: (snapshot) => snapshot || null,
    loadOrigin: () => null,
    clearOrigin: () => {},
    applyScrollPosition: ({ container, win, scrollTop, windowScrollY } = {}) => {
      if (container) container.scrollTop = Math.max(0, Number(scrollTop) || 0);
      if (win && typeof win.scrollTo === "function") {
        win.scrollTo(0, Math.max(0, Number(windowScrollY) || 0));
      }
      return { appliedContainer: Boolean(container), appliedWindow: Boolean(win), needsRetry: false };
    },
  };

  const VALID_SORTS = new Set(Object.values(C.SORT_FIELDS));
  const VALID_ORDERS = new Set(Object.values(C.SORT_ORDERS));

  function parseRouteFromHash(rawHash) {
    const cleaned = String(rawHash || "").replace(/^#\/?/, "");
    const [pathPart, queryPart = ""] = cleaned.split("?");
    const parts = (pathPart || "").split("/").filter(Boolean);
    const segment = (parts[0] || "").toLowerCase();
    const params = new URLSearchParams(queryPart);

    let route = C.ROUTES.DASHBOARD;
    let editorFileId = null;

    if (segment === C.ROUTES.LIBRARY) {
      route = C.ROUTES.LIBRARY;
    } else if (segment === C.ROUTES.JOBS) {
      route = C.ROUTES.JOBS;
    } else if (segment === C.ROUTES.SETTINGS) {
      route = C.ROUTES.SETTINGS;
    } else if (segment === C.ROUTES.EDITOR && parts[1]) {
      const parsedId = parseInt(parts[1], 10);
      if (Number.isFinite(parsedId) && parsedId >= 1) {
        route = C.ROUTES.EDITOR;
        editorFileId = parsedId;
      }
    }

    const legacyFilter = params.get("filter") || "";
    const needsConversion =
      params.get("needs_conversion") === "1" ||
      legacyFilter === C.FILTERS.NEEDS_CONVERSION;
    let noDolby =
      params.get("no_dolby") === "1" || legacyFilter === C.FILTERS.NO_DOLBY;
    const hasMetadata =
      params.get("has_metadata") === "1" ||
      legacyFilter === C.FILTERS.HAS_METADATA;
    let audioType = params.get("audio") || "";
    const audioCodec = params.get("audio_codec") || "";
    const videoCodec = params.get("video_codec") || "";
    const resolution = params.get("resolution") || "";
    const dynamicRange = params.get("dynamic_range") || "";
    const audioChannels = params.get("audio_channels") || "";
    const audioLanguage = params.get("audio_language") || "";
    const noSubtitles = params.get("no_subtitles") === "1";

    if (legacyFilter === C.FILTERS.AAC51_ONLY) {
      noDolby = true;
      if (!audioType) audioType = "AAC 5.1";
    }

    const sortParam = params.get("sort") || C.SORT_FIELDS.FILENAME;
    const sort = VALID_SORTS.has(sortParam)
      ? sortParam
      : C.SORT_FIELDS.FILENAME;

    const orderParam = params.get("order") || C.SORT_ORDERS.ASC;
    const order = VALID_ORDERS.has(orderParam)
      ? orderParam
      : C.SORT_ORDERS.ASC;

    const parsedPage = parseInt(params.get("page") || "", 10);
    const page =
      Number.isFinite(parsedPage) && parsedPage >= C.PAGINATION.DEFAULT_PAGE
        ? parsedPage
        : C.PAGINATION.DEFAULT_PAGE;

    const rawView = (params.get("view") || "").toLowerCase();
    let view = null;
    if (rawView === C.LIBRARY_VIEWS.DIR || rawView === C.LIBRARY_VIEWS.LIST) {
      view = rawView;
    }

    return {
      route,
      editorFileId,
      view,
      needsConversion,
      noDolby,
      hasMetadata,
      audioType,
      audioCodec,
      videoCodec,
      resolution,
      dynamicRange,
      audioChannels,
      audioLanguage,
      noSubtitles,
      folder: params.get("folder") || "",
      q: params.get("q") || "",
      sort,
      order,
      page,
    };
  }

  function buildHash(state) {
    if (state.route === C.ROUTES.EDITOR && state.editorFileId) {
      return `#/${C.ROUTES.EDITOR}/${state.editorFileId}`;
    }
    if (state.route === C.ROUTES.LIBRARY) {
      const qs = new URLSearchParams();
      if (state.view && state.view !== C.LIBRARY_VIEWS.DIR) {
        qs.set("view", state.view);
      }
      if (state.needsConversion) qs.set("needs_conversion", "1");
      if (state.noDolby) qs.set("no_dolby", "1");
      if (state.hasMetadata) qs.set("has_metadata", "1");
      if (state.audioType && state.audioType.trim()) {
        qs.set("audio", state.audioType.trim());
      }
      if (state.audioCodec && state.audioCodec.trim()) {
        qs.set("audio_codec", state.audioCodec.trim());
      }
      if (state.videoCodec && state.videoCodec.trim()) {
        qs.set("video_codec", state.videoCodec.trim());
      }
      if (state.resolution && state.resolution.trim()) {
        qs.set("resolution", state.resolution.trim());
      }
      if (state.dynamicRange && state.dynamicRange.trim()) {
        qs.set("dynamic_range", state.dynamicRange.trim());
      }
      if (state.audioChannels && state.audioChannels.trim()) {
        qs.set("audio_channels", state.audioChannels.trim());
      }
      if (state.audioLanguage && state.audioLanguage.trim()) {
        qs.set("audio_language", state.audioLanguage.trim());
      }
      if (state.noSubtitles) {
        qs.set("no_subtitles", "1");
      }
      if (state.folder) qs.set("folder", state.folder);
      if (state.q && state.q.trim()) qs.set("q", state.q.trim());
      if (state.sort && state.sort !== C.SORT_FIELDS.FILENAME) {
        qs.set("sort", state.sort);
      }
      if (state.order && state.order !== C.SORT_ORDERS.ASC) {
        qs.set("order", state.order);
      }
      if (state.page && state.page > C.PAGINATION.DEFAULT_PAGE) {
        qs.set("page", String(state.page));
      }
      const query = qs.toString();
      return query ? `#/library?${query}` : "#/library";
    }
    if (state.route === C.ROUTES.JOBS) {
      return "#/jobs";
    }
    if (state.route === C.ROUTES.SETTINGS) {
      return "#/settings";
    }
    return "#/dashboard";
  }

  function loadStoredLibraryView() {
    try {
      const saved = window.localStorage.getItem(C.STORAGE_KEYS.LIBRARY_VIEW);
      if (saved === C.LIBRARY_VIEWS.LIST || saved === C.LIBRARY_VIEWS.DIR) {
        return saved;
      }
    } catch (_err) {
      // Ignore storage errors in restricted contexts
    }
    return C.LIBRARY_VIEWS.DIR;
  }

  function loadStoredFolderLayout() {
    try {
      const saved = window.localStorage.getItem(C.STORAGE_KEYS.FOLDER_LAYOUT);
      if (
        saved === C.FOLDER_LAYOUTS.LIST ||
        saved === C.FOLDER_LAYOUTS.GRID
      ) {
        return saved;
      }
    } catch (_err) {
      // Ignore storage errors in restricted contexts
    }
    return C.FOLDER_LAYOUTS.LIST;
  }

  function loadStoredDashStorageLens() {
    const lenses = C.DASHBOARD_LENSES || {};
    try {
      const saved = window.localStorage.getItem(C.STORAGE_KEYS.DASH_STORAGE_LENS);
      if (
        saved === lenses.STORAGE_CODEC ||
        saved === lenses.STORAGE_RESOLUTION ||
        saved === lenses.STORAGE_CONTAINER
      ) {
        return saved;
      }
    } catch (_err) {
      // Ignore storage errors in restricted contexts
    }
    return lenses.STORAGE_DEFAULT || "codec";
  }

  function loadStoredDashAudioLens() {
    const lenses = C.DASHBOARD_LENSES || {};
    try {
      const saved = window.localStorage.getItem(C.STORAGE_KEYS.DASH_AUDIO_LENS);
      if (
        saved === lenses.AUDIO_CODECS ||
        saved === lenses.AUDIO_CHANNELS ||
        saved === lenses.AUDIO_LANGUAGES
      ) {
        return saved;
      }
    } catch (_err) {
      // Ignore storage errors in restricted contexts
    }
    return lenses.AUDIO_DEFAULT || "codecs";
  }

  function computeContextMenuPosition(event, menuHeightPx) {
    const cfg = C.CONTEXT_MENU;
    const vw = window.innerWidth || 1024;
    const vh = window.innerHeight || 768;
    const isPointerContext = Boolean(event && event.type === "contextmenu");

    let left = cfg.VIEWPORT_MARGIN_PX;
    let top = cfg.VIEWPORT_MARGIN_PX;

    if (isPointerContext) {
      left = Number(event.clientX || 0);
      top = Number(event.clientY || 0);
    } else if (event && event.currentTarget && event.currentTarget.getBoundingClientRect) {
      const rect = event.currentTarget.getBoundingClientRect();
      left = rect.right - cfg.MENU_WIDTH_PX;
      top = rect.bottom + cfg.TRIGGER_GAP_PX;
      if (top + menuHeightPx + cfg.VIEWPORT_MARGIN_PX > vh) {
        top = rect.top - menuHeightPx - cfg.TRIGGER_GAP_PX;
      }
    }

    const maxLeft = Math.max(
      cfg.VIEWPORT_MARGIN_PX,
      vw - cfg.MENU_WIDTH_PX - cfg.VIEWPORT_MARGIN_PX
    );
    const maxTop = Math.max(
      cfg.VIEWPORT_MARGIN_PX,
      vh - menuHeightPx - cfg.VIEWPORT_MARGIN_PX
    );

    return {
      left: Math.round(Math.min(Math.max(left, cfg.VIEWPORT_MARGIN_PX), maxLeft)),
      top: Math.round(Math.min(Math.max(top, cfg.VIEWPORT_MARGIN_PX), maxTop)),
    };
  }

  global.mkvForgeApp = function mkvForgeApp() {
    return {
      // Exposed helpers for Alpine templates
      C,
      Fmt,
      Ed,
      FT,
      PP,
      TM,
      Ch,
      SJ,
      Theme,
      I18n,

      t(key, fallback = "") {
        return I18n.t(
          key,
          (this.userSettings && this.userSettings.language) || I18n.DEFAULT_LOCALE,
          fallback
        );
      },

      // Navigation & hash route state
      route: C.ROUTES.DASHBOARD,
      lastLibraryHash: "#/library",
      _libraryReturnState: LR.loadOrigin(),
      _pendingLibraryScrollRestore: null,
      _scrollRestoreTimer: null,
      _lastLoadedLibraryHash: null,
      scanMenuOpen: false,

      // Toast notification
      toasts: [],
      _toastSeq: 0,
      _toastTimers: {},

      // Persistent user settings (hydrated from /api/settings & /api/dashboard)
      userSettings: { ...C.DEFAULT_USER_SETTINGS },
      processingRuntime: null,
      settingsSaving: false,
      settingsModalOpen: false,
      activeSettingsSection: C.SETTINGS_SECTIONS.APPEARANCE,
      mobileSettingsSection: C.SETTINGS_SECTIONS.APPEARANCE,
      _lastNonSettingsRoute: C.ROUTES.DASHBOARD,

      // Phase 13 Local Authentication & First-Run Onboarding state
      authReady: false,
      authMode: C.AUTH_MODES.UNCONFIGURED,
      authAuthenticated: true,
      authNeedsSetup: false,
      authUser: null,
      authUsers: [],
      authUsersLoading: false,
      apiKeys: [],
      apiKeysLoading: false,
      newApiKeyName: "",
      createdApiKeyModal: null,
      apiKeyCopied: false,
      authBusy: false,
      authError: null,
      authExpiredNotice: false,
      _authRecoveryPromise: null,
      onboardingStep: "choice", // Legacy compat
      onboardingActive: false,
      onboardingWizardStep: C.ONBOARDING.STEP_ACCESS,
      onboardingDirection: C.ONBOARDING.DIR_FORWARD,
      onboardingAuthChoice: C.ONBOARDING.AUTH_CHOICE_LOCAL,
      onboardingStoragePath: null,
      onboardingStorageWritable: true,
      onboardingProfileDraft: PP.createProfileDraftFromSettings(C.DEFAULT_USER_SETTINGS),
      settingsProfileDraft: PP.createProfileDraftFromSettings(C.DEFAULT_USER_SETTINGS),
      onboardingForm: { username: "", display_name: "", password: "", confirmPassword: "" },
      loginForm: { username: "", password: "" },
      upgradeAuthOpen: false,
      upgradeAuthForm: { username: "", display_name: "", password: "", confirmPassword: "" },
      newUserForm: { username: "", display_name: "", password: "" },
      changePasswordForm: { currentPassword: "", newPassword: "", confirmPassword: "" },
      disableAuthOpen: false,
      disableAuthPassword: "",
      logoutConfirmOpen: false,
      visiblePasswords: {},

      isPasswordVisible(fieldKey) {
        return Boolean(this.visiblePasswords[fieldKey]);
      },

      togglePasswordVisible(fieldKey) {
        this.visiblePasswords = {
          ...this.visiblePasswords,
          [fieldKey]: !this.visiblePasswords[fieldKey],
        };
      },

      // Storage, cache & database maintenance state (Screen 5: #/settings)
      maintenanceStatus: null,
      maintenanceLoading: false,
      maintenanceError: null,
      maintenanceBusyAction: null,
      factoryResetModalOpen: false,
      factoryResetBusy: false,
      factoryResetError: null,
      factoryResetPassword: "",
      factoryResetConfirmText: "",

      // Dashboard state
      dashboardLoading: true,
      dashboardError: null,
      dashStorageLens: loadStoredDashStorageLens(),
      dashAudioLens: loadStoredDashAudioLens(),
      dashboard: {
        app_name: C.APP.NAME,
        app_version: C.APP.VERSION,
        stats: {
          total_files: 0,
          aac51_only: 0,
          has_metadata: 0,
          has_metadata_bytes: 0,
          needs_conversion: 0,
          needs_conversion_bytes: 0,
          untagged_audio: 0,
          untagged_audio_bytes: 0,
          no_subtitles: 0,
          with_subtitles: 0,
          playback_profile_configured: false,
          playback_profile_preset: "neutral",
          playback_profile_label: "Not Configured",
          last_scan_at: null,
          last_scan_status: null,
        },
        analytics: {
          storage: {
            disk_total_bytes: 0,
            disk_used_bytes: 0,
            disk_free_bytes: 0,
            mkv_bytes: 0,
            mkv_count: 0,
            mp4_bytes: 0,
            mp4_count: 0,
            media_bytes: 0,
            other_used_bytes: 0,
          },
          storage_by_codec: [],
          storage_by_resolution: [],
          total_audio_tracks: 0,
          audio_codecs: [],
          audio_channels: [],
          audio_languages: [],
          resolutions: [],
          video_codecs: [],
          dynamic_ranges: [],
        },
        scan_running: false,
        recent_activity: [],
      },
      hoveredStorageKey: null,
      hoveredAudioKey: null,

      // Library browser & Explorer state
      libraryView: loadStoredLibraryView(),
      folderLayout: loadStoredFolderLayout(),
      currentDir: C.FOLDER_TREE.ROOT_PATH,
      subfolders: [],
      otherFiles: [],
      folderCounts: {},
      selectedFileIds: [],
      mobileSelectMode: false,
      folderBarMenuOpen: false,
      bulkActionsMenuOpen: false,
      contextMenu: null,
      libraryLoading: false,
      libraryError: null,
      _pendingLibraryReload: false,
      files: [],
      folders: [],
      audioTypes: [],
      facets: {
        aac51_only: 0,
        has_metadata: 0,
        no_dolby: 0,
        needs_conversion: 0,
        audio_types: [],
      },
      totalFiles: 0,
      totalPages: 0,
      needsConversion: false,
      noDolby: false,
      hasMetadata: false,
      audioType: "",
      audioCodec: "",
      videoCodec: "",
      resolution: "",
      dynamicRange: "",
      audioChannels: "",
      audioLanguage: "",
      noSubtitles: false,
      searchQuery: "",
      appliedSearchQuery: "",
      sortField: C.SORT_FIELDS.FILENAME,
      sortOrder: C.SORT_ORDERS.ASC,
      page: C.PAGINATION.DEFAULT_PAGE,
      limit: C.PAGINATION.DEFAULT_LIMIT,
      highlightedFileId: null,
      rescanningIds: {},
      thumbLoadErrors: {},
      otherThumbLoadErrors: {},
      _searchTimer: null,
      _libraryRequestSeq: 0,
      _loadedLibraryFolderScope: null,
      _libraryChangedTimer: null,
      _pendingLibraryFocus: null,
      _pendingFileFocusId: null,
      _fileFocusTimer: null,
      _jobFolderNavSeq: 0,

      // File Editor state (Screen 3: #/files/{id})
      editorFileId: null,
      editorLoading: false,
      editorError: null,
      editorConflictMessage: null,
      editorExternalChange: null,
      editorFile: null,
      editor: null,
      editorSubmitting: false,
      editorRescanning: false,
      editorDiscardConfirmOpen: false,

      // Unified + Add / Convert Track menu, Convert Audio modal & Import External Track modal
      addAudioMenuOpen: false,
      addAudioModalOpen: false,
      addAudioDraft: null,
      importTrackModal: null,
      addAttachmentModal: null,
      cliPreview: { open: false, loading: false, error: null, data: null },
      _cliPreviewTimer: null,
      _cliPreviewReqSeq: 0,
      _lastCliPreviewFingerprint: "",
      chaptersModal: null,
      splitModal: null,
      joinModal: null,
      splitJoinConfirmModal: null,
      _pendingOpenChaptersFileId: null,

      // Unified Folder Tree Picker modal state (Save As / Move Files / Move Folder / Browse)
      folderPickerOpen: false,
      folderPickerPurpose: "save_as",
      folderPickerTitle: "Choose Destination Folder",
      folderPickerConfirmLabel: "Select Folder",
      folderPickerContext: null,
      folderPickerSubmitting: false,
      folderTree: null,

      // File/Folder Rename, Delete, New Folder, Cancel Job & Media Info modal state
      renameModal: null,
      deleteModal: null,
      newFolderModal: null,
      cancelJobModal: null,
      infoModal: null,
      verifyModal: null,
      exportingSubtitleFileIds: {},

      // Mobile Pull-to-Refresh gesture state
      pullRefresh: PR.createPullRefreshState(),

      // Phase 16: Speaker & Audio System Test Generator modal state
      testMediaModalOpen: false,
      testMediaDraft: null,
      testMediaBusy: false,
      testMediaError: null,
      testMediaResult: null,

      // Phase 18: Batch Studio & Reusable Templates modal state
      batchModal: null,
      batchTemplates: [],
      _batchPreviewTimer: null,
      _batchPreviewSeq: 0,

      // Phase 19: Watch-Folder Auto-Processing (Inbox Rules) state
      inboxState: {
        loaded: false,
        loading: false,
        error: null,
        rules: [],
        watchMode: "watch",
        watcherActive: false,
        runningRuleId: null,
      },
      inboxRuleModal: null,
      inboxDryRunModal: null,
      inboxRunsModal: null,
      inboxDeleteModal: null,
      templateModal: null,
      templateDeleteModal: null,

      // System & Engine Telemetry state (Host Total vs. MKV Forge)
      systemMetrics: null,
      systemMetricsLoaded: false,
      _systemMetricsTimer: null,
      _systemMetricsInFlight: false,

      // Resumable Single, Multi-File & Folder Library Upload state
      uploadDrawerOpen: false,
      uploadDragActive: false,
      uploadDropFolder: null,
      _uploadDragDepth: 0,
      _uploadWakeLock: null,
      uploadState: {
        targetFolder: "/",
        conflictPolicy: UploadCtrl.loadConflictPolicyPreference(),
        items: [],
        pendingSessions: [],
        pendingResumeTarget: null,
      },

      // Scan SSE state
      scanTriggering: false,
      scanProgress: {
        scanned: 0,
        total: 0,
        skipped: 0,
        errors: 0,
        current_file: null,
        status: C.STATUSES.IDLE,
        error_message: null,
      },
      _lastScanStatus: C.STATUSES.IDLE,
      _scanLiveTimer: null,
      _scanLiveLastRefreshAt: 0,
      _scanLiveLastLibraryRefreshAt: 0,
      _scanLiveLastProbedCount: 0,
      _scanLiveInFlight: false,
      _scanPendingFinalSync: false,

      // Job queue, Live Drawer & CLI log viewer state
      jobsDrawerOpen: false,
      jobsLoading: false,
      jobsError: null,
      cancellingJobIds: {},
      deletingHistoryIds: {},
      clearingHistory: false,
      confirmClearHistory: false,
      expandedHistoryWarnings: {},
      showCliLogs: false,
      logsAutoScroll: true,
      liveLogs: [],
      liveJobsById: {},
      liveLogsByJobId: {},
      openLogJobIds: {},
      _liveLogJobId: null,
      _pendingLogLines: [],
      _liveLogFlushTimer: null,
      _loadJobsPromise: null,
      _loadJobsPendingRefresh: false,
      jobsState: {
        active: null,
        active_jobs: [],
        queued: [],
        history: [],
      },
      liveJob: {
        job_id: null,
        filepath: null,
        stage: null,
        stage_label: null,
        percent: 0,
        speed: null,
        eta: null,
        status: C.STATUSES.IDLE,
        warnings: [],
        error_message: null,
      },
      _lastJobStatus: C.STATUSES.IDLE,

      // Managed single multiplexed SSE stream & lifecycle guards
      _initialized: false,
      _eventStream: null,
      _hiddenCloseTimer: null,
      _libraryAbortController: null,
      _mobileNav: null,
      _focusManager: null,
      _mobileNavSyncQueued: false,
      _lastHandledNavHash: "",
      _missingFolderFallbackOrigin: null,

      // Lifecycle initialization (idempotent: Alpine v3 auto-invokes init())
      init() {
        if (this._initialized) return;
        this._initialized = true;
        this._mobileNav = NavHistory
          ? NavHistory.createMobileNavManager({ win: window })
          : null;
        if (
          FocusManager &&
          !this._focusManager &&
          typeof document !== "undefined" &&
          document &&
          typeof document.querySelectorAll === "function"
        ) {
          try {
            this._focusManager = FocusManager.install({ document, window });
          } catch (_err) {
            this._focusManager = null;
          }
        }
        this._applyHashState(window.location.hash, false);
        if (!window.location.hash) {
          this._syncUrlHash(true);
        } else if (
          this.route === C.ROUTES.LIBRARY &&
          this.isDirView &&
          this.currentDir !== C.FOLDER_TREE.ROOT_PATH
        ) {
          this._seedMobileFolderAncestors(this.currentDir, true);
        }
        this._lastHandledNavHash = window.location.hash;

        window.addEventListener("popstate", (event) => {
          this._handlePopState(event);
        });

        window.addEventListener("hashchange", () => {
          if (window.location.hash === this._lastHandledNavHash) return;
          this._lastHandledNavHash = window.location.hash;
          this._applyHashState(window.location.hash, true);
        });

        if (typeof this.$watch === "function") {
          this.$watch(
            () => this._computeActiveMobileNavLayers().join("|"),
            () => {
              this._scheduleMobileNavSync();
            }
          );
          this.$watch(
            () => this.hasActiveModalOverlay,
            (locked) => {
              this._syncBodyScrollLock(locked);
            }
          );
          this.$watch(
            () => this.cliPreviewFingerprint,
            (fp) => {
              if (!fp) {
                this._cancelScheduledCliPreview();
                return;
              }
              if (fp !== this._lastCliPreviewFingerprint) {
                this._scheduleCliPreviewRefresh();
              }
            }
          );
        }
        this._syncBodyScrollLock(this.hasActiveModalOverlay);

        window.addEventListener("keydown", (event) => {
          if (event.key === "Escape") {
            if (this.editorDiscardConfirmOpen) {
              this.cancelDiscardEditorChanges();
            } else if (this.scanMenuOpen) {
              this.scanMenuOpen = false;
            } else if (this.bulkActionsMenuOpen) {
              this.bulkActionsMenuOpen = false;
            } else if (this.folderBarMenuOpen) {
              this.folderBarMenuOpen = false;
            } else if (this.contextMenu) {
              this.closeContextMenu();
            } else if (this.infoModal) {
              this.closeFileInfoModal();
            } else if (this.verifyModal) {
              this.closeVerifyFilesModal();
            } else if (this.cancelJobModal) {
              this.closeCancelJobModal();
            } else if (this.deleteModal) {
              this.deleteModal = null;
            } else if (this.renameModal) {
              this.renameModal = null;
            } else if (this.newFolderModal) {
              this.newFolderModal = null;
            } else if (this.folderPickerOpen) {
              this.closeFolderPicker();
            } else if (this.templateDeleteModal) {
              this.closeTemplateDeleteModal();
            } else if (this.templateModal) {
              this.closeTemplateModal();
            } else if (this.inboxDeleteModal) {
              this.closeInboxDeleteModal();
            } else if (this.inboxDryRunModal) {
              this.closeInboxDryRunModal();
            } else if (this.inboxRunsModal) {
              this.closeInboxRunsModal();
            } else if (this.inboxRuleModal) {
              this.closeInboxRuleModal();
            } else if (this.batchModal) {
              this.closeBatchModal();
            } else if (this.testMediaModalOpen) {
              this.closeTestMediaModal();
            } else if (this.addAttachmentModal) {
              this.closeAddAttachmentModal();
            } else if (this.importTrackModal) {
              this.closeImportTrackModal();
            } else if (this.chaptersModal) {
              this.closeChaptersModal();
            } else if (this.splitJoinConfirmModal) {
              this.closeSplitJoinConfirmModal();
            } else if (this.splitModal) {
              this.closeSplitModal();
            } else if (this.joinModal) {
              this.closeJoinModal();
            } else if (this.addAudioModalOpen) {
              this.closeAddAudioModal();
            } else if (this.addAudioMenuOpen) {
              this.addAudioMenuOpen = false;
            } else if (this.uploadDrawerOpen) {
              this.closeUploadDrawer();
            } else if (this.jobsDrawerOpen) {
              this.closeJobsDrawer();
            } else if (this.route === C.ROUTES.EDITOR) {
              this.requestCloseEditor("escape");
            }
          }
        });

        window.addEventListener(
          "scroll",
          () => {
            if (this.contextMenu) this.closeContextMenu();
          },
          true
        );

        window.addEventListener("resize", () => {
          if (this.contextMenu) this.closeContextMenu();
        });

        document.addEventListener("visibilitychange", () => {
          if (document.visibilityState === "visible") {
            this.handleAppResume();
          } else {
            this.handleAppHidden();
          }
        });

        window.addEventListener("offline", () => {
          this.handleUploadNetworkOffline();
        });

        window.addEventListener("online", () => {
          this.handleAppResume({ forceSse: true });
          this.handleUploadNetworkOnline();
        });

        window.addEventListener("beforeunload", (event) => {
          if (this.hasActiveMediaUploads()) {
            event.preventDefault();
            event.returnValue = "";
            return;
          }
          this._disconnectStreams();
        });

        window.addEventListener("pagehide", () => {
          this._disconnectStreams();
        });

        // Mobile Pull-to-Refresh touch gesture listeners
        window.addEventListener(
          "touchstart",
          (event) => this.onPullTouchStart(event),
          { passive: true }
        );
        window.addEventListener(
          "touchmove",
          (event) => this.onPullTouchMove(event),
          { passive: false }
        );
        window.addEventListener(
          "touchend",
          () => this.onPullTouchEnd(),
          { passive: true }
        );
        window.addEventListener(
          "touchcancel",
          () => this.resetPullRefresh(),
          { passive: true }
        );

        // Apply cached theme & bind live OS prefers-color-scheme listener
        const cachedTheme = Theme.loadStoredThemePrefs();
        this.userSettings = {
          ...this.userSettings,
          theme_mode: cachedTheme.mode || this.userSettings.theme_mode,
          accent_color: cachedTheme.accent || this.userSettings.accent_color,
          font_scale: cachedTheme.fontScale || this.userSettings.font_scale,
        };
        Theme.applyTheme(
          this.userSettings.theme_mode,
          this.userSettings.accent_color,
          { persist: false }
        );
        Theme.applyFontScale(this.userSettings.font_scale, { persist: false });
        Theme.bindSystemThemeListener(
          () => this.userSettings && this.userSettings.theme_mode,
          () => this.userSettings && this.userSettings.accent_color
        );

        // Register global 401 unauthorized recovery so expired/stale sessions smoothly prompt Sign-In
        if (typeof Api.setUnauthorizedHandler === "function") {
          Api.setUnauthorizedHandler(() => {
            this.handleUnauthorizedResponse();
          });
        }

        // Open persistent SSE streams after page load (skipped if login gate is active)
        const startStreams = () => {
          if (this.isLoginRequired) return;
          setTimeout(() => {
            if (!this.isLoginRequired) {
              this._connectStreams();
            }
          }, C.TIMINGS_MS.SSE_CONNECT_DELAY);
        };
        if (document.readyState === "complete") {
          startStreams();
        } else {
          window.addEventListener("load", startStreams, { once: true });
        }

        // Check auth status first so login screen blocks protected APIs & SSE when local auth is active
        this.bootstrapSessionAndData();
      },

      skipToMain(event) {
        if (event && typeof event.preventDefault === "function") {
          event.preventDefault();
        }
        if (
          typeof document === "undefined" ||
          !document ||
          typeof document.getElementById !== "function"
        ) {
          return;
        }
        const target = document.getElementById("main-content");
        if (!target) return;
        if (
          typeof target.hasAttribute === "function" &&
          typeof target.setAttribute === "function" &&
          !target.hasAttribute("tabindex")
        ) {
          target.setAttribute("tabindex", "-1");
        }
        if (typeof target.focus === "function") {
          target.focus();
        }
      },

      get isLoginRequired() {
        return (
          this.authReady &&
          this.authMode === C.AUTH_MODES.LOCAL &&
          !this.authAuthenticated
        );
      },

      get isOnboardingRequired() {
        return Boolean(this.authReady && (this.authNeedsSetup || this.onboardingActive));
      },

      get onboardingStepAnimClass() {
        return this.onboardingDirection === C.ONBOARDING.DIR_BACK
          ? "onboarding-step-back"
          : "onboarding-step-fwd";
      },

      get activePlaybackProfile() {
        return {
          preset: this.userSettings.playback_profile_preset || "neutral",
          supportedCodecs: Array.isArray(this.userSettings.playback_supported_codecs)
            ? this.userSettings.playback_supported_codecs
            : [],
          maxChannels: Number(this.userSettings.playback_max_channels || 6),
          preferredCodec: this.userSettings.playback_preferred_codec || "eac3",
        };
      },

      get isPlaybackProfileConfigured() {
        const p = this.activePlaybackProfile;
        return Boolean(
          p.preset &&
            p.preset !== "neutral" &&
            (p.preset !== "custom" || p.supportedCodecs.length > 0)
        );
      },

      get settingsProfileShortLabel() {
        const profile = this.activePlaybackProfile;
        const presetObj = PP.getPresetById(profile.preset);
        if (presetObj) return presetObj.shortLabel;
        if (profile.preset === "custom") {
          return `Custom (${PP.formatChannelCapLabel(profile.maxChannels)})`;
        }
        return "No system selected";
      },

      get settingsProfileSupportedSummary() {
        return PP.formatSupportedCodecSummary(
          this.activePlaybackProfile.supportedCodecs
        );
      },

      get settingsProfileChannelsLabel() {
        return PP.formatChannelCapLabel(this.activePlaybackProfile.maxChannels);
      },

      get isLocalAuthEnabled() {
        return this.authMode === C.AUTH_MODES.LOCAL;
      },

      get canSubmitFactoryReset() {
        if (this.factoryResetBusy) return false;
        if (this.isLocalAuthEnabled) {
          return Boolean(
            this.factoryResetPassword && this.factoryResetPassword.length > 0
          );
        }
        return (
          String(this.factoryResetConfirmText || "").trim() ===
          C.MAINTENANCE.FACTORY_RESET_CONFIRM_TOKEN
        );
      },

      get currentUserDisplayName() {
        if (this.authUser && this.authUser.display_name) {
          return this.authUser.display_name;
        }
        return "Anonymous";
      },

      _applyAuthStatus(status) {
        if (!status || typeof status !== "object") return;
        this.authMode = status.auth_mode || C.AUTH_MODES.ANONYMOUS;
        this.authAuthenticated = Boolean(status.authenticated);
        this.authNeedsSetup = Boolean(status.needs_setup);
        this.authUser = status.user || null;
        if (status.storage_path !== undefined) {
          this.onboardingStoragePath = status.storage_path || null;
        }
        if (status.storage_writable !== undefined) {
          this.onboardingStorageWritable = Boolean(status.storage_writable);
        }
        if (this.authNeedsSetup && !this.onboardingActive) {
          this.onboardingActive = true;
          this.onboardingWizardStep = C.ONBOARDING.STEP_ACCESS;
          this.onboardingDirection = C.ONBOARDING.DIR_FORWARD;
        }
        this.authReady = true;
        if (this.authAuthenticated) {
          this.authExpiredNotice = false;
        }
      },

      _clearAuthErrorBanners() {
        this.dashboardError = null;
        this.libraryError = null;
        this.editorError = null;
        this.maintenanceError = null;
      },

      async handleUnauthorizedResponse() {
        if (this._authRecoveryPromise) {
          return this._authRecoveryPromise;
        }
        this._authRecoveryPromise = (async () => {
          try {
            const status = await Api.getAuthStatus();
            this._applyAuthStatus(status);
            if (this.isLoginRequired) {
              this._disconnectStreams();
              this._clearAuthErrorBanners();
              this.authExpiredNotice = true;
              this.authError = null;
              return false;
            }
            // Session is actually valid (e.g. mobile wake-up cookie race) -> recover silently
            this._clearAuthErrorBanners();
            this._startInitialDataAndStreams(true);
            return true;
          } catch (_err) {
            return false;
          } finally {
            this._authRecoveryPromise = null;
          }
        })();
        return this._authRecoveryPromise;
      },

      _startInitialDataAndStreams(connectStreamsNow = false) {
        this.loadDashboard();
        this.loadJobs();
        this.loadInboxRules();
        this.loadPendingMediaUploads();
        this.syncSystemMetricsPolling({ immediate: true });
        if (this.route === C.ROUTES.LIBRARY) {
          this.loadLibrary();
        } else if (this.route === C.ROUTES.SETTINGS) {
          this.loadUserSettings();
          this.loadProcessingRuntime();
          this.loadMaintenanceStatus();
          this.loadBatchTemplates();
          if (this.isLocalAuthEnabled && this.authAuthenticated) {
            this.loadAuthUsers();
            this.loadApiKeys();
          }
        } else if (this.route === C.ROUTES.EDITOR && this.editorFileId) {
          this.loadEditor(this.editorFileId);
        }

        if (connectStreamsNow && !this.isLoginRequired) {
          setTimeout(() => {
            if (!this.isLoginRequired) {
              this._connectStreams();
            }
          }, C.TIMINGS_MS.SSE_CONNECT_DELAY);
        }
      },

      async bootstrapSessionAndData() {
        try {
          const status = await Api.getAuthStatus();
          this._applyAuthStatus(status);
        } catch (_err) {
          // If auth status fails on older mock/harness, degrade safely
          this.authReady = true;
          this.authAuthenticated = true;
          this.authNeedsSetup = false;
        }

        if (this.isLoginRequired) {
          this._disconnectStreams();
          return;
        }
        this._startInitialDataAndStreams();
      },

      async loadAuthUsers() {
        if (!this.isLocalAuthEnabled || !this.authAuthenticated) {
          this.authUsers = [];
          this.apiKeys = [];
          return;
        }
        this.authUsersLoading = true;
        try {
          const res = await Api.getAuthUsers();
          this.authUsers = Array.isArray(res && res.users) ? res.users : [];
        } catch (err) {
          this.showToast(err.message || "Failed to load local accounts", "error");
        } finally {
          this.authUsersLoading = false;
        }
      },

      async loadApiKeys() {
        if (!this.isLocalAuthEnabled || !this.authAuthenticated) {
          this.apiKeys = [];
          return;
        }
        this.apiKeysLoading = true;
        try {
          const res = await Api.getApiKeys();
          this.apiKeys = Array.isArray(res && res.api_keys) ? res.api_keys : [];
        } catch (err) {
          this.showToast(err.message || "Failed to load API keys", "error");
        } finally {
          this.apiKeysLoading = false;
        }
      },

      // Phase 15: 3-Step Apple-Style First-Run Onboarding Wizard
      _resetOnboardingScroll() {
        const body = this.$refs && this.$refs.onboardingBody;
        if (body && typeof body.scrollTop === "number") {
          body.scrollTop = C.SCROLL_RESTORE.MIN_OFFSET_PX;
        }
      },

      selectOnboardingAuthChoice(choice) {
        this.onboardingAuthChoice =
          choice === C.ONBOARDING.AUTH_CHOICE_ANONYMOUS
            ? C.ONBOARDING.AUTH_CHOICE_ANONYMOUS
            : C.ONBOARDING.AUTH_CHOICE_LOCAL;
        this.authError = null;
      },

      onboardingNextFromAccess() {
        this.authError = null;
        this.onboardingAuthChoice = C.ONBOARDING.AUTH_CHOICE_LOCAL;
        const form = this.onboardingForm;
        const uname = String(form.username || "").trim();
        if (uname.length < C.ONBOARDING.MIN_USERNAME_LEN) {
          this.authError = `Username must be at least ${C.ONBOARDING.MIN_USERNAME_LEN} characters.`;
          return;
        }
        if (!form.password || form.password.length < C.ONBOARDING.MIN_PASSWORD_LEN) {
          this.authError = `Password must be at least ${C.ONBOARDING.MIN_PASSWORD_LEN} characters.`;
          return;
        }
        if (form.password !== form.confirmPassword) {
          this.authError = "Passwords do not match.";
          return;
        }
        this.onboardingDirection = C.ONBOARDING.DIR_FORWARD;
        this.onboardingWizardStep = C.ONBOARDING.STEP_SOUND_SYSTEM;
        this._resetOnboardingScroll();
      },

      onboardingContinueAnonymous() {
        this.authError = null;
        this.onboardingAuthChoice = C.ONBOARDING.AUTH_CHOICE_ANONYMOUS;
        this.onboardingDirection = C.ONBOARDING.DIR_FORWARD;
        this.onboardingWizardStep = C.ONBOARDING.STEP_SOUND_SYSTEM;
        this._resetOnboardingScroll();
      },

      onboardingBack() {
        this.authError = null;
        this.onboardingDirection = C.ONBOARDING.DIR_BACK;
        if (this.onboardingWizardStep === C.ONBOARDING.STEP_INITIALIZE) {
          this.onboardingWizardStep = C.ONBOARDING.STEP_SOUND_SYSTEM;
        } else if (this.onboardingWizardStep === C.ONBOARDING.STEP_SOUND_SYSTEM) {
          this.onboardingWizardStep = C.ONBOARDING.STEP_ACCESS;
        }
        this._resetOnboardingScroll();
      },

      onboardingSelectPreset(presetId) {
        this.onboardingProfileDraft = PP.applyPresetToDraft(
          this.onboardingProfileDraft,
          presetId
        );
      },

      onboardingToggleCustomCodec(codecKey) {
        this.onboardingProfileDraft = PP.toggleCodecInDraft(
          this.onboardingProfileDraft,
          codecKey
        );
      },

      onboardingSetMaxChannels(ch) {
        this.onboardingProfileDraft = {
          ...this.onboardingProfileDraft,
          preset: "custom",
          maxChannels: Number(ch),
        };
      },

      onboardingSetPreferredCodec(codec) {
        this.onboardingProfileDraft = {
          ...this.onboardingProfileDraft,
          preset: "custom",
          preferredCodec: codec,
        };
      },

      onboardingNextFromSoundSystem() {
        this.authError = null;
        this.onboardingDirection = C.ONBOARDING.DIR_FORWARD;
        this.onboardingWizardStep = C.ONBOARDING.STEP_INITIALIZE;
        this._resetOnboardingScroll();
      },

      onboardingSkipSoundSystem() {
        this.onboardingProfileDraft = PP.applyPresetToDraft(
          this.onboardingProfileDraft,
          "neutral"
        );
        this.onboardingDirection = C.ONBOARDING.DIR_FORWARD;
        this.onboardingWizardStep = C.ONBOARDING.STEP_INITIALIZE;
        this._resetOnboardingScroll();
      },

      async finishOnboarding() {
        if (this.authBusy) return;
        this.authBusy = true;
        this.authError = null;
        try {
          let setupPayload;
          if (this.onboardingAuthChoice === C.ONBOARDING.AUTH_CHOICE_LOCAL) {
            const form = this.onboardingForm;
            setupPayload = {
              mode: C.AUTH_MODES.LOCAL,
              username: String(form.username || "").trim(),
              display_name:
                String(form.display_name || "").trim() ||
                String(form.username || "").trim(),
              password: form.password,
            };
          } else {
            setupPayload = { mode: C.AUTH_MODES.ANONYMOUS };
          }

          const status = await Api.setupAuth(setupPayload);
          this._applyAuthStatus(status);

          const profilePatch = PP.buildSettingsPatchFromDraft(
            this.onboardingProfileDraft
          );
          try {
            const updatedSettings = await Api.updateSettings(profilePatch);
            this._applyUserSettings(updatedSettings);
          } catch (_settingsErr) {
            // Non-fatal: user can adjust Playback Profile in Settings anytime
          }

          this.onboardingForm = {
            username: "",
            display_name: "",
            password: "",
            confirmPassword: "",
          };
          this.onboardingActive = false;
          this.authNeedsSetup = false;
          this.onboardingWizardStep = C.ONBOARDING.STEP_ACCESS;

          try {
            await Api.triggerScan(false);
          } catch (_scanErr) {
            // Non-fatal: Dashboard remains accessible with manual scan retry
          }

          this.showToast(
            this.isLocalAuthEnabled
              ? `Welcome, ${this.currentUserDisplayName}!`
              : "MKV Forge is ready.",
            "success"
          );
          this.navigate(C.ROUTES.DASHBOARD);
          this._startInitialDataAndStreams(true);
        } catch (err) {
          this.authError = err.message || "Failed to complete setup.";
          this.onboardingDirection = C.ONBOARDING.DIR_BACK;
          this.onboardingWizardStep = C.ONBOARDING.STEP_ACCESS;
        } finally {
          this.authBusy = false;
        }
      },

      async completeOnboardingAnonymous() {
        this.onboardingAuthChoice = C.ONBOARDING.AUTH_CHOICE_ANONYMOUS;
        return this.finishOnboarding();
      },

      async completeOnboardingLocal() {
        this.onboardingAuthChoice = C.ONBOARDING.AUTH_CHOICE_LOCAL;
        return this.finishOnboarding();
      },

      async submitLogin() {
        if (this.authBusy) return;
        this.authError = null;
        if (!this.loginForm.username.trim() || !this.loginForm.password) {
          this.authError = "Enter your username and password.";
          return;
        }
        this.authBusy = true;
        try {
          const status = await Api.login(
            this.loginForm.username.trim(),
            this.loginForm.password
          );
          this._applyAuthStatus(status);
          this.loginForm = { username: "", password: "" };
          this.authExpiredNotice = false;
          this._clearAuthErrorBanners();
          this.showToast(`Welcome back, ${this.currentUserDisplayName}`, "success");
          this._startInitialDataAndStreams(true);
        } catch (err) {
          this.authError = err.message || "Invalid username or password.";
        } finally {
          this.authBusy = false;
        }
      },

      openLogoutConfirm() {
        this.scanMenuOpen = false;
        this.logoutConfirmOpen = true;
      },

      closeLogoutConfirm() {
        if (!this.logoutConfirmOpen || this.authBusy) return;
        this.logoutConfirmOpen = false;
      },

      async signOut() {
        if (this.authBusy) return;
        this.authBusy = true;
        this.authError = null;
        try {
          this._disconnectStreams();
          const status = await Api.logout();
          this._applyAuthStatus(status);
          this.settingsModalOpen = false;
          this.logoutConfirmOpen = false;
          this.authUsers = [];
          this.apiKeys = [];
          this.showToast("Signed out", "info");
        } catch (err) {
          this.showToast(err.message || "Failed to sign out", "error");
        } finally {
          this.authBusy = false;
        }
      },

      async submitUpgradeToLocalAuth() {
        if (this.authBusy) return;
        const form = this.upgradeAuthForm;
        this.authError = null;
        if (!form.username.trim() || !form.password) {
          this.authError = "Username and password are required.";
          return;
        }
        if (form.password !== form.confirmPassword) {
          this.authError = "Passwords do not match.";
          return;
        }
        this.authBusy = true;
        try {
          const status = await Api.setupAuth({
            mode: C.AUTH_MODES.LOCAL,
            username: form.username.trim(),
            display_name: form.display_name.trim() || form.username.trim(),
            password: form.password,
          });
          this._applyAuthStatus(status);
          this.upgradeAuthOpen = false;
          this.upgradeAuthForm = {
            username: "",
            display_name: "",
            password: "",
            confirmPassword: "",
          };
          this.showToast(`Sign-in enabled (${this.currentUserDisplayName})`, "success");
          this.loadAuthUsers();
        } catch (err) {
          this.authError = err.message || "Failed to enable local sign-in";
        } finally {
          this.authBusy = false;
        }
      },

      async submitCreateLocalUser() {
        if (this.authBusy) return;
        const form = this.newUserForm;
        this.authError = null;
        if (!form.username.trim() || !form.password) {
          this.authError = "Username and password are required.";
          return;
        }
        this.authBusy = true;
        try {
          const created = await Api.createAuthUser({
            username: form.username.trim(),
            display_name: form.display_name.trim() || form.username.trim(),
            password: form.password,
          });
          this.newUserForm = { username: "", display_name: "", password: "" };
          this.showToast(`Added local account ${created.display_name}`, "success");
          await this.loadAuthUsers();
        } catch (err) {
          this.authError = err.message || "Failed to create local user";
        } finally {
          this.authBusy = false;
        }
      },

      async submitChangePassword() {
        if (this.authBusy) return;
        const form = this.changePasswordForm;
        this.authError = null;
        if (!form.currentPassword || !form.newPassword) {
          this.authError = "Enter your current and new password.";
          return;
        }
        if (form.newPassword !== form.confirmPassword) {
          this.authError = "New passwords do not match.";
          return;
        }
        this.authBusy = true;
        try {
          await Api.changePassword(form.currentPassword, form.newPassword);
          this.changePasswordForm = {
            currentPassword: "",
            newPassword: "",
            confirmPassword: "",
          };
          this.showToast("Password updated", "success");
        } catch (err) {
          this.authError = err.message || "Failed to update password";
        } finally {
          this.authBusy = false;
        }
      },

      async removeLocalUser(user) {
        if (!user || this.authBusy) return;
        this.authBusy = true;
        this.authError = null;
        try {
          await Api.deleteAuthUser(user.id);
          this.showToast(`Removed account ${user.display_name}`, "info");
          await this.loadAuthUsers();
        } catch (err) {
          this.authError = err.message || "Failed to remove account";
          this.showToast(this.authError, "error");
        } finally {
          this.authBusy = false;
        }
      },

      async submitCreateApiKey() {
        if (this.authBusy) return;
        const name = (this.newApiKeyName || "").trim() || "Default";
        this.authBusy = true;
        this.authError = null;
        try {
          const created = await Api.createApiKey(name);
          this.newApiKeyName = "";
          this.createdApiKeyModal = created;
          this.apiKeyCopied = false;
          await this.loadApiKeys();
          this.showToast(`API Key "${created.name}" created`, "success");
        } catch (err) {
          this.authError = err.message || "Failed to create API key";
          this.showToast(this.authError, "error");
        } finally {
          this.authBusy = false;
        }
      },

      async removeApiKey(key) {
        if (!key || this.authBusy) return;
        if (!confirm(`Revoke API key "${key.name}" (${key.key_prefix})? Any external services using it will lose access immediately.`)) {
          return;
        }
        this.authBusy = true;
        try {
          await Api.deleteApiKey(key.id);
          this.showToast(`Revoked key "${key.name}"`, "info");
          await this.loadApiKeys();
        } catch (err) {
          this.showToast(err.message || "Failed to revoke API key", "error");
        } finally {
          this.authBusy = false;
        }
      },

      async copyApiKeyToClipboard() {
        if (!this.createdApiKeyModal || !this.createdApiKeyModal.key) return;
        const ok = await this._writeTextToClipboard(this.createdApiKeyModal.key);
        if (ok) {
          this.apiKeyCopied = true;
          this.showToast("API key copied to clipboard!", "success");
          setTimeout(() => {
            this.apiKeyCopied = false;
          }, 3000);
          return;
        }
        this.showToast("Could not copy to clipboard. Please copy manually.", "warning");
      },

      async submitDisableLocalAuth() {
        if (this.authBusy) return;
        this.authError = null;
        if (!this.disableAuthPassword) {
          this.authError = "Enter your current password to switch to no-auth mode.";
          return;
        }
        this.authBusy = true;
        try {
          const status = await Api.disableAuth(this.disableAuthPassword);
          this._applyAuthStatus(status);
          this.disableAuthOpen = false;
          this.disableAuthPassword = "";
          this.authUsers = [];
          this.apiKeys = [];
          this.showToast("Switched to passwordless mode (Anonymous)", "info");
          this.loadUserSettings();
        } catch (err) {
          this.authError = err.message || "Password verification failed";
        } finally {
          this.authBusy = false;
        }
      },

      get dashboardStorage() {
        return (
          (this.dashboard &&
            this.dashboard.analytics &&
            this.dashboard.analytics.storage) || {
            disk_total_bytes: 0,
            disk_used_bytes: 0,
            disk_free_bytes: 0,
            mkv_bytes: 0,
            mkv_count: 0,
            mp4_bytes: 0,
            mp4_count: 0,
            media_bytes: 0,
            other_used_bytes: 0,
          }
        );
      },

      get dashboardDiskUsedPercent() {
        const s = this.dashboardStorage;
        if (!s.disk_total_bytes || s.disk_total_bytes <= 0) return 0;
        return Math.min(100, Math.round((s.disk_used_bytes / s.disk_total_bytes) * 100));
      },

      setDashStorageLens(lens) {
        const lenses = C.DASHBOARD_LENSES || {};
        if (
          lens !== lenses.STORAGE_CODEC &&
          lens !== lenses.STORAGE_RESOLUTION &&
          lens !== lenses.STORAGE_CONTAINER
        ) {
          return;
        }
        this.dashStorageLens = lens;
        this.hoveredStorageKey = null;
        try {
          window.localStorage.setItem(C.STORAGE_KEYS.DASH_STORAGE_LENS, lens);
        } catch (_err) {
          // Ignore storage errors in restricted contexts
        }
      },

      setDashAudioLens(lens) {
        const lenses = C.DASHBOARD_LENSES || {};
        if (
          lens !== lenses.AUDIO_CODECS &&
          lens !== lenses.AUDIO_CHANNELS &&
          lens !== lenses.AUDIO_LANGUAGES
        ) {
          return;
        }
        this.dashAudioLens = lens;
        this.hoveredAudioKey = null;
        try {
          window.localStorage.setItem(C.STORAGE_KEYS.DASH_AUDIO_LENS, lens);
        } catch (_err) {
          // Ignore storage errors in restricted contexts
        }
      },

      get dashboardStorageSegments() {
        const s = this.dashboardStorage;
        const analytics = (this.dashboard && this.dashboard.analytics) || {};
        const lenses = C.DASHBOARD_LENSES || {};

        if (
          this.dashStorageLens === lenses.STORAGE_CODEC &&
          Array.isArray(analytics.storage_by_codec) &&
          analytics.storage_by_codec.length > 0
        ) {
          const codecPalette = {
            HEVC: {
              color: "#10B981",
              colorStart: "#34D399",
              colorEnd: "#059669",
              dotClass: "bg-emerald-500",
            },
            "H.264": {
              color: "#F59E0B",
              colorStart: "#FBBF24",
              colorEnd: "#D97706",
              dotClass: "bg-amber-500",
            },
            AV1: {
              color: "#3B82F6",
              colorStart: "#60A5FA",
              colorEnd: "#2563EB",
              dotClass: "bg-blue-500",
            },
            VP9: {
              color: "#8B5CF6",
              colorStart: "#A78BFA",
              colorEnd: "#7C3AED",
              dotClass: "bg-violet-500",
            },
            "MPEG-2": {
              color: "#0EA5E9",
              colorStart: "#38BDF8",
              colorEnd: "#0284C7",
              dotClass: "bg-sky-500",
            },
            "VC-1": {
              color: "#F43F5E",
              colorStart: "#FB7185",
              colorEnd: "#E11D48",
              dotClass: "bg-rose-500",
            },
            Other: {
              color: "#71717A",
              colorStart: "#A1A1AA",
              colorEnd: "#52525B",
              dotClass: "bg-ink-muted",
            },
          };
          return Charts.buildPieSlices(
            analytics.storage_by_codec.map((slice) => {
              const style = codecPalette[slice.key] || codecPalette.Other;
              const fc = Number(slice.file_count || 0);
              return {
                key: slice.key,
                label: slice.label,
                value: Number(slice.size_bytes || 0),
                fileCount: fc,
                sublabel: `${fc} ${fc === 1 ? "file" : "files"}`,
                filterPreset: {
                  videoCodec: slice.key,
                  sort: C.SORT_FIELDS.SIZE_BYTES,
                  order: C.SORT_ORDERS.DESC,
                },
                color: style.color,
                colorStart: style.colorStart,
                colorEnd: style.colorEnd,
                dotClass: style.dotClass,
              };
            })
          );
        }

        if (
          this.dashStorageLens === lenses.STORAGE_RESOLUTION &&
          Array.isArray(analytics.storage_by_resolution) &&
          analytics.storage_by_resolution.length > 0
        ) {
          const resPalette = {
            "2160p": {
              color: "#8B5CF6",
              colorStart: "#A78BFA",
              colorEnd: "#7C3AED",
              dotClass: "bg-violet-500",
            },
            "1080p": {
              color: "#3B82F6",
              colorStart: "#60A5FA",
              colorEnd: "#2563EB",
              dotClass: "bg-blue-500",
            },
            "720p": {
              color: "#10B981",
              colorStart: "#34D399",
              colorEnd: "#059669",
              dotClass: "bg-emerald-500",
            },
            "480p": {
              color: "#F59E0B",
              colorStart: "#FBBF24",
              colorEnd: "#D97706",
              dotClass: "bg-amber-500",
            },
            SD: {
              color: "#0EA5E9",
              colorStart: "#38BDF8",
              colorEnd: "#0284C7",
              dotClass: "bg-sky-500",
            },
            Other: {
              color: "#71717A",
              colorStart: "#A1A1AA",
              colorEnd: "#52525B",
              dotClass: "bg-ink-muted",
            },
          };
          return Charts.buildPieSlices(
            analytics.storage_by_resolution.map((slice) => {
              const style = resPalette[slice.key] || resPalette.Other;
              const fc = Number(slice.file_count || 0);
              return {
                key: slice.key,
                label: slice.label,
                value: Number(slice.size_bytes || 0),
                fileCount: fc,
                sublabel: `${fc} ${fc === 1 ? "file" : "files"}`,
                filterPreset: {
                  resolution: slice.key,
                  sort: C.SORT_FIELDS.SIZE_BYTES,
                  order: C.SORT_ORDERS.DESC,
                },
                color: style.color,
                colorStart: style.colorStart,
                colorEnd: style.colorEnd,
                dotClass: style.dotClass,
              };
            })
          );
        }

        return Charts.buildPieSlices([
          {
            key: "mkv",
            label: "MKV Video",
            value: s.mkv_bytes || 0,
            fileCount: s.mkv_count || 0,
            sublabel: `${s.mkv_count || 0} files`,
            filterPreset: null,
            color: "#3B82F6",
            colorStart: "#60A5FA",
            colorEnd: "#2563EB",
            dotClass: "bg-blue-500",
          },
          {
            key: "mp4",
            label: "MP4 Video",
            value: s.mp4_bytes || 0,
            fileCount: s.mp4_count || 0,
            sublabel: `${s.mp4_count || 0} files`,
            filterPreset: null,
            color: "#10B981",
            colorStart: "#34D399",
            colorEnd: "#059669",
            dotClass: "bg-emerald-500",
          },
          {
            key: "other",
            label: "Other / Non-Indexed",
            value: s.other_used_bytes || 0,
            fileCount: 0,
            sublabel: "Disk used outside index",
            filterPreset: null,
            color: "#71717A",
            colorStart: "#A1A1AA",
            colorEnd: "#52525B",
            dotClass: "bg-ink-muted",
          },
        ]);
      },

      get activeStorageSegment() {
        if (!this.hoveredStorageKey) return null;
        return (
          this.dashboardStorageSegments.find(
            (seg) => seg.key === this.hoveredStorageKey
          ) || null
        );
      },

      get dashboardAudioSegments() {
        const analytics =
          (this.dashboard && this.dashboard.analytics) || {
            total_audio_tracks: 0,
            audio_codecs: [],
            audio_channels: [],
            audio_languages: [],
          };
        const lenses = C.DASHBOARD_LENSES || {};

        if (this.dashAudioLens === lenses.AUDIO_CHANNELS) {
          const chPalette = {
            "7.1": {
              color: "#F43F5E",
              colorStart: "#FB7185",
              colorEnd: "#E11D48",
              dotClass: "bg-rose-500",
            },
            "5.1": {
              color: "#10B981",
              colorStart: "#34D399",
              colorEnd: "#059669",
              dotClass: "bg-emerald-500",
            },
            "2.0": {
              color: "#0EA5E9",
              colorStart: "#38BDF8",
              colorEnd: "#0284C7",
              dotClass: "bg-sky-500",
            },
            "1.0": {
              color: "#F59E0B",
              colorStart: "#FBBF24",
              colorEnd: "#D97706",
              dotClass: "bg-amber-500",
            },
            Other: {
              color: "#71717A",
              colorStart: "#A1A1AA",
              colorEnd: "#52525B",
              dotClass: "bg-ink-muted",
            },
          };
          const items = (analytics.audio_channels || []).map((slice) => {
            const style = chPalette[slice.key] || chPalette.Other;
            return {
              key: slice.key,
              label: slice.label,
              value: slice.count || 0,
              count: slice.count || 0,
              color: style.color,
              colorStart: style.colorStart,
              colorEnd: style.colorEnd,
              dotClass: style.dotClass,
            };
          });
          return Charts.buildPieSlices(items);
        }

        if (this.dashAudioLens === lenses.AUDIO_LANGUAGES) {
          const langRanks = [
            {
              color: "#3B82F6",
              colorStart: "#60A5FA",
              colorEnd: "#2563EB",
              dotClass: "bg-blue-500",
            },
            {
              color: "#10B981",
              colorStart: "#34D399",
              colorEnd: "#059669",
              dotClass: "bg-emerald-500",
            },
            {
              color: "#8B5CF6",
              colorStart: "#A78BFA",
              colorEnd: "#7C3AED",
              dotClass: "bg-violet-500",
            },
            {
              color: "#0EA5E9",
              colorStart: "#38BDF8",
              colorEnd: "#0284C7",
              dotClass: "bg-sky-500",
            },
            {
              color: "#F43F5E",
              colorStart: "#FB7185",
              colorEnd: "#E11D48",
              dotClass: "bg-rose-500",
            },
          ];
          const undStyle = {
            color: "#F59E0B",
            colorStart: "#FBBF24",
            colorEnd: "#D97706",
            dotClass: "bg-amber-500",
          };
          const otherStyle = {
            color: "#71717A",
            colorStart: "#A1A1AA",
            colorEnd: "#52525B",
            dotClass: "bg-ink-muted",
          };
          let taggedIdx = 0;
          const items = (analytics.audio_languages || []).map((slice) => {
            let style = otherStyle;
            if (slice.key === "und") {
              style = undStyle;
            } else if (slice.key !== "other") {
              style = langRanks[taggedIdx % langRanks.length];
              taggedIdx += 1;
            }
            return {
              key: slice.key,
              label: slice.label,
              value: slice.count || 0,
              count: slice.count || 0,
              color: style.color,
              colorStart: style.colorStart,
              colorEnd: style.colorEnd,
              dotClass: style.dotClass,
            };
          });
          return Charts.buildPieSlices(items);
        }

        const palette = {
          EAC3: {
            color: "#10B981",
            colorStart: "#34D399",
            colorEnd: "#059669",
            dotClass: "bg-emerald-500",
          },
          AC3: {
            color: "#0EA5E9",
            colorStart: "#38BDF8",
            colorEnd: "#0284C7",
            dotClass: "bg-sky-500",
          },
          AAC: {
            color: "#F59E0B",
            colorStart: "#FBBF24",
            colorEnd: "#D97706",
            dotClass: "bg-amber-500",
          },
          DTS: {
            color: "#8B5CF6",
            colorStart: "#A78BFA",
            colorEnd: "#7C3AED",
            dotClass: "bg-violet-500",
          },
          TrueHD: {
            color: "#F43F5E",
            colorStart: "#FB7185",
            colorEnd: "#E11D48",
            dotClass: "bg-rose-500",
          },
          Other: {
            color: "#71717A",
            colorStart: "#A1A1AA",
            colorEnd: "#52525B",
            dotClass: "bg-ink-muted",
          },
        };
        const items = (analytics.audio_codecs || []).map((slice) => {
          const style = palette[slice.key] || palette.Other;
          return {
            key: slice.key,
            label: slice.label,
            value: slice.count || 0,
            count: slice.count || 0,
            color: style.color,
            colorStart: style.colorStart,
            colorEnd: style.colorEnd,
            dotClass: style.dotClass,
          };
        });
        return Charts.buildPieSlices(items);
      },

      get activeAudioSegment() {
        if (!this.hoveredAudioKey) return null;
        return (
          this.dashboardAudioSegments.find(
            (seg) => seg.key === this.hoveredAudioKey
          ) || null
        );
      },

      get dashboardStoragePieSvg() {
        return Charts.renderPieSvg(
          this.dashboardStorageSegments,
          this.hoveredStorageKey,
          { idPrefix: "st", ariaLabel: "Storage breakdown chart" }
        );
      },

      get dashboardAudioPieSvg() {
        return Charts.renderPieSvg(
          this.dashboardAudioSegments,
          this.hoveredAudioKey,
          { idPrefix: "ac", ariaLabel: "Audio codec distribution chart" }
        );
      },

      syncStoragePieChart(el) {
        const slices = this.dashboardStorageSegments;
        const activeKey = this.hoveredStorageKey;
        Charts.patchPieSvg(el, slices, activeKey, {
          idPrefix: "st",
          ariaLabel: "Storage breakdown chart",
        });
      },

      syncAudioPieChart(el) {
        const slices = this.dashboardAudioSegments;
        const activeKey = this.hoveredAudioKey;
        Charts.patchPieSvg(el, slices, activeKey, {
          idPrefix: "ac",
          ariaLabel: "Audio codec distribution chart",
        });
      },

      _sliceKeyFromEvent(event) {
        const el =
          event && event.target && typeof event.target.closest === "function"
            ? event.target.closest("[data-slice-key]")
            : null;
        return el ? el.getAttribute("data-slice-key") : null;
      },

      onStoragePieMove(event) {
        const key = this._sliceKeyFromEvent(event);
        if (this.hoveredStorageKey !== key) {
          this.hoveredStorageKey = key;
        }
      },

      onStorageSegmentClick(seg) {
        if (!seg) return;
        if (seg.filterPreset) {
          this.openLibraryPreset(seg.filterPreset);
          return;
        }
        this.hoveredStorageKey = this.hoveredStorageKey === seg.key ? null : seg.key;
      },

      onStoragePieClick(event) {
        const key = this._sliceKeyFromEvent(event);
        if (!key) return;
        const seg = this.dashboardStorageSegments.find((s) => s.key === key);
        if (seg && seg.filterPreset) {
          this.openLibraryPreset(seg.filterPreset);
          return;
        }
        this.hoveredStorageKey = this.hoveredStorageKey === key ? null : key;
      },

      onAudioPieMove(event) {
        const key = this._sliceKeyFromEvent(event);
        if (this.hoveredAudioKey !== key) {
          this.hoveredAudioKey = key;
        }
      },

      onAudioPieClick(event) {
        const key = this._sliceKeyFromEvent(event);
        if (!key) return;
        const lenses = C.DASHBOARD_LENSES || {};
        if (this.dashAudioLens === lenses.AUDIO_CHANNELS) {
          this.openLibraryPreset({ audioChannels: key });
          return;
        }
        if (this.dashAudioLens === lenses.AUDIO_LANGUAGES) {
          this.openLibraryPreset({ audioLanguage: key });
          return;
        }
        this.openLibraryPreset({ audioCodec: key });
      },

      get dashboardTotalAudioTracks() {
        return Number(
          (this.dashboard &&
            this.dashboard.analytics &&
            this.dashboard.analytics.total_audio_tracks) ||
            0
        );
      },

      get dashboardResolutions() {
        return (
          (this.dashboard &&
            this.dashboard.analytics &&
            this.dashboard.analytics.resolutions) ||
          []
        );
      },

      get dashboardVideoCodecs() {
        return (
          (this.dashboard &&
            this.dashboard.analytics &&
            this.dashboard.analytics.video_codecs) ||
          []
        );
      },

      get dashboardDynamicRanges() {
        return (
          (this.dashboard &&
            this.dashboard.analytics &&
            this.dashboard.analytics.dynamic_ranges) ||
          []
        );
      },

      // Computed view getters
      get isScanRunning() {
        return this.scanProgress.status === C.STATUSES.RUNNING;
      },

      get activeJobsList() {
        if (JL) {
          return JL.buildActiveJobsList(
            this.liveJobsById,
            this.jobsState,
            this.liveJob
          );
        }
        return this.liveJob.status === C.STATUSES.RUNNING && this.liveJob.job_id
          ? [this.liveJob]
          : this.jobsState.active
          ? [this.jobsState.active]
          : [];
      },

      get activeJobCount() {
        return this.activeJobsList.length;
      },

      get isJobRunning() {
        return this.activeJobsList.length > 0;
      },

      get activeJobId() {
        const primary = this.activeJobsList[0];
        return primary ? primary.job_id || primary.id || null : null;
      },

      get activeJobFilepath() {
        const primary = this.activeJobsList[0];
        return primary ? primary.filepath || "" : "";
      },

      get activeJobPercent() {
        const primary = this.activeJobsList[0];
        return primary ? Number(primary.percent ?? primary.progress ?? 0) : 0;
      },

      get activeJobStageLabel() {
        const primary = this.activeJobsList[0];
        return (
          (primary && (primary.stage_label || primary.stage)) ||
          "Processing job"
        );
      },

      get activeJobsBadgeText() {
        if (JL) {
          return JL.formatActiveBadgeText(
            this.activeJobsList,
            (this.jobsState.queued || []).length
          );
        }
        return this.isJobRunning
          ? `${this.activeJobPercent}%`
          : `${(this.jobsState.queued || []).length}Q`;
      },

      jobLaneLabel(lane) {
        return JL ? JL.laneLabel(lane) : lane === "io" ? "File I/O" : "Processing";
      },

      formatJobMetaLine(job) {
        return JL ? JL.formatJobMetaLine(job) : "Running…";
      },

      isJobLogsOpen(jobId) {
        return Boolean(jobId && this.openLogJobIds[jobId]);
      },

      getJobLogs(jobId) {
        if (!jobId) return [];
        const list = this.liveLogsByJobId[jobId];
        if (Array.isArray(list)) return list;
        return jobId === this._liveLogJobId ? this.liveLogs : [];
      },

      toggleJobLogs(jobId) {
        if (!jobId) return;
        const nextOpen = !this.openLogJobIds[jobId];
        this.openLogJobIds = {
          ...this.openLogJobIds,
          [jobId]: nextOpen,
        };
        if (jobId === this.activeJobId) {
          this.showCliLogs = nextOpen;
        }
      },

      shouldShowFileCoverThumb(file) {
        if (!file || !file.id || !file.has_cover_art) return false;
        if (!this.userSettings || this.userSettings.show_grid_thumbnails === false) {
          return false;
        }
        return !this.thumbLoadErrors[file.id];
      },

      fileThumbnailUrl(file) {
        if (!file || !file.id) return "";
        const mtimeTag = Math.max(0, Math.floor(Number(file.mtime) || 0));
        return `${C.API.FILES}/${file.id}/thumbnail?v=${mtimeTag}`;
      },

      attachmentPreviewUrl(att, targetFile = null) {
        const file = targetFile || this.editorFile;
        if (
          !file ||
          !file.id ||
          !att ||
          att.id === undefined ||
          att.id === null
        ) {
          return "";
        }
        const mtimeNum = Math.floor(Number(file.mtime) || 0);
        const version =
          mtimeNum > 0 ? mtimeNum : String(file.scanned_at || "").trim();
        return Api.buildAttachmentPreviewUrl(file.id, att.id, version);
      },

      markThumbError(fileId) {
        if (!fileId) return;
        this.thumbLoadErrors = { ...this.thumbLoadErrors, [fileId]: true };
      },

      _otherThumbKey(otherFile) {
        if (!otherFile || !otherFile.filepath) return "";
        const mtimeTag = Math.max(0, Math.floor(Number(otherFile.mtime) || 0));
        return `${otherFile.filepath}:${mtimeTag}`;
      },

      isOtherAudioFile(otherFile) {
        if (!otherFile) return false;
        const ext = String(otherFile.ext || "").trim().toLowerCase();
        const audioExts = (C.OTHER_FILES && C.OTHER_FILES.AUDIO_EXTENSIONS) || [];
        return Boolean(ext && audioExts.includes(ext));
      },

      shouldShowOtherFileThumb(otherFile) {
        if (!otherFile || !otherFile.filepath) return false;
        if (!this.userSettings || this.userSettings.show_grid_thumbnails === false) {
          return false;
        }
        const ext = String(otherFile.ext || "").trim().toLowerCase();
        const thumbExts = (C.OTHER_FILES && C.OTHER_FILES.THUMBNAIL_EXTENSIONS) || [];
        const isCandidate = Boolean(
          otherFile.has_thumbnail_candidate || (ext && thumbExts.includes(ext))
        );
        if (!isCandidate) return false;
        return !this.otherThumbLoadErrors[this._otherThumbKey(otherFile)];
      },

      otherFileThumbnailUrl(otherFile) {
        if (!otherFile || !otherFile.filepath) return "";
        const mtimeTag = Math.max(0, Math.floor(Number(otherFile.mtime) || 0));
        return `${C.API.FILES}/other/thumbnail?filepath=${encodeURIComponent(
          otherFile.filepath
        )}&v=${mtimeTag}`;
      },

      markOtherThumbError(otherFile) {
        const key =
          typeof otherFile === "string" ? otherFile : this._otherThumbKey(otherFile);
        if (!key) return;
        this.otherThumbLoadErrors = {
          ...this.otherThumbLoadErrors,
          [key]: true,
        };
      },

      // Per-file active/queued job lookup across all concurrent lanes
      getFileJobStatus(file) {
        if (JL) {
          return JL.resolveFileJobStatus(
            file,
            this.activeJobsList,
            this.jobsState.queued
          );
        }
        if (!file || !file.filepath) return null;
        const target = file.filepath;
        if (this.isJobRunning && this.activeJobFilepath === target) {
          return {
            state: C.STATUSES.RUNNING,
            jobId: this.activeJobId,
            percent: Math.max(
              C.JOB_UI.MIN_PROGRESS_PCT,
              Math.min(C.JOB_UI.MAX_PROGRESS_PCT, this.activeJobPercent)
            ),
            stageLabel: this.activeJobStageLabel,
            speed:
              this.liveJob.status === C.STATUSES.RUNNING && this.liveJob.speed
                ? this.liveJob.speed
                : null,
            eta:
              this.liveJob.status === C.STATUSES.RUNNING && this.liveJob.eta
                ? this.liveJob.eta
                : null,
          };
        }
        const queued = Array.isArray(this.jobsState.queued)
          ? this.jobsState.queued
          : [];
        const qIndex = queued.findIndex((item) => item && item.filepath === target);
        if (qIndex >= 0) {
          return {
            state: C.STATUSES.QUEUED,
            jobId: queued[qIndex].id,
            queuePos: qIndex + 1,
            percent: C.JOB_UI.MIN_PROGRESS_PCT,
            stageLabel: "Queued",
            speed: null,
            eta: null,
          };
        }
        return null;
      },

      isFileBusy(file) {
        return Boolean(this.getFileJobStatus(file));
      },

      _busyLockMessage(file) {
        const status = this.getFileJobStatus(file);
        const name = (file && file.filename) || "This file";
        if (status && status.state === C.STATUSES.QUEUED) {
          return `${name} is in the job queue (#${status.queuePos}). Remove it from the job queue to modify.`;
        }
        return `${name} is currently processing.`;
      },

      isFileScanning(file) {
        return Boolean(
          file && file.scan_status === C.FILE_SCAN_STATUSES.SCANNING
        );
      },

      isFileScanError(file) {
        return Boolean(file && file.scan_status === C.FILE_SCAN_STATUSES.ERROR);
      },

      isFileLocked(file) {
        return this.isFileBusy(file) || this.isFileScanning(file);
      },

      fileBusyProgressWidth(file) {
        const status = this.getFileJobStatus(file);
        if (!status || status.state !== C.STATUSES.RUNNING) {
          return C.JOB_UI.MIN_PROGRESS_PCT;
        }
        return Math.max(
          C.JOB_UI.INDETERMINATE_FLOOR_PCT,
          Math.min(C.JOB_UI.MAX_PROGRESS_PCT, Number(status.percent || 0))
        );
      },

      get editorActiveJob() {
        return this.getFileJobStatus(this.editorFile);
      },

      get isEditorFileBusy() {
        return Boolean(this.editorActiveJob);
      },

      get isContextMenuFileBusy() {
        return Boolean(
          this.contextMenu &&
            this.contextMenu.kind === "file" &&
            this.isFileBusy(this.contextMenu.file)
        );
      },

      get isContextMenuFileScanning() {
        return Boolean(
          this.contextMenu &&
            this.contextMenu.kind === "file" &&
            this.isFileScanning(this.contextMenu.file)
        );
      },

      get isContextMenuFileScanError() {
        return Boolean(
          this.contextMenu &&
            this.contextMenu.kind === "file" &&
            this.isFileScanError(this.contextMenu.file)
        );
      },

      get hasOpenOverlay() {
        return Boolean(
          this.scanMenuOpen ||
            this.contextMenu ||
            this.infoModal ||
            this.verifyModal ||
            this.deleteModal ||
            this.renameModal ||
            this.newFolderModal ||
            this.folderPickerOpen ||
            this.importTrackModal ||
            this.chaptersModal ||
            this.splitModal ||
            this.joinModal ||
            this.splitJoinConfirmModal ||
            this.addAudioModalOpen ||
            this.addAudioMenuOpen ||
            this.jobsDrawerOpen
        );
      },

      // Mobile Pull-to-Refresh handlers
      onPullTouchStart(event) {
        const touches = event && event.touches ? event.touches : [];
        const windowScrollY = window.scrollY || document.documentElement?.scrollTop || 0;
        const libraryScrollTop =
          this.route === C.ROUTES.LIBRARY && this.$refs?.libraryScrollContainer
            ? this.$refs.libraryScrollContainer.scrollTop || 0
            : 0;
        const scrollY = Math.max(windowScrollY, libraryScrollTop);
        const canStart = PR.shouldStartPull(
          {
            viewportWidth: window.innerWidth,
            scrollY,
            touchCount: touches.length,
            hasOpenOverlay: this.hasOpenOverlay,
            isBlockedTarget: PR.isInteractiveOrScrollableTarget(event?.target),
            isRefreshing: this.pullRefresh.refreshing,
          },
          C.PULL_REFRESH
        );
        if (!canStart) {
          this.pullRefresh.tracking = false;
          return;
        }
        this.pullRefresh.tracking = true;
        this.pullRefresh.pulling = false;
        this.pullRefresh.startX = touches[0].clientX;
        this.pullRefresh.startY = touches[0].clientY;
      },

      onPullTouchMove(event) {
        if (!this.pullRefresh.tracking || this.pullRefresh.refreshing) return;
        const touches = event && event.touches ? event.touches : [];
        if (touches.length !== 1) {
          this.resetPullRefresh();
          return;
        }
        const scrollY = window.scrollY || document.documentElement?.scrollTop || 0;
        if (scrollY > 0 && !this.pullRefresh.pulling) {
          this.pullRefresh.tracking = false;
          return;
        }

        const deltaX = touches[0].clientX - this.pullRefresh.startX;
        const deltaY = touches[0].clientY - this.pullRefresh.startY;
        if (!this.pullRefresh.pulling) {
          if (deltaY <= C.PULL_REFRESH.MIN_START_DELTA_PX) return;
          if (PR.shouldCancelForHorizontal(deltaX, deltaY)) {
            this.pullRefresh.tracking = false;
            return;
          }
          this.pullRefresh.pulling = true;
        }

        if (deltaY <= 0) {
          this.resetPullRefresh();
          return;
        }

        if (event.cancelable) {
          event.preventDefault();
        }
        const metrics = PR.computePullMetrics(deltaY, C.PULL_REFRESH);
        this.pullRefresh.distancePx = metrics.distancePx;
        this.pullRefresh.progress = metrics.progress;
        this.pullRefresh.ready = metrics.ready;
        this.pullRefresh.rotationDeg = metrics.rotationDeg;
      },

      onPullTouchEnd() {
        if (!this.pullRefresh.tracking && !this.pullRefresh.pulling) return;
        const shouldTrigger =
          this.pullRefresh.pulling &&
          this.pullRefresh.ready &&
          !this.pullRefresh.refreshing;
        this.pullRefresh.tracking = false;
        this.pullRefresh.pulling = false;

        if (shouldTrigger) {
          this.performPullRefresh();
        } else {
          this.resetPullRefresh();
        }
      },

      resetPullRefresh() {
        this.pullRefresh.tracking = false;
        this.pullRefresh.pulling = false;
        if (!this.pullRefresh.refreshing) {
          this.pullRefresh.distancePx = 0;
          this.pullRefresh.progress = 0;
          this.pullRefresh.ready = false;
          this.pullRefresh.rotationDeg = 0;
        }
      },

      async performPullRefresh() {
        if (this.pullRefresh.refreshing) return;
        this.pullRefresh.refreshing = true;
        this.pullRefresh.distancePx = C.PULL_REFRESH.HOLD_HEIGHT_PX;
        this.pullRefresh.ready = true;
        this._connectStreams();

        const minDelay = new Promise((resolve) =>
          setTimeout(resolve, C.PULL_REFRESH.MIN_REFRESH_DISPLAY_MS)
        );
        try {
          const tasks = [minDelay];
          if (this.route === C.ROUTES.LIBRARY) {
            tasks.push(
              this.loadLibrary({ preserveSelection: true }),
              this.loadDashboard(),
              this.loadJobs()
            );
          } else if (this.route === C.ROUTES.JOBS) {
            tasks.push(this.loadJobs(), this.loadDashboard());
          } else if (this.route === C.ROUTES.SETTINGS) {
            tasks.push(
              this.loadUserSettings(),
              this.loadMaintenanceStatus(),
              this.loadJobs()
            );
          } else if (this.route === C.ROUTES.EDITOR && this.editorFileId) {
            if (this.editorHasChanges || this.isEditorFileBusy) {
              tasks.push(this.loadJobs());
              if (this.editorHasChanges) {
                this.showToast(
                  "Synced live status (unsaved edits preserved).",
                  "info"
                );
              }
            } else {
              tasks.push(this.loadEditor(this.editorFileId), this.loadJobs());
            }
          } else {
            tasks.push(this.loadDashboard(), this.loadJobs());
          }
          await Promise.all(tasks);
        } finally {
          this.pullRefresh.refreshing = false;
          this.resetPullRefresh();
        }
      },

      get scanPercent() {
        if (!this.scanProgress.total || this.scanProgress.total <= 0) return 0;
        return Math.min(
          100,
          Math.round((this.scanProgress.scanned / this.scanProgress.total) * 100)
        );
      },

      get showGlobalPill() {
        return (this.isJobRunning || this.isScanRunning) && !this.jobsDrawerOpen;
      },

      get globalPillTitle() {
        if (this.isJobRunning) {
          return JL
            ? JL.formatGlobalPillSummary(this.activeJobsList).title
            : "Active Job";
        }
        return "Library Scan";
      },

      get globalPillText() {
        if (this.isJobRunning) {
          if (JL) {
            return JL.formatGlobalPillSummary(this.activeJobsList).text;
          }
          const speedPart = this.liveJob.speed ? ` (${this.liveJob.speed})` : "";
          return `${this.activeJobStageLabel} — ${this.activeJobPercent}%${speedPart}`;
        }
        if (this.isScanRunning) {
          if (this.scanProgress.total > 0) {
            return `Scanning ${this.scanProgress.scanned} / ${this.scanProgress.total} files (${this.scanPercent}%)`;
          }
          return "Scanning library…";
        }
        return "";
      },

      get globalPillPercent() {
        if (this.isJobRunning) {
          return JL
            ? JL.formatGlobalPillSummary(this.activeJobsList).percent
            : this.activeJobPercent;
        }
        if (this.isScanRunning) return this.scanPercent;
        return 0;
      },

      get hasLibraryEmptyState() {
        return (
          !this.dashboardLoading &&
          this.dashboard.stats.total_files === 0 &&
          !this.dashboard.stats.last_scan_at &&
          !this.isScanRunning
        );
      },

      get hasActiveFilters() {
        return Boolean(
          this.needsConversion ||
          this.noDolby ||
          this.hasMetadata ||
          this.audioType ||
          this.audioCodec ||
          this.videoCodec ||
          this.resolution ||
          this.dynamicRange ||
          this.audioChannels ||
          this.audioLanguage ||
          this.noSubtitles ||
          this.isGlobalSearchActive
        );
      },

      get visibleWorkflowChips() {
        const candidates = [
          {
            key: C.FILTERS.ALL,
            label: "All",
            count: null,
            active:
              !this.needsConversion &&
              !this.noDolby &&
              !this.hasMetadata &&
              !this.audioType &&
              !this.audioCodec &&
              !this.videoCodec &&
              !this.resolution &&
              !this.dynamicRange &&
              !this.audioChannels &&
              !this.audioLanguage &&
              !this.noSubtitles,
          },
          {
            key: C.FILTERS.NEEDS_CONVERSION,
            label: "Needs Conversion",
            count: this.facets.needs_conversion || 0,
            active: this.needsConversion,
          },
          {
            key: C.FILTERS.HAS_METADATA,
            label: "Has Metadata",
            count: this.facets.has_metadata || 0,
            active: this.hasMetadata,
          },
        ];
        return candidates.filter(
          (chip) =>
            chip.key === C.FILTERS.ALL || chip.count > 0 || chip.active
        );
      },

      get visibleAudioChips() {
        const list = Array.isArray(this.facets.audio_types)
          ? [...this.facets.audio_types]
          : [];
        if (
          this.audioType &&
          !list.some(
            (entry) =>
              entry.label.toLowerCase() === this.audioType.toLowerCase()
          )
        ) {
          list.unshift({ label: this.audioType, count: 0 });
        }
        return list;
      },

      // Editor computed getters
      get editorAudioTracks() {
        if (!this.editor) return [];
        return this.editor.tracks.filter((t) => t.type === "audio");
      },

      get editorAvailableAudioOptions() {
        return Ed.getAvailableAddAudioOptions(this.editor);
      },

      get editorRecommendedAudioOptions() {
        return Ed.getRecommendedAddAudioOptions(
          this.editor,
          this.activePlaybackProfile,
          this.userSettings
        ).map((opt) => ({
          ...opt,
          defaultBitrate: this._resolveDefaultBitrateForDraft(
            opt.codec,
            opt.resolvedChannels
          ),
        }));
      },

      get editorDraftOption() {
        if (!this.addAudioDraft) return null;
        return (
          this.editorAvailableAudioOptions.find(
            (opt) => opt.codec === this.addAudioDraft.targetCodec
          ) || null
        );
      },

      get editorDraftCodecMeta() {
        if (!this.addAudioDraft) return null;
        return Ed.getCodecMeta(this.addAudioDraft.targetCodec);
      },

      get editorDraftSourceTrack() {
        if (!this.addAudioDraft || !this.editor) return null;
        return (
          this.editor.tracks.find(
            (t) =>
              t.type === "audio" &&
              t.id === Number(this.addAudioDraft.sourceTrackId)
          ) || null
        );
      },

      get editorDraftAvailableCodecs() {
        return Ed.getAvailableTargetCodecs(this.editorDraftSourceTrack);
      },

      get editorDraftChannelOptions() {
        if (!this.addAudioDraft) return [];
        return Ed.getAvailableChannelOptions(
          this.editorDraftSourceTrack,
          this.addAudioDraft.targetCodec
        );
      },

      get editorDraftResolvedChannels() {
        if (!this.addAudioDraft) return C.EDITOR.MAX_DOLBY_CHANNELS;
        const src = this.editorDraftSourceTrack;
        return Ed.resolveTargetChannels(
          src ? src.audio_channels : C.EDITOR.MAX_DOLBY_CHANNELS,
          this.addAudioDraft.targetCodec,
          this.addAudioDraft.targetChannels
        );
      },

      get editorDraftBitrateConfig() {
        if (!this.addAudioDraft) return { options: [], defaultBitrate: null };
        return Ed.getBitrateConfigFor(
          this.addAudioDraft.targetCodec,
          this.editorDraftResolvedChannels
        );
      },

      get editorDraftNotices() {
        if (!this.addAudioDraft) return [];
        return Ed.getConversionNotices(
          this.editorDraftSourceTrack,
          this.addAudioDraft.targetCodec,
          this.editorDraftResolvedChannels
        );
      },

      get editorDraftBlockStatus() {
        if (!this.addAudioDraft) return { blocked: false, reason: null };
        return Ed.isConversionCombinationBlocked(
          this.editorDraftSourceTrack,
          this.addAudioDraft.targetCodec,
          this.editorDraftResolvedChannels
        );
      },

      get editorDraftAdvancedSummary() {
        if (!this.addAudioDraft) return "";
        const meta = this.editorDraftCodecMeta;
        const codecName = (meta && (meta.displayLabel || meta.label)) || "";
        const resolvedCh = this.editorDraftResolvedChannels;
        const chLabel = Ed.formatChannelLabel(resolvedCh);
        const src = this.editorDraftSourceTrack;
        const srcCh = Number((src && src.audio_channels) || 0) || C.EDITOR.MAX_DOLBY_CHANNELS;
        const chText =
          this.addAudioDraft.targetChannels === null && resolvedCh === srcCh
            ? `Match (${chLabel})`
            : chLabel;
        const rateText =
          meta && meta.isLossless ? "Lossless" : this.addAudioDraft.bitrate || "";
        const langText = this.addAudioDraft.language || C.EDITOR.DEFAULT_LANGUAGE;
        return [codecName, chText, rateText, langText].filter(Boolean).join(" · ");
      },

      get editorDisplayTracks() {
        return Ed.buildDisplayTracks(this.editor);
      },

      get editorAllVideoUnchecked() {
        return Ed.hasUncheckedAllVideo(this.editor);
      },

      get editorKeptTrackCount() {
        return Ed.countEffectiveKeptTracks(this.editor);
      },

      get editorHasChanges() {
        return Ed.hasPendingChanges(this.editor, this.editorFile);
      },

      get editorIsInstantHeaderEdit() {
        return Ed.isInstantHeaderEditEligible(this.editor, this.editorFile);
      },

      get editorInstantEditDeletesAttachments() {
        return Ed.willInstantEditDeleteAttachments(this.editor, this.editorFile);
      },

      get editorAdvancedActiveCount() {
        return Ed.countAdvancedActiveOptions(this.editor, this.editorFile);
      },

      get editorAllAttachmentsKept() {
        if (
          !this.editor ||
          !Array.isArray(this.editor.attachments) ||
          this.editor.attachments.length === 0
        ) {
          return false;
        }
        return this.editor.attachments.every((att) => att.enabled);
      },

      toggleTrackFlagsDrawer(track) {
        if (!track || !track.enabled) return;
        track.flagsOpen = !track.flagsOpen;
      },

      applyCustomTrackLanguage(track) {
        if (!track || !track.enabled) return;
        const raw = String(track.customLangInput || "").trim();
        if (!raw) {
          track.customLangError = "Enter a BCP-47 tag (e.g. es-419, pt-BR, zh-Hans, en-IN).";
          return;
        }
        if (!Ed.isValidBcp47Tag(raw)) {
          track.customLangError =
            "Invalid BCP-47 tag — use ISO-639 + optional script/region (e.g. es-419, pt-BR, zh-Hans).";
          return;
        }
        track.language = Ed.normalizeBcp47Tag(raw);
        track.customLangInput = "";
        track.customLangError = null;
      },

      _resolveScrollBehavior() {
        const S = C.UI_SCROLL;
        if (
          typeof window !== "undefined" &&
          typeof window.matchMedia === "function" &&
          window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ) {
          return S.BEHAVIOR_AUTO;
        }
        return S.BEHAVIOR_SMOOTH;
      },

      _scrollElementIntoModalView(containerEl, targetEl) {
        if (!targetEl) return;
        const S = C.UI_SCROLL;
        const behavior = this._resolveScrollBehavior();
        const padPx = S.PANEL_BOTTOM_PADDING_PX;

        if (
          containerEl &&
          typeof containerEl.getBoundingClientRect === "function" &&
          typeof targetEl.getBoundingClientRect === "function"
        ) {
          const containerRect = containerEl.getBoundingClientRect();
          const targetRect = targetEl.getBoundingClientRect();
          const overflowBottom = targetRect.bottom - containerRect.bottom;
          if (overflowBottom > 0) {
            const nextTop = containerEl.scrollTop + overflowBottom + padPx;
            if (typeof containerEl.scrollTo === "function") {
              containerEl.scrollTo({ top: nextTop, behavior });
            } else {
              containerEl.scrollTop = nextTop;
            }
          }
          return;
        }

        if (typeof targetEl.scrollIntoView === "function") {
          targetEl.scrollIntoView({
            behavior,
            block: S.BLOCK_END,
          });
        }
      },

      toggleEditorAdvanced() {
        if (!this.editor) return;
        const willOpen = !this.editor.advancedOpen;
        this.editor.advancedOpen = willOpen;
        if (!willOpen) return;

        this._scrollEditorAdvancedIntoView();
      },

      _scrollEditorAdvancedIntoView() {
        const scrollIntoView = () => {
          const refs = this.$refs || {};
          this._scrollElementIntoModalView(
            refs.editorScrollBody || null,
            refs.editorAdvancedPanel || null
          );
        };
        if (typeof this.$nextTick === "function") {
          this.$nextTick(scrollIntoView);
        } else {
          Promise.resolve().then(scrollIntoView);
        }
      },

      get cliPreviewFingerprint() {
        if (
          !this.editor ||
          !this.editorFile ||
          !this.editor.advancedOpen ||
          !this.cliPreview ||
          !this.cliPreview.open
        ) {
          return "";
        }
        try {
          return JSON.stringify(Ed.buildJobRequestPayload(this.editor, this.editorFile));
        } catch (_err) {
          return "";
        }
      },

      _cancelScheduledCliPreview() {
        if (this._cliPreviewTimer !== null) {
          clearTimeout(this._cliPreviewTimer);
          this._cliPreviewTimer = null;
        }
      },

      _resetCliPreview() {
        this._cancelScheduledCliPreview();
        this._cliPreviewReqSeq = (this._cliPreviewReqSeq || 0) + 1;
        this._lastCliPreviewFingerprint = "";
        this.cliPreview = { open: false, loading: false, error: null, data: null };
      },

      _scheduleCliPreviewRefresh() {
        this._cancelScheduledCliPreview();
        const delayMs =
          (C.CLI_PREVIEW && Number(C.CLI_PREVIEW.DEBOUNCE_MS)) || 180;
        this._cliPreviewTimer = setTimeout(() => {
          this._cliPreviewTimer = null;
          if (
            this.editor &&
            this.editorFile &&
            this.editor.advancedOpen &&
            this.cliPreview &&
            this.cliPreview.open
          ) {
            this.refreshCliPreview();
          }
        }, delayMs);
      },

      toggleCliPreviewPanel() {
        if (!this.editor || !this.editorFile) return;
        const willOpen = !this.cliPreview.open;
        this.cliPreview = { ...this.cliPreview, open: willOpen };
        if (willOpen) {
          this.refreshCliPreview();
        } else {
          this._cancelScheduledCliPreview();
        }
      },

      async refreshCliPreview() {
        if (!this.editor || !this.editorFile) return;
        this._cancelScheduledCliPreview();
        const reqSeq = (this._cliPreviewReqSeq || 0) + 1;
        this._cliPreviewReqSeq = reqSeq;

        let payload;
        try {
          payload = Ed.buildJobRequestPayload(this.editor, this.editorFile);
          this._lastCliPreviewFingerprint = JSON.stringify(payload);
        } catch (err) {
          this.cliPreview = {
            ...this.cliPreview,
            loading: false,
            error: (err && err.message) || "Unable to build CLI preview payload.",
            data: null,
          };
          return;
        }

        this.cliPreview = {
          ...this.cliPreview,
          open: true,
          loading: true,
          error: null,
        };
        try {
          const data = await Api.previewJobCommand(payload);
          if (
            reqSeq !== this._cliPreviewReqSeq ||
            !this.editor ||
            !this.cliPreview ||
            !this.cliPreview.open
          ) {
            return;
          }
          this.cliPreview = {
            ...this.cliPreview,
            loading: false,
            error: null,
            data,
          };
        } catch (err) {
          if (
            reqSeq !== this._cliPreviewReqSeq ||
            !this.editor ||
            !this.cliPreview ||
            !this.cliPreview.open
          ) {
            return;
          }
          this.cliPreview = {
            ...this.cliPreview,
            loading: false,
            error: (err && err.message) || "Failed to generate CLI preview.",
            data: null,
          };
        }
      },

      async _writeTextToClipboard(text) {
        const value = String(text || "");
        if (!value) return false;
        try {
          if (
            typeof navigator !== "undefined" &&
            navigator.clipboard &&
            typeof navigator.clipboard.writeText === "function"
          ) {
            await navigator.clipboard.writeText(value);
            return true;
          }
        } catch (_err) {
          // Fall back to execCommand for non-HTTPS LAN origins
        }
        try {
          if (
            typeof document !== "undefined" &&
            document.body &&
            typeof document.createElement === "function" &&
            typeof document.execCommand === "function"
          ) {
            const ta = document.createElement("textarea");
            ta.value = value;
            ta.setAttribute("readonly", "");
            ta.style.position = "fixed";
            ta.style.top = "-9999px";
            ta.style.left = "-9999px";
            ta.style.opacity = "0";
            document.body.appendChild(ta);
            ta.focus();
            ta.select();
            if (typeof ta.setSelectionRange === "function") {
              ta.setSelectionRange(0, value.length);
            }
            const copied = Boolean(document.execCommand("copy"));
            document.body.removeChild(ta);
            if (copied) return true;
          }
        } catch (_err) {
          // Clipboard copy truly unavailable
        }
        return false;
      },

      async copyCliCommand(text) {
        const value = String(text || "").trim();
        if (!value) return;
        const ok = await this._writeTextToClipboard(value);
        if (ok) {
          this.showToast("CLI command copied to clipboard.", "success");
          return;
        }
        this.showToast("Copy unavailable in this browser context.", "error");
      },

      _revokeObjectUrl(url) {
        if (url && typeof URL !== "undefined" && typeof URL.revokeObjectURL === "function") {
          try {
            URL.revokeObjectURL(url);
          } catch (_err) {
            // Ignore revoke failures
          }
        }
      },

      _cleanupEditorAttachmentPreviews({ deleteStagedUploads = false } = {}) {
        if (!this.editor || !Array.isArray(this.editor.addedAttachments)) return;
        for (const att of this.editor.addedAttachments) {
          if (att && att.previewObjectUrl) {
            this._revokeObjectUrl(att.previewObjectUrl);
            att.previewObjectUrl = null;
          }
          if (
            deleteStagedUploads &&
            att &&
            att.source === C.EXTERNAL_TRACKS.SOURCE_UPLOAD &&
            att.uploadId
          ) {
            Api.deleteUploadedTrack(att.uploadId).catch(() => {});
            att.uploadId = null;
          }
        }
      },

      openAddAttachmentModal(replaceAtt = null) {
        if (!this.editor || !this.editorFile || this.isEditorFileBusy) return;
        const isReplace = Boolean(replaceAtt && replaceAtt.id !== undefined);
        const origName = isReplace ? String(replaceAtt.file_name || "").trim() : "";
        const initialDir = Ed.normalizeDisplayFolder(this.editorFile.folder);
        this.addAttachmentModal = {
          isReplace,
          replaceAttachmentId: isReplace ? replaceAtt.id : null,
          replaceOriginalName: origName,
          source: C.EXTERNAL_TRACKS.SOURCE_UPLOAD,
          path: "",
          uploadId: null,
          originalFilename: "",
          attachmentName: origName,
          mimeType: "",
          description: isReplace ? String(replaceAtt.description || "") : "",
          sizeBytes: 0,
          useCoverPreset: isReplace ? /^cover\./i.test(origName) : true,
          previewObjectUrl: null,
          previewStorageUrl: null,
          storageDir: initialDir,
          storageSubfolders: [],
          storageFiles: [],
          storageLoading: false,
          storageError: null,
          uploading: false,
          uploadProgress: 0,
          error: null,
        };
      },

      closeAddAttachmentModal() {
        const modal = this.addAttachmentModal;
        this.addAttachmentModal = null;
        if (!modal) return;
        if (modal.previewObjectUrl) {
          this._revokeObjectUrl(modal.previewObjectUrl);
        }
        if (modal.uploadId) {
          Api.deleteUploadedTrack(modal.uploadId).catch(() => {});
        }
      },

      async loadAddAttachmentStorageDir(rawDir = null) {
        if (!this.addAttachmentModal) return;
        const dir = FT.normalizeFolderPath(
          rawDir !== null ? rawDir : this.addAttachmentModal.storageDir
        );
        this.addAttachmentModal.storageDir = dir;
        this.addAttachmentModal.storageLoading = true;
        this.addAttachmentModal.storageError = null;
        try {
          const data = await Api.listFolders(dir, {
            includeFiles: true,
            kind: C.ATTACHMENTS.UPLOAD_KIND,
          });
          if (!this.addAttachmentModal) return;
          this.addAttachmentModal.storageDir = data.path || dir;
          this.addAttachmentModal.storageSubfolders = data.entries || [];
          this.addAttachmentModal.storageFiles = data.files || [];
        } catch (err) {
          if (this.addAttachmentModal) {
            this.addAttachmentModal.storageError =
              (err && err.message) || "Failed to browse storage folder.";
          }
        } finally {
          if (this.addAttachmentModal) {
            this.addAttachmentModal.storageLoading = false;
          }
        }
      },

      _applyAttachmentNamingDefaults(modal, pickedFilename) {
        const isImg = Ed.isImageFilename(pickedFilename);
        if (modal.isReplace && modal.replaceOriginalName) {
          modal.attachmentName =
            isImg && modal.useCoverPreset
              ? Ed.buildCoverAttachmentName(pickedFilename)
              : Ed.buildReplacementAttachmentName(modal.replaceOriginalName, pickedFilename);
        } else if (isImg && modal.useCoverPreset) {
          modal.attachmentName = Ed.buildCoverAttachmentName(pickedFilename);
        } else {
          modal.attachmentName = pickedFilename;
        }
      },

      toggleAttachmentCoverPreset() {
        const modal = this.addAttachmentModal;
        if (!modal || !modal.originalFilename) return;
        this._applyAttachmentNamingDefaults(modal, modal.originalFilename);
      },

      selectStorageAttachmentFile(fileEntry) {
        const modal = this.addAttachmentModal;
        if (!modal || !fileEntry) return;
        if (modal.previewObjectUrl) {
          this._revokeObjectUrl(modal.previewObjectUrl);
          modal.previewObjectUrl = null;
        }
        if (modal.uploadId) {
          Api.deleteUploadedTrack(modal.uploadId).catch(() => {});
          modal.uploadId = null;
        }
        modal.source = C.EXTERNAL_TRACKS.SOURCE_STORAGE;
        modal.path = fileEntry.path;
        modal.originalFilename = fileEntry.name;
        modal.sizeBytes = Number(fileEntry.size_bytes || 0);
        modal.mimeType = Ed.detectAttachmentMimeType(fileEntry.name);
        modal.error = null;
        modal.previewStorageUrl = Ed.isImageFilename(fileEntry.name)
          ? Api.buildOtherFileThumbnailUrl(fileEntry.path)
          : null;
        this._applyAttachmentNamingDefaults(modal, fileEntry.name);
      },

      async handleAttachmentUploadFileChange(event) {
        const modal = this.addAttachmentModal;
        if (!modal) return;
        const input = event && event.target;
        const file = input && input.files && input.files[0];
        if (!file) return;

        const maxBytes = C.ATTACHMENTS.MAX_UPLOAD_MB * 1024 * 1024;
        if (file.size > maxBytes) {
          modal.error = `Attachment exceeds ${C.ATTACHMENTS.MAX_UPLOAD_MB} MB limit.`;
          return;
        }

        const prevUploadId = modal.uploadId;
        if (modal.previewObjectUrl) {
          this._revokeObjectUrl(modal.previewObjectUrl);
          modal.previewObjectUrl = null;
        }
        modal.previewStorageUrl = null;
        modal.uploading = true;
        modal.uploadProgress = 0;
        modal.error = null;

        let localObjectUrl = null;
        if (
          Ed.isImageFilename(file.name) &&
          typeof URL !== "undefined" &&
          typeof URL.createObjectURL === "function"
        ) {
          localObjectUrl = URL.createObjectURL(file);
          modal.previewObjectUrl = localObjectUrl;
        }

        try {
          const staged = await Api.uploadExternalTrack(
            C.ATTACHMENTS.UPLOAD_KIND,
            file,
            (pct) => {
              if (this.addAttachmentModal) {
                this.addAttachmentModal.uploadProgress = pct;
              }
            }
          );
          if (!this.addAttachmentModal) {
            if (localObjectUrl) this._revokeObjectUrl(localObjectUrl);
            Api.deleteUploadedTrack(staged.upload_id).catch(() => {});
            return;
          }
          if (prevUploadId) {
            Api.deleteUploadedTrack(prevUploadId).catch(() => {});
          }
          this.addAttachmentModal.source = C.EXTERNAL_TRACKS.SOURCE_UPLOAD;
          this.addAttachmentModal.uploadId = staged.upload_id;
          this.addAttachmentModal.path = "";
          this.addAttachmentModal.originalFilename = staged.original_filename;
          this.addAttachmentModal.sizeBytes = Number(staged.size_bytes || 0);
          this.addAttachmentModal.mimeType = Ed.detectAttachmentMimeType(
            staged.original_filename
          );
          this.addAttachmentModal.uploadProgress = 100;
          this._applyAttachmentNamingDefaults(
            this.addAttachmentModal,
            staged.original_filename
          );
        } catch (err) {
          if (localObjectUrl) {
            this._revokeObjectUrl(localObjectUrl);
            if (this.addAttachmentModal) {
              this.addAttachmentModal.previewObjectUrl = null;
            }
          }
          if (this.addAttachmentModal) {
            this.addAttachmentModal.error =
              (err && err.message) || "Failed to upload attachment.";
          }
        } finally {
          if (this.addAttachmentModal) {
            this.addAttachmentModal.uploading = false;
          }
          if (input) input.value = "";
        }
      },

      commitAddAttachmentModal() {
        const modal = this.addAttachmentModal;
        if (!this.editor || !modal || modal.uploading) return;
        if (modal.source === C.EXTERNAL_TRACKS.SOURCE_STORAGE && !modal.path) {
          modal.error = "Select an image or font file from storage.";
          return;
        }
        if (modal.source === C.EXTERNAL_TRACKS.SOURCE_UPLOAD && !modal.uploadId) {
          modal.error = "Upload an image or font file first.";
          return;
        }
        const cleanName = String(modal.attachmentName || "").trim();
        if (!cleanName || cleanName.includes("/") || cleanName.includes("\\") || cleanName.startsWith(".")) {
          modal.error = "Enter a valid attachment filename (e.g. cover.jpg or Font.ttf).";
          return;
        }

        if (modal.isReplace && modal.replaceAttachmentId !== null) {
          const target = (this.editor.attachments || []).find(
            (a) => a.id === modal.replaceAttachmentId
          );
          if (target) target.enabled = false;
        }

        const seq = this.editor.nextAttachmentSeq || 1;
        this.editor.nextAttachmentSeq = seq + 1;
        this.editor.addedAttachments = [
          ...(this.editor.addedAttachments || []),
          {
            id: `att-${seq}`,
            source: modal.source,
            path: modal.source === C.EXTERNAL_TRACKS.SOURCE_STORAGE ? modal.path : null,
            uploadId: modal.source === C.EXTERNAL_TRACKS.SOURCE_UPLOAD ? modal.uploadId : null,
            originalFilename: modal.originalFilename,
            attachmentName: cleanName,
            mimeType: modal.mimeType || Ed.detectAttachmentMimeType(cleanName),
            description: String(modal.description || "").trim(),
            sizeBytes: Number(modal.sizeBytes || 0),
            previewObjectUrl: modal.previewObjectUrl || null,
            previewUrl: modal.previewObjectUrl || modal.previewStorageUrl || null,
            replacesId: modal.replaceAttachmentId,
          },
        ];

        // Ownership of uploadId & previewObjectUrl transferred to editor.addedAttachments
        this.addAttachmentModal = null;
      },

      removeAddedAttachment(attId) {
        if (!this.editor || !Array.isArray(this.editor.addedAttachments)) return;
        const idx = this.editor.addedAttachments.findIndex((a) => a.id === attId);
        if (idx === -1) return;
        const [removed] = this.editor.addedAttachments.splice(idx, 1);
        if (removed && removed.previewObjectUrl) {
          this._revokeObjectUrl(removed.previewObjectUrl);
        }
        if (
          removed &&
          removed.source === C.EXTERNAL_TRACKS.SOURCE_UPLOAD &&
          removed.uploadId
        ) {
          Api.deleteUploadedTrack(removed.uploadId).catch(() => {});
        }
      },

      get editorDraftAudioDynamicsOption() {
        const mode =
          (this.addAudioDraft && this.addAudioDraft.audioDynamics) ||
          C.EDITOR.AUDIO_DYNAMICS_ORIGINAL ||
          "original";
        return (
          (C.EDITOR.AUDIO_DYNAMICS_OPTIONS || []).find((opt) => opt.id === mode) ||
          (C.EDITOR.AUDIO_DYNAMICS_OPTIONS || [])[0] ||
          null
        );
      },

      get editorIsMp4() {
        return Ed.isMp4File(this.editorFile);
      },

      get editorOutputPreview() {
        return Ed.buildOutputPreview(this.editor, this.editorFile);
      },

      get folderTreeRows() {
        return FT.flattenFolderTree(this.folderTree);
      },

      get isDirView() {
        return this.libraryView === C.LIBRARY_VIEWS.DIR;
      },

      get librarySearchPlaceholder() {
        const count =
          Number(this.totalFiles) > 0
            ? Number(this.totalFiles)
            : Number((this.dashboard && this.dashboard.stats && this.dashboard.stats.total_files) || 0);
        if (count > 0) {
          return `Search ${count.toLocaleString()} ${count === 1 ? "file" : "files"}…`;
        }
        return "Search files, movies, shows…";
      },

      get isGlobalSearchActive() {
        return Boolean(String(this.appliedSearchQuery || "").trim());
      },

      get showSubfolders() {
        return this.isDirView && !this.isGlobalSearchActive;
      },

      get isGridLayout() {
        return (
          this.showSubfolders &&
          this.folderLayout === C.FOLDER_LAYOUTS.GRID
        );
      },

      get currentDirBreadcrumbs() {
        return FT.buildBreadcrumbs(this.currentDir, { includeRoot: true });
      },

      get editorFolderBreadcrumbs() {
        if (!this.editorFile) return [];
        return FT.buildBreadcrumbs(this.editorFile.folder, { includeRoot: false });
      },

      get editorParentFolderPath() {
        if (!this.editorFile) return C.FOLDER_TREE.ROOT_PATH;
        return FT.normalizeFolderPath(this.editorFile.folder);
      },

      get editorBackLabel() {
        const origin = this._getLibraryReturnOrigin();
        if (origin && origin.hash) {
          const base =
            origin.view === C.LIBRARY_VIEWS.LIST
              ? "Back to Library"
              : `Back to ${FT.getParentFolderName(
                  origin.folder || (this.editorFile && this.editorFile.folder)
                )}`;
          return origin.page > C.PAGINATION.DEFAULT_PAGE
            ? `${base} (Page ${origin.page})`
            : base;
        }
        if (!this.editorFile) return "Back to Parent";
        return `Back to ${FT.getParentFolderName(this.editorFile.folder)}`;
      },

      get canGoUpDir() {
        return FT.normalizeFolderPath(this.currentDir) !== C.FOLDER_TREE.ROOT_PATH;
      },

      get selectedFileCount() {
        return this.selectedFileIds.length;
      },

      get allPageFilesSelected() {
        if (!this.files || this.files.length === 0) return false;
        const selectable = this.files.filter((file) => !this.isFileLocked(file));
        if (selectable.length === 0) return false;
        return selectable.every((file) => this.selectedFileIds.includes(file.id));
      },

      get singleSelectedFile() {
        if (this.selectedFileIds.length !== 1) return null;
        return this.files.find((f) => f.id === this.selectedFileIds[0]) || null;
      },

      get editorCanSubmit() {
        if (!this.editor || !this.editorFile) return false;
        if (this.isEditorFileBusy) return false;
        if (this.editorSubmitting || !this.editorHasChanges) return false;
        if (this.editorKeptTrackCount === 0) return false;
        if (this.editorAllVideoUnchecked && !this.editor.confirmNoVideo) return false;
        if (this.editorOutputPreview.isSaveAsInvalid) return false;
        return true;
      },

      get editorPendingSummary() {
        return Ed.buildPendingSummary(this.editor, this.editorFile);
      },

      // Routing helpers
      get isEditorOpen() {
        return this.route === C.ROUTES.EDITOR;
      },

      get showLibraryViewport() {
        return this.route === C.ROUTES.LIBRARY || this.route === C.ROUTES.EDITOR;
      },

      get hasActiveModalOverlay() {
        return Boolean(
          this.isEditorOpen ||
            this.editorDiscardConfirmOpen ||
            this.chaptersModal ||
            this.splitModal ||
            this.joinModal ||
            this.splitJoinConfirmModal ||
            this.addAudioModalOpen ||
            this.importTrackModal ||
            this.folderPickerOpen ||
            this.batchModal ||
            this.inboxRuleModal ||
            this.inboxDryRunModal ||
            this.inboxRunsModal ||
            this.inboxDeleteModal ||
            this.templateModal ||
            this.templateDeleteModal ||
            this.infoModal ||
            this.verifyModal ||
            this.isSettingsOpen ||
            this.jobsDrawerOpen ||
            this.uploadDrawerOpen ||
            this.testMediaModalOpen ||
            this.deleteModal ||
            this.renameModal ||
            this.newFolderModal ||
            this.cancelJobModal ||
            this.factoryResetModalOpen ||
            this.logoutConfirmOpen
        );
      },

      _syncBodyScrollLock(locked = this.hasActiveModalOverlay) {
        if (typeof document === "undefined" || !document.body) return;
        const nextOverflow = locked ? "hidden" : "";
        if (document.body.style.overflow !== nextOverflow) {
          document.body.style.overflow = nextOverflow;
        }
      },

      get isSettingsOpen() {
        return Boolean(this.settingsModalOpen || this.route === C.ROUTES.SETTINGS);
      },

      _normalizeSettingsSection(sectionId) {
        if (!sectionId) return sectionId;
        const legacyAudioSection =
          C.SETTINGS_SECTIONS && C.SETTINGS_SECTIONS.AUDIO_TRACKS;
        if (legacyAudioSection && sectionId === legacyAudioSection) {
          return C.SETTINGS_SECTIONS.PLAYBACK_PROFILE;
        }
        return sectionId;
      },

      openSettings(sectionId = null) {
        this.scanMenuOpen = false;
        this.folderBarMenuOpen = false;
        this.bulkActionsMenuOpen = false;
        this.closeContextMenu();
        const nextSection = this._normalizeSettingsSection(
          sectionId || C.SETTINGS_SECTIONS.APPEARANCE
        );
        this.activeSettingsSection = nextSection;
        this.mobileSettingsSection = nextSection;
        this.settingsModalOpen = true;
        this._scheduleMobileNavSync();
        this.authError = null;
        this.loadUserSettings();
        this.loadProcessingRuntime();
        this.loadMaintenanceStatus();
        this.loadInboxRules();
        this.loadBatchTemplates();
        if (this.isLocalAuthEnabled && this.authAuthenticated) {
          this.loadAuthUsers();
          this.loadApiKeys();
        }
      },

      closeSettings() {
        this.settingsModalOpen = false;
        this._scheduleMobileNavSync();
        if (this.route === C.ROUTES.SETTINGS) {
          this.navigate(this._lastNonSettingsRoute || C.ROUTES.DASHBOARD);
        }
      },

      selectWebSettingsSection(sectionId) {
        if (!sectionId) return;
        const normalized = this._normalizeSettingsSection(sectionId);
        this.activeSettingsSection = normalized;
        this.mobileSettingsSection = normalized;
      },

      toggleMobileSettingsSection(sectionId) {
        if (!sectionId) return;
        const normalized = this._normalizeSettingsSection(sectionId);
        if (this.mobileSettingsSection === normalized) {
          this.mobileSettingsSection = null;
        } else {
          this.mobileSettingsSection = normalized;
          this.activeSettingsSection = normalized;
        }
      },

      _buildCurrentLibraryHash() {
        return buildHash({
          route: C.ROUTES.LIBRARY,
          view: this.libraryView,
          needsConversion: this.needsConversion,
          noDolby: this.noDolby,
          hasMetadata: this.hasMetadata,
          audioType: this.audioType,
          audioCodec: this.audioCodec,
          videoCodec: this.videoCodec,
          resolution: this.resolution,
          dynamicRange: this.dynamicRange,
          audioChannels: this.audioChannels,
          audioLanguage: this.audioLanguage,
          noSubtitles: this.noSubtitles,
          folder: this.isDirView
            ? this.currentDir === C.FOLDER_TREE.ROOT_PATH
              ? ""
              : this.currentDir
            : "",
          q: this.searchQuery,
          sort: this.sortField,
          order: this.sortOrder,
          page: this.page,
        });
      },

      _captureLibraryOrigin(fileId = null) {
        if (this.route !== C.ROUTES.LIBRARY) return null;
        const hash = this._buildCurrentLibraryHash();
        const container = this.$refs && this.$refs.libraryScrollContainer;
        const snapshot = LR.saveOrigin({
          hash,
          page: this.page,
          view: this.libraryView,
          folder: this.isDirView ? this.currentDir : C.FOLDER_TREE.ROOT_PATH,
          scrollTop: container ? container.scrollTop : 0,
          windowScrollY:
            window.scrollY ||
            (document.documentElement && document.documentElement.scrollTop) ||
            0,
          fileId,
        });
        this.lastLibraryHash = hash;
        this._libraryReturnState = snapshot;
        return snapshot;
      },

      _getLibraryReturnOrigin() {
        if (this._libraryReturnState && this._libraryReturnState.hash) {
          return this._libraryReturnState;
        }
        const loaded = LR.loadOrigin();
        if (loaded) {
          this._libraryReturnState = loaded;
        }
        return loaded;
      },

      _cancelPendingScrollRestore() {
        if (this._scrollRestoreTimer !== null) {
          clearTimeout(this._scrollRestoreTimer);
          this._scrollRestoreTimer = null;
        }
        this._pendingLibraryScrollRestore = null;
      },

      _clearLibraryReturnOrigin({ clearPendingScroll = true } = {}) {
        this._libraryReturnState = null;
        LR.clearOrigin();
        if (clearPendingScroll) {
          this._cancelPendingScrollRestore();
        }
      },

      _scheduleLibraryScrollRestore({ consume = true, attempt = 0 } = {}) {
        const pending = this._pendingLibraryScrollRestore;
        if (!pending || this.route !== C.ROUTES.LIBRARY) return;

        if (this._scrollRestoreTimer !== null) {
          clearTimeout(this._scrollRestoreTimer);
          this._scrollRestoreTimer = null;
        }

        const runRestore = () => {
          const currentPending = this._pendingLibraryScrollRestore;
          if (!currentPending || this.route !== C.ROUTES.LIBRARY) return;
          const container =
            (this.$refs && this.$refs.libraryScrollContainer) || null;
          const result = LR.applyScrollPosition({
            container,
            win: typeof window !== "undefined" ? window : null,
            scrollTop: currentPending.scrollTop,
            windowScrollY: currentPending.windowScrollY,
          });
          const maxAttempts =
            (C.SCROLL_RESTORE && C.SCROLL_RESTORE.MAX_RESTORE_ATTEMPTS) || 4;
          const retryDelayMs =
            (C.SCROLL_RESTORE && C.SCROLL_RESTORE.RETRY_DELAY_MS) || 50;
          if (result.needsRetry && attempt < maxAttempts) {
            this._scrollRestoreTimer = setTimeout(() => {
              this._scrollRestoreTimer = null;
              this._scheduleLibraryScrollRestore({
                consume,
                attempt: attempt + 1,
              });
            }, retryDelayMs);
            return;
          }
          if (consume) {
            this._pendingLibraryScrollRestore = null;
            this._libraryReturnState = null;
            LR.clearOrigin();
          }
        };

        const scheduleFrame = () => {
          if (typeof requestAnimationFrame === "function") {
            requestAnimationFrame(runRestore);
          } else {
            runRestore();
          }
        };

        if (typeof this.$nextTick === "function") {
          this.$nextTick(scheduleFrame);
        } else {
          scheduleFrame();
        }
      },

      _scheduleLibraryFileFocus(fileId) {
        const targetId = Number(fileId);
        if (!targetId) return;
        const runFocus = () => {
          if (this.route !== C.ROUTES.LIBRARY) return;
          const root = typeof document !== "undefined" ? document : null;
          if (!root || typeof root.querySelectorAll !== "function") return;
          const matches = Array.from(
            root.querySelectorAll(`[data-file-id="${targetId}"]`)
          );
          const target =
            matches.find((el) => el && el.offsetParent !== null) ||
            matches[0] ||
            null;
          if (!target) return;
          if (typeof target.scrollIntoView === "function") {
            target.scrollIntoView({ behavior: "smooth", block: "center" });
          }
          this.highlightedFileId = targetId;
          if (this._fileFocusTimer !== null) {
            clearTimeout(this._fileFocusTimer);
          }
          this._fileFocusTimer = setTimeout(() => {
            this.highlightedFileId = null;
            this._fileFocusTimer = null;
          }, 2600);
        };
        const scheduleFrame = () => {
          if (typeof requestAnimationFrame === "function") {
            requestAnimationFrame(runFocus);
          } else {
            setTimeout(runFocus, 0);
          }
        };
        if (typeof this.$nextTick === "function") {
          this.$nextTick(scheduleFrame);
        } else {
          scheduleFrame();
        }
      },

      returnToLibraryOrigin() {
        const origin = this._getLibraryReturnOrigin();
        if (!origin || !origin.hash) return false;
        this.scanMenuOpen = false;
        this.closeContextMenu();
        this.libraryView = origin.view;
        this.lastLibraryHash = origin.hash;
        this._pendingLibraryScrollRestore = { ...origin };
        if (window.location.hash !== origin.hash) {
          window.location.hash = origin.hash;
        } else {
          this._applyHashState(origin.hash, true);
        }
        return true;
      },

      _applyHashState(rawHash, shouldLoad) {
        this.closeContextMenu();
        const prevRoute = this.route;
        const parsed = parseRouteFromHash(rawHash);
        if (parsed.route !== C.ROUTES.SETTINGS) {
          this._lastNonSettingsRoute = parsed.route;
          this.settingsModalOpen = false;
        } else {
          this.settingsModalOpen = true;
        }
        this.route = parsed.route;

        if (parsed.route === C.ROUTES.LIBRARY) {
          const origin = this._getLibraryReturnOrigin();
          if (parsed.view) {
            this.libraryView = parsed.view;
          } else if (
            origin &&
            LR.hashesMatch(origin.hash, rawHash) &&
            origin.view
          ) {
            this.libraryView = origin.view;
          }
          this.needsConversion = Boolean(parsed.needsConversion);
          this.noDolby = parsed.noDolby;
          this.hasMetadata = parsed.hasMetadata;
          this.audioType = parsed.audioType;
          this.audioCodec = parsed.audioCodec || "";
          this.videoCodec = parsed.videoCodec || "";
          this.resolution = parsed.resolution || "";
          this.dynamicRange = parsed.dynamicRange || "";
          this.audioChannels = parsed.audioChannels || "";
          this.audioLanguage = parsed.audioLanguage || "";
          this.noSubtitles = Boolean(parsed.noSubtitles);
          this.currentDir = this.isDirView
            ? FT.normalizeFolderPath(parsed.folder || C.FOLDER_TREE.ROOT_PATH)
            : C.FOLDER_TREE.ROOT_PATH;
          this.searchQuery = parsed.q;
          this.appliedSearchQuery = String(parsed.q || "").trim();
          this.sortField = parsed.sort;
          this.sortOrder = parsed.order;
          this.page = parsed.page;
          this.lastLibraryHash = buildHash({
            ...parsed,
            view: this.libraryView,
            folder: this.isDirView
              ? this.currentDir === C.FOLDER_TREE.ROOT_PATH
                ? ""
                : this.currentDir
              : "",
          });
          if (
            !this._pendingLibraryScrollRestore &&
            prevRoute &&
            prevRoute !== C.ROUTES.LIBRARY &&
            origin &&
            LR.hashesMatch(origin.hash, this.lastLibraryHash)
          ) {
            this._pendingLibraryScrollRestore = { ...origin };
          }
        } else if (parsed.route === C.ROUTES.EDITOR) {
          this.editorFileId = parsed.editorFileId;
        }
        if (parsed.route !== C.ROUTES.EDITOR) {
          this.editorDiscardConfirmOpen = false;
        }
        this._syncBodyScrollLock(this.hasActiveModalOverlay);

        if (!shouldLoad) return;
        this._loadCurrentRoute();
      },

      _computeActiveMobileNavLayers() {
        const L = (C.NAV_HISTORY && C.NAV_HISTORY.LAYERS) || {};
        const active = [];
        if (this.mobileSelectMode || (Array.isArray(this.selectedFileIds) && this.selectedFileIds.length > 0)) {
          active.push(L.SELECTION || "selection");
        }
        if (this.jobsDrawerOpen) active.push(L.JOBS_DRAWER || "jobs_drawer");
        if (this.uploadDrawerOpen) active.push(L.UPLOAD_DRAWER || "upload_drawer");
        if (this.settingsModalOpen && this.route !== C.ROUTES.SETTINGS) {
          active.push(L.SETTINGS_MODAL || "settings_modal");
        }
        if (this.batchModal) active.push(L.BATCH_MODAL || "batch_modal");
        if (this.inboxRuleModal) {
          active.push(L.INBOX_RULE_MODAL || "inbox_rule_modal");
        }
        if (this.inboxDryRunModal) {
          active.push(L.INBOX_DRY_RUN_MODAL || "inbox_dry_run_modal");
        }
        if (this.inboxRunsModal) {
          active.push(L.INBOX_RUNS_MODAL || "inbox_runs_modal");
        }
        if (this.inboxDeleteModal) {
          active.push(L.INBOX_DELETE_MODAL || "inbox_delete_modal");
        }
        if (this.templateModal) {
          active.push(L.TEMPLATE_MODAL || "template_modal");
        }
        if (this.templateDeleteModal) {
          active.push(L.TEMPLATE_DELETE_MODAL || "template_delete_modal");
        }
        if (this.testMediaModalOpen) active.push(L.TEST_MEDIA_MODAL || "test_media_modal");
        if (this.importTrackModal) active.push(L.IMPORT_TRACK_MODAL || "import_track_modal");
        if (this.chaptersModal) active.push(L.CHAPTERS_MODAL || "chapters_modal");
        if (this.splitModal) active.push(L.SPLIT_MODAL || "split_modal");
        if (this.joinModal) active.push(L.JOIN_MODAL || "join_modal");
        if (this.splitJoinConfirmModal) {
          active.push(L.SPLIT_JOIN_CONFIRM_MODAL || "split_join_confirm_modal");
        }
        if (this.addAudioModalOpen) active.push(L.ADD_AUDIO_MODAL || "add_audio_modal");
        if (this.factoryResetModalOpen) active.push(L.FACTORY_RESET_MODAL || "factory_reset_modal");
        if (this.infoModal) active.push(L.INFO_MODAL || "info_modal");
        if (this.verifyModal) active.push(L.VERIFY_MODAL || "verify_modal");
        if (this.folderPickerOpen) active.push(L.FOLDER_PICKER || "folder_picker");
        if (this.deleteModal) active.push(L.DELETE_MODAL || "delete_modal");
        if (this.renameModal) active.push(L.RENAME_MODAL || "rename_modal");
        if (this.newFolderModal) active.push(L.NEW_FOLDER_MODAL || "new_folder_modal");
        if (this.cancelJobModal) active.push(L.CANCEL_JOB_MODAL || "cancel_job_modal");
        if (this.editorDiscardConfirmOpen) {
          active.push(L.EDITOR_DISCARD_MODAL || "editor_discard_modal");
        }
        if (this.contextMenu) active.push(L.CONTEXT_MENU || "context_menu");
        if (this.bulkActionsMenuOpen) {
          active.push(L.BULK_ACTIONS_MENU || "bulk_actions_menu");
        }
        if (this.folderBarMenuOpen) active.push(L.FOLDER_BAR_MENU || "folder_bar_menu");
        if (this.scanMenuOpen) active.push(L.SCAN_MENU || "scan_menu");
        return active;
      },

      _syncMobileNavLayers() {
        if (!this._mobileNav) return;
        this._mobileNav.reconcile(this._computeActiveMobileNavLayers());
      },

      _scheduleMobileNavSync() {
        if (!this._mobileNav || this._mobileNavSyncQueued) return;
        this._mobileNavSyncQueued = true;
        const flush = () => {
          this._mobileNavSyncQueued = false;
          this._syncMobileNavLayers();
        };
        if (typeof queueMicrotask === "function") {
          queueMicrotask(flush);
        } else {
          Promise.resolve().then(flush);
        }
      },

      _dismissMobileNavLayer(layerKey) {
        const L = (C.NAV_HISTORY && C.NAV_HISTORY.LAYERS) || {};
        switch (layerKey) {
          case L.SCAN_MENU || "scan_menu":
            this.scanMenuOpen = false;
            break;
          case L.FOLDER_BAR_MENU || "folder_bar_menu":
            this.folderBarMenuOpen = false;
            break;
          case L.BULK_ACTIONS_MENU || "bulk_actions_menu":
            this.bulkActionsMenuOpen = false;
            break;
          case L.CONTEXT_MENU || "context_menu":
            this.closeContextMenu();
            break;
          case L.CANCEL_JOB_MODAL || "cancel_job_modal":
            this.closeCancelJobModal();
            break;
          case L.EDITOR_DISCARD_MODAL || "editor_discard_modal":
            this.cancelDiscardEditorChanges();
            break;
          case L.NEW_FOLDER_MODAL || "new_folder_modal":
            this.newFolderModal = null;
            break;
          case L.RENAME_MODAL || "rename_modal":
            this.renameModal = null;
            break;
          case L.DELETE_MODAL || "delete_modal":
            this.deleteModal = null;
            break;
          case L.FOLDER_PICKER || "folder_picker":
            this.closeFolderPicker();
            break;
          case L.INFO_MODAL || "info_modal":
            this.closeFileInfoModal();
            break;
          case L.VERIFY_MODAL || "verify_modal":
            this.closeVerifyFilesModal();
            break;
          case L.FACTORY_RESET_MODAL || "factory_reset_modal":
            this.closeFactoryResetModal();
            break;
          case L.ADD_AUDIO_MODAL || "add_audio_modal":
            this.closeAddAudioModal();
            break;
          case L.CHAPTERS_MODAL || "chapters_modal":
            this.closeChaptersModal();
            break;
          case L.SPLIT_JOIN_CONFIRM_MODAL || "split_join_confirm_modal":
            this.closeSplitJoinConfirmModal();
            break;
          case L.SPLIT_MODAL || "split_modal":
            this.closeSplitModal();
            break;
          case L.JOIN_MODAL || "join_modal":
            this.closeJoinModal();
            break;
          case L.IMPORT_TRACK_MODAL || "import_track_modal":
            this.closeImportTrackModal();
            break;
          case L.TEST_MEDIA_MODAL || "test_media_modal":
            this.closeTestMediaModal();
            break;
          case L.BATCH_MODAL || "batch_modal":
            this.closeBatchModal();
            break;
          case L.INBOX_DELETE_MODAL || "inbox_delete_modal":
            this.closeInboxDeleteModal();
            break;
          case L.INBOX_DRY_RUN_MODAL || "inbox_dry_run_modal":
            this.closeInboxDryRunModal();
            break;
          case L.INBOX_RUNS_MODAL || "inbox_runs_modal":
            this.closeInboxRunsModal();
            break;
          case L.INBOX_RULE_MODAL || "inbox_rule_modal":
            this.closeInboxRuleModal();
            break;
          case L.TEMPLATE_DELETE_MODAL || "template_delete_modal":
            this.closeTemplateDeleteModal();
            break;
          case L.TEMPLATE_MODAL || "template_modal":
            this.closeTemplateModal();
            break;
          case L.SETTINGS_MODAL || "settings_modal":
            this.closeSettings();
            break;
          case L.UPLOAD_DRAWER || "upload_drawer":
            this.closeUploadDrawer();
            break;
          case L.JOBS_DRAWER || "jobs_drawer":
            this.closeJobsDrawer();
            break;
          case L.SELECTION || "selection":
            this.clearSelection();
            break;
          default:
            break;
        }
      },

      _handlePopState(event) {
        if (this._mobileNav) {
          const res = this._mobileNav.handlePopState(event);
          if (res && res.handled) {
            for (const key of res.dismissedKeys || []) {
              this._dismissMobileNavLayer(key);
            }
            return;
          }
        }
        this._lastHandledNavHash = window.location.hash;
        this._applyHashState(window.location.hash, true);
      },

      _buildFolderHashForMobileSeed(folderPath) {
        const normalized = FT.normalizeFolderPath(folderPath);
        return buildHash({
          route: C.ROUTES.LIBRARY,
          view: C.LIBRARY_VIEWS.DIR,
          needsConversion: false,
          noDolby: false,
          hasMetadata: false,
          audioType: "",
          audioCodec: "",
          videoCodec: "",
          resolution: "",
          dynamicRange: "",
          audioChannels: "",
          audioLanguage: "",
          noSubtitles: false,
          folder: normalized === C.FOLDER_TREE.ROOT_PATH ? "" : normalized,
          q: "",
          sort: this.sortField,
          order: this.sortOrder,
          page: C.PAGINATION.DEFAULT_PAGE,
        });
      },

      _seedMobileFolderAncestors(targetDir, replaceFirst = false) {
        if (!this._mobileNav || !NavHistory) return false;
        const ancestors = NavHistory.getFolderAncestorPaths(
          targetDir,
          C.FOLDER_TREE.ROOT_PATH
        );
        if (ancestors.length < 2) return false;
        const hashes = ancestors.map((p) => this._buildFolderHashForMobileSeed(p));
        const seeded = this._mobileNav.seedFolderAncestors(hashes, { replaceFirst });
        if (seeded) {
          this._lastHandledNavHash = hashes[hashes.length - 1];
        }
        return seeded;
      },

      _commitRouteHash(nextHash, { replace = false, shouldLoad = true } = {}) {
        if (!nextHash) return false;
        if (this._mobileNav) {
          return this._mobileNav.navigateHash(nextHash, {
            replace,
            onApplied: (appliedHash) => {
              this._lastHandledNavHash = appliedHash;
              if (shouldLoad) {
                this._applyHashState(appliedHash, true);
              }
            },
          });
        }
        if (window.location.hash === nextHash) return false;
        if (replace) {
          window.history.replaceState(null, "", nextHash);
        } else {
          window.location.hash = nextHash;
        }
        this._lastHandledNavHash = nextHash;
        return true;
      },

      _syncUrlHash(replace = false) {
        const nextHash = buildHash({
          route: this.route,
          editorFileId: this.editorFileId,
          view: this.libraryView,
          needsConversion: this.needsConversion,
          noDolby: this.noDolby,
          hasMetadata: this.hasMetadata,
          audioType: this.audioType,
          audioCodec: this.audioCodec,
          videoCodec: this.videoCodec,
          resolution: this.resolution,
          dynamicRange: this.dynamicRange,
          audioChannels: this.audioChannels,
          audioLanguage: this.audioLanguage,
          noSubtitles: this.noSubtitles,
          folder: this.isDirView
            ? this.currentDir === C.FOLDER_TREE.ROOT_PATH
              ? ""
              : this.currentDir
            : "",
          q: this.searchQuery,
          sort: this.sortField,
          order: this.sortOrder,
          page: this.page,
        });
        if (this.route === C.ROUTES.LIBRARY) {
          this.lastLibraryHash = nextHash;
        }
        if (this._mobileNav) {
          this._mobileNav.navigateHash(nextHash, {
            replace,
            onApplied: (appliedHash) => {
              this._lastHandledNavHash = appliedHash;
            },
          });
          return;
        }
        if (window.location.hash === nextHash) return;
        if (replace) {
          window.history.replaceState(null, "", nextHash);
        } else {
          window.location.hash = nextHash;
        }
        this._lastHandledNavHash = nextHash;
      },

      _loadCurrentRoute() {
        this.syncSystemMetricsPolling({ immediate: true });
        if (this.route === C.ROUTES.DASHBOARD) {
          this.loadDashboard();
        } else if (this.route === C.ROUTES.LIBRARY) {
          const canPreserveRenderedPage =
            Boolean(this._pendingLibraryScrollRestore) &&
            this.files.length > 0 &&
            LR.hashesMatch(this._lastLoadedLibraryHash, this.lastLibraryHash);
          if (canPreserveRenderedPage) {
            this._scheduleLibraryScrollRestore({ consume: false });
            this.loadLibrary({ clearStale: false, preserveSelection: true });
          } else {
            this.loadLibrary({ clearStale: true });
          }
        } else if (this.route === C.ROUTES.JOBS) {
          this.loadJobs();
        } else if (this.route === C.ROUTES.SETTINGS) {
          this.loadUserSettings();
          this.loadProcessingRuntime();
          this.loadMaintenanceStatus();
          if (this.isLocalAuthEnabled && this.authAuthenticated) {
            this.loadAuthUsers();
            this.loadApiKeys();
          }
        } else if (this.route === C.ROUTES.EDITOR && this.editorFileId) {
          this.loadEditor(this.editorFileId);
        }
      },

      navigate(targetRoute) {
        this.scanMenuOpen = false;
        this.closeContextMenu();
        if (
          this.route === C.ROUTES.LIBRARY &&
          targetRoute !== C.ROUTES.LIBRARY
        ) {
          this._captureLibraryOrigin(null);
        }
        const nextHash = buildHash({
          route: targetRoute,
          view: this.libraryView,
          needsConversion: this.needsConversion,
          noDolby: this.noDolby,
          hasMetadata: this.hasMetadata,
          audioType: this.audioType,
          audioCodec: this.audioCodec,
          videoCodec: this.videoCodec,
          resolution: this.resolution,
          dynamicRange: this.dynamicRange,
          audioChannels: this.audioChannels,
          audioLanguage: this.audioLanguage,
          noSubtitles: this.noSubtitles,
          folder: this.isDirView
            ? this.currentDir === C.FOLDER_TREE.ROOT_PATH
              ? ""
              : this.currentDir
            : "",
          q: this.searchQuery,
          sort: this.sortField,
          order: this.sortOrder,
          page: this.page,
        });
        if (targetRoute === C.ROUTES.LIBRARY) {
          const origin = this._getLibraryReturnOrigin();
          if (origin && LR.hashesMatch(origin.hash, nextHash)) {
            this._pendingLibraryScrollRestore = { ...origin };
          }
          if (
            this.route !== C.ROUTES.LIBRARY &&
            this.isDirView &&
            this.currentDir !== C.FOLDER_TREE.ROOT_PATH &&
            this._seedMobileFolderAncestors(this.currentDir, false)
          ) {
            this._applyHashState(nextHash, true);
            return;
          }
        }
        if (window.location.hash !== nextHash || (this._mobileNav && this._mobileNav.getDepth() > 0)) {
          this._commitRouteHash(nextHash, { replace: false, shouldLoad: true });
        } else {
          this.route = targetRoute;
          this._loadCurrentRoute();
        }
      },

      openLibraryPreset(preset = {}) {
        this.scanMenuOpen = false;
        this.closeContextMenu();
        this._clearLibraryReturnOrigin();
        const nextNeedsConversion = Boolean(preset.needsConversion);
        const nextNoDolby = Boolean(preset.noDolby);
        const nextHasMetadata = Boolean(preset.hasMetadata);
        const nextAudioType = preset.audioType || "";
        const nextAudioCodec = preset.audioCodec || "";
        const nextVideoCodec = preset.videoCodec || "";
        const nextResolution = preset.resolution || "";
        const nextDynamicRange = preset.dynamicRange || "";
        const nextAudioChannels = preset.audioChannels || "";
        const nextAudioLanguage = preset.audioLanguage || "";
        const nextNoSubtitles = Boolean(preset.noSubtitles);
        const nextSort = preset.sort || this.sortField;
        const nextOrder = preset.order || this.sortOrder;
        // Dashboard presets search across ALL folders -> switch cleanly to All Files list view
        const presetView =
          nextNeedsConversion ||
          nextNoDolby ||
          nextHasMetadata ||
          nextAudioType ||
          nextAudioCodec ||
          nextVideoCodec ||
          nextResolution ||
          nextDynamicRange ||
          nextAudioChannels ||
          nextAudioLanguage ||
          nextNoSubtitles
            ? C.LIBRARY_VIEWS.LIST
            : this.libraryView;
        const nextHash = buildHash({
          route: C.ROUTES.LIBRARY,
          view: presetView,
          needsConversion: nextNeedsConversion,
          noDolby: nextNoDolby,
          hasMetadata: nextHasMetadata,
          audioType: nextAudioType,
          audioCodec: nextAudioCodec,
          videoCodec: nextVideoCodec,
          resolution: nextResolution,
          dynamicRange: nextDynamicRange,
          audioChannels: nextAudioChannels,
          audioLanguage: nextAudioLanguage,
          noSubtitles: nextNoSubtitles,
          folder: "",
          q: "",
          sort: nextSort,
          order: nextOrder,
          page: C.PAGINATION.DEFAULT_PAGE,
        });
        if (window.location.hash !== nextHash) {
          window.location.hash = nextHash;
        } else {
          this.route = C.ROUTES.LIBRARY;
          this.libraryView = presetView;
          this.needsConversion = nextNeedsConversion;
          this.noDolby = nextNoDolby;
          this.hasMetadata = nextHasMetadata;
          this.audioType = nextAudioType;
          this.audioCodec = nextAudioCodec;
          this.videoCodec = nextVideoCodec;
          this.resolution = nextResolution;
          this.dynamicRange = nextDynamicRange;
          this.audioChannels = nextAudioChannels;
          this.audioLanguage = nextAudioLanguage;
          this.noSubtitles = nextNoSubtitles;
          this.sortField = nextSort;
          this.sortOrder = nextOrder;
          this.currentDir = C.FOLDER_TREE.ROOT_PATH;
          this.searchQuery = "";
          this.appliedSearchQuery = "";
          this.page = C.PAGINATION.DEFAULT_PAGE;
          this.lastLibraryHash = nextHash;
          this.loadLibrary({ clearStale: true });
        }
      },

      openEditor(file, { openChapters = false } = {}) {
        if (!file || !file.id) return;
        if (this.isFileScanning(file)) {
          this.showToast("Scanning metadata — ready in a moment.", "info");
          return;
        }
        if (this.isFileScanError(file)) {
          this.showToast(
            "Metadata scan failed — use Re-scan from the menu to retry.",
            "error"
          );
          return;
        }
        this._pendingOpenChaptersFileId = openChapters ? file.id : null;
        if (this.route === C.ROUTES.LIBRARY) {
          this._captureLibraryOrigin(file.id);
        }
        const targetHash = `#/${C.ROUTES.EDITOR}/${file.id}`;
        if (window.location.hash !== targetHash || (this._mobileNav && this._mobileNav.getDepth() > 0)) {
          this._commitRouteHash(targetHash, { replace: false, shouldLoad: true });
        } else {
          this.loadEditor(file.id);
        }
      },

      async openJobFolder(job) {
        if (!job) return;
        const targetFolder = Fmt.resolveJobFolder(job);
        const focusFilepath = Fmt.resolveJobFocusPath(job);
        const navSeq = ++this._jobFolderNavSeq;
        if (focusFilepath) {
          try {
            const check = await Api.listFiles({
              folder: targetFolder,
              focus_filepath: focusFilepath,
              page: C.PAGINATION.DEFAULT_PAGE,
              limit: 1,
            });
            if (navSeq !== this._jobFolderNavSeq) return;
            if (!Number(check && check.focus_file_id)) {
              this.showToast("File was deleted or moved.", "error");
              return;
            }
          } catch (err) {
            if (navSeq !== this._jobFolderNavSeq) return;
            this.showToast(
              (err && err.message) ||
                "Could not verify the file — it may have been deleted or moved.",
              "error"
            );
            return;
          }
        }
        if (this.jobsDrawerOpen) {
          this.closeJobsDrawer();
        }
        this.openFolderInLibrary(targetFolder, { focusFilepath });
      },

      openFileFolder(file) {
        if (!file) return;
        if (
          file.id &&
          this._suppressClickFileId === file.id &&
          Date.now() <= this._suppressClickUntilMs
        ) {
          this._suppressClickFileId = null;
          this._suppressClickUntilMs = 0;
          return;
        }
        if (this.mobileSelectMode) {
          if (file.id && !this.isFileLocked(file)) {
            this.toggleFileSelection(file.id);
          }
          return;
        }
        const targetFolder = Fmt.resolveFileFolder(file);
        this.openFolderInLibrary(targetFolder);
      },

      openFolderInLibrary(folderPath, { focusFilepath = null } = {}) {
        this.scanMenuOpen = false;
        this.closeContextMenu();
        this._clearLibraryReturnOrigin();
        this._missingFolderFallbackOrigin = null;
        this._pendingFileFocusId = null;
        this.highlightedFileId = null;
        if (this._fileFocusTimer !== null) {
          clearTimeout(this._fileFocusTimer);
          this._fileFocusTimer = null;
        }
        this._pendingLibraryFocus =
          typeof focusFilepath === "string" && focusFilepath.trim()
            ? focusFilepath.trim().replace(/\\/g, "/")
            : null;
        const normalized = FT.normalizeFolderPath(folderPath);
        this.libraryView = C.LIBRARY_VIEWS.DIR;
        try {
          window.localStorage.setItem(
            C.STORAGE_KEYS.LIBRARY_VIEW,
            C.LIBRARY_VIEWS.DIR
          );
        } catch (_err) {
          // Safe fallback
        }
        const nextHash = buildHash({
          route: C.ROUTES.LIBRARY,
          view: C.LIBRARY_VIEWS.DIR,
          needsConversion: false,
          noDolby: false,
          hasMetadata: false,
          audioType: "",
          audioCodec: "",
          videoCodec: "",
          resolution: "",
          dynamicRange: "",
          audioChannels: "",
          audioLanguage: "",
          noSubtitles: false,
          folder: normalized === C.FOLDER_TREE.ROOT_PATH ? "" : normalized,
          q: "",
          sort: this.sortField,
          order: this.sortOrder,
          page: C.PAGINATION.DEFAULT_PAGE,
        });
        this.lastLibraryHash = nextHash;
        if (
          normalized !== C.FOLDER_TREE.ROOT_PATH &&
          this._seedMobileFolderAncestors(normalized, false)
        ) {
          this._applyHashState(nextHash, true);
          return;
        }
        if (window.location.hash !== nextHash || (this._mobileNav && this._mobileNav.getDepth() > 0)) {
          this._commitRouteHash(nextHash, { replace: false, shouldLoad: true });
        } else {
          this.route = C.ROUTES.LIBRARY;
          this.needsConversion = false;
          this.noDolby = false;
          this.hasMetadata = false;
          this.audioType = "";
          this.audioCodec = "";
          this.videoCodec = "";
          this.resolution = "";
          this.dynamicRange = "";
          this.audioChannels = "";
          this.audioLanguage = "";
          this.noSubtitles = false;
          this.currentDir = normalized;
          this.searchQuery = "";
          this.appliedSearchQuery = "";
          this.page = C.PAGINATION.DEFAULT_PAGE;
          this.loadLibrary({ clearStale: true });
        }
      },

      requestCloseEditor(source = "button") {
        if (this.editorDiscardConfirmOpen) return;
        const hasUnsaved = Boolean(
          this.editor &&
            this.editorFile &&
            this.editorHasChanges &&
            !this.isEditorFileBusy &&
            !this.editorSubmitting
        );
        if (hasUnsaved) {
          if (source === "backdrop") {
            return;
          }
          this.editorDiscardConfirmOpen = true;
          this._scheduleMobileNavSync();
          this._syncBodyScrollLock(true);
          return;
        }
        this.backToParentFolder();
      },

      cancelDiscardEditorChanges() {
        this.editorDiscardConfirmOpen = false;
        this._scheduleMobileNavSync();
        this._syncBodyScrollLock(this.hasActiveModalOverlay);
      },

      confirmDiscardEditorChanges() {
        this.editorDiscardConfirmOpen = false;
        if (this.addAttachmentModal) {
          this.closeAddAttachmentModal();
        }
        this._cleanupEditorAttachmentPreviews({ deleteStagedUploads: true });
        this._resetCliPreview();
        this._scheduleMobileNavSync();
        this.backToParentFolder();
      },

      backToParentFolder() {
        this.editorDiscardConfirmOpen = false;
        if (this.returnToLibraryOrigin()) {
          this._syncBodyScrollLock(this.hasActiveModalOverlay);
          return;
        }
        if (this.editorFile) {
          this.openFolderInLibrary(this.editorFile.folder);
          this._syncBodyScrollLock(this.hasActiveModalOverlay);
          return;
        }
        this.backToLibrary();
        this._syncBodyScrollLock(this.hasActiveModalOverlay);
      },

      backToLibrary() {
        if (this.returnToLibraryOrigin()) {
          return;
        }
        const target = this.lastLibraryHash || "#/library";
        if (window.location.hash !== target) {
          window.location.hash = target;
        } else {
          this.navigate(C.ROUTES.LIBRARY);
        }
      },

      // Global Jobs Drawer controls
      openJobsDrawer() {
        this.jobsDrawerOpen = true;
        this._scheduleMobileNavSync();
        this.loadJobs();
        this.$nextTick(() => this.scrollLogsToBottom(true));
      },

      closeJobsDrawer() {
        this.jobsDrawerOpen = false;
        this._scheduleMobileNavSync();
      },

      handleGlobalPillClick() {
        if (this.isJobRunning) {
          this.openJobsDrawer();
        } else {
          this.navigate(C.ROUTES.LIBRARY);
        }
      },

      // Visibility wake-up & single multiplexed SSE lifecycle
      _connectStreams() {
        if (this._hiddenCloseTimer !== null) {
          clearTimeout(this._hiddenCloseTimer);
          this._hiddenCloseTimer = null;
        }
        if (this._eventStream) {
          this._eventStream.ensureConnected();
          return;
        }
        this._eventStream = new Api.ManagedEventSource(C.API.EVENTS_STREAM, {
          [C.SSE_EVENTS.SCAN_PROGRESS]: (payload) =>
            this._handleScanEvent(payload),
          [C.SSE_EVENTS.LIBRARY_CHANGED]: (payload) =>
            this._handleLibraryChangedEvent(payload),
          [C.SSE_EVENTS.JOB_PROGRESS]: (payload) =>
            this._handleJobEvent(payload),
        });
        this._eventStream.connect();
      },

      _disconnectStreams() {
        if (this._hiddenCloseTimer !== null) {
          clearTimeout(this._hiddenCloseTimer);
          this._hiddenCloseTimer = null;
        }
        this._clearScanLiveTimer();
        this._clearLibraryChangedTimer();
        this.stopSystemMetricsPolling();
        this._resetLiveLogBuffer();
        if (this._eventStream) {
          this._eventStream.close();
          this._eventStream = null;
        }
      },

      handleAppHidden() {
        this.stopSystemMetricsPolling();
        if (this._hiddenCloseTimer !== null) return;
        // Release HTTP/1.1 SSE socket when tab stays backgrounded so other tabs stay instant
        this._hiddenCloseTimer = setTimeout(() => {
          this._hiddenCloseTimer = null;
          if (document.visibilityState === "hidden") {
            this._disconnectStreams();
            if (typeof this._stopRemoteUploadPolling === "function") {
              this._stopRemoteUploadPolling();
            }
          }
        }, C.TIMINGS_MS.SSE_HIDDEN_CLOSE_DELAY);
      },

      handleAppResume({ forceSse = false } = {}) {
        if (this._hiddenCloseTimer !== null) {
          clearTimeout(this._hiddenCloseTimer);
          this._hiddenCloseTimer = null;
        }
        if (this.isLoginRequired) {
          this._disconnectStreams();
          return;
        }
        if (forceSse && this._eventStream) {
          this._eventStream.forceReconnect();
        } else {
          this._connectStreams();
        }
        // In local auth mode, verify session quietly in parallel so expired overnight sessions
        // transition directly to the Sign-In modal with zero stale error banners.
        if (this.isLocalAuthEnabled) {
          Api.getAuthStatus()
            .then((status) => {
              this._applyAuthStatus(status);
              if (this.isLoginRequired) {
                this._disconnectStreams();
                this._clearAuthErrorBanners();
                this.authExpiredNotice = true;
              }
            })
            .catch(() => {});
        }
        this.loadDashboard();
        this.loadJobs();
        this.loadPendingMediaUploads();
        this.syncSystemMetricsPolling({ immediate: true });
        if (this.route === C.ROUTES.LIBRARY) {
          this.loadLibrary({ preserveSelection: true });
        }
      },

      _clearScanLiveTimer() {
        if (this._scanLiveTimer !== null) {
          clearTimeout(this._scanLiveTimer);
          this._scanLiveTimer = null;
        }
      },

      _hasBlockingOverlayOpen() {
        return Boolean(
          this.contextMenu ||
            this.bulkActionsMenuOpen ||
            this.folderBarMenuOpen ||
            this.scanMenuOpen ||
            this.infoModal ||
            this.verifyModal ||
            this.cancelJobModal ||
            this.deleteModal ||
            this.renameModal ||
            this.newFolderModal ||
            this.folderPickerOpen ||
            this.importTrackModal ||
            this.chaptersModal ||
            this.splitModal ||
            this.joinModal ||
            this.splitJoinConfirmModal ||
            this.addAudioModalOpen ||
            this.addAudioMenuOpen ||
            this.jobsDrawerOpen ||
            this.settingsModalOpen ||
            this.factoryResetModalOpen ||
            this.testMediaModalOpen ||
            this.logoutConfirmOpen ||
            this.upgradeAuthOpen ||
            this.disableAuthOpen ||
            this.createdApiKeyModal
        );
      },

      _canAutoRefreshLibraryDuringScan() {
        if (this.route !== C.ROUTES.LIBRARY) return false;
        if (Number(this.page) !== C.PAGINATION.DEFAULT_PAGE) return false;
        if (String(this.searchQuery || "").trim() !== "") return false;
        if (String(this.appliedSearchQuery || "").trim() !== "") return false;
        if (this.mobileSelectMode || this.selectedFileIds.length > 0) return false;
        if (this._hasBlockingOverlayOpen()) return false;
        if (this.libraryLoading) return false;
        return true;
      },

      _scheduleLiveScanRefresh(probedCount) {
        if (this._scanLiveInFlight) return;
        const now = Date.now();
        const isFirstPaint = this._scanLiveLastRefreshAt === 0;
        const elapsed = now - this._scanLiveLastRefreshAt;
        const intervalMs = C.TIMINGS_MS.SCAN_LIVE_DASHBOARD_MS;

        if (isFirstPaint || elapsed >= intervalMs) {
          this._clearScanLiveTimer();
          this._runLiveScanRefresh(probedCount);
          return;
        }

        if (this._scanLiveTimer === null) {
          const waitMs = Math.max(0, intervalMs - elapsed);
          this._scanLiveTimer = setTimeout(() => {
            this._scanLiveTimer = null;
            if (this._lastScanStatus !== C.STATUSES.RUNNING) return;
            const latestProbed = Math.max(
              0,
              Number(this.scanProgress.scanned || 0) -
                Number(this.scanProgress.skipped || 0)
            );
            if (latestProbed > this._scanLiveLastProbedCount) {
              this._runLiveScanRefresh(latestProbed);
            }
          }, waitMs);
        }
      },

      async _runLiveScanRefresh(probedCount) {
        if (this._scanLiveInFlight) return;
        this._scanLiveInFlight = true;
        this._scanLiveLastRefreshAt = Date.now();
        this._scanLiveLastProbedCount = probedCount;
        try {
          const tasks = [this.loadDashboard()];
          const libNow = Date.now();
          const libElapsed = libNow - this._scanLiveLastLibraryRefreshAt;
          if (
            this._canAutoRefreshLibraryDuringScan() &&
            (this._scanLiveLastLibraryRefreshAt === 0 ||
              libElapsed >= C.TIMINGS_MS.SCAN_LIVE_LIBRARY_MS)
          ) {
            this._scanLiveLastLibraryRefreshAt = libNow;
            tasks.push(
              this.loadLibrary({ preserveSelection: true, silent: true })
            );
          }
          await Promise.all(tasks);
        } finally {
          this._scanLiveInFlight = false;
          if (this._scanPendingFinalSync) {
            this._scanPendingFinalSync = false;
            this._executeFinalScanSync();
          }
        }
      },

      _flushFinalScanSync() {
        this._clearScanLiveTimer();
        if (this._scanLiveInFlight) {
          this._scanPendingFinalSync = true;
          return;
        }
        this._scanPendingFinalSync = false;
        this._executeFinalScanSync();
      },

      _executeFinalScanSync() {
        this.loadDashboard();
        if (this.route === C.ROUTES.LIBRARY) {
          this.loadLibrary({ preserveSelection: true });
        }
      },

      _handleScanEvent(payload) {
        const prev = this._lastScanStatus;
        this.scanProgress = { ...this.scanProgress, ...payload };
        const nextStatus = payload.status || C.STATUSES.IDLE;
        this._lastScanStatus = nextStatus;

        if (nextStatus === C.STATUSES.RUNNING) {
          if (prev !== C.STATUSES.RUNNING) {
            this._clearScanLiveTimer();
            this._scanLiveLastRefreshAt = 0;
            this._scanLiveLastLibraryRefreshAt = 0;
            this._scanLiveLastProbedCount = 0;
            this._scanPendingFinalSync = false;
          }
          const probedCount = Math.max(
            0,
            Number(payload.scanned || 0) - Number(payload.skipped || 0)
          );
          if (probedCount > 0 && probedCount > this._scanLiveLastProbedCount) {
            this._scheduleLiveScanRefresh(probedCount);
          }
          return;
        }

        if (
          prev === C.STATUSES.RUNNING &&
          nextStatus === C.STATUSES.COMPLETED
        ) {
          this.showToast(
            `Scan complete: ${payload.total} files indexed (${payload.skipped} skipped).`,
            "success"
          );
          this._flushFinalScanSync();
        } else if (
          prev === C.STATUSES.RUNNING &&
          nextStatus === C.STATUSES.FAILED
        ) {
          this.showToast(
            payload.error_message || "Library scan failed.",
            "error"
          );
          this._flushFinalScanSync();
        }
      },

      _clearLibraryChangedTimer() {
        if (this._libraryChangedTimer !== null) {
          clearTimeout(this._libraryChangedTimer);
          this._libraryChangedTimer = null;
        }
      },

      _scheduleLibraryAndDashboardRefresh() {
        this._clearLibraryChangedTimer();
        const delayMs =
          (C.TIMINGS_MS && C.TIMINGS_MS.LIBRARY_CHANGED_DEBOUNCE) || 250;
        this._libraryChangedTimer = setTimeout(() => {
          this._libraryChangedTimer = null;
          this.loadDashboard();
          if (this.route === C.ROUTES.LIBRARY) {
            if (this.libraryLoading) {
              this._pendingLibraryReload = true;
            } else {
              this.loadLibrary({ preserveSelection: true });
            }
          }
        }, delayMs);
      },

      _resetLiveLogBuffer() {
        if (this._liveLogFlushTimer !== null) {
          clearTimeout(this._liveLogFlushTimer);
          this._liveLogFlushTimer = null;
        }
        this._pendingLogLines = [];
      },

      _enqueueLiveLogLine(line) {
        if (!line) return;
        this._pendingLogLines.push(line);
        if (this._liveLogFlushTimer === null) {
          const flushMs =
            (C.TIMINGS_MS && C.TIMINGS_MS.LIVE_LOG_FLUSH) || 100;
          this._liveLogFlushTimer = setTimeout(() => {
            this._flushLiveLogs();
          }, flushMs);
        }
      },

      _flushLiveLogs() {
        if (this._liveLogFlushTimer !== null) {
          clearTimeout(this._liveLogFlushTimer);
          this._liveLogFlushTimer = null;
        }
        if (this._pendingLogLines.length === 0) return;
        const batch = this._pendingLogLines;
        this._pendingLogLines = [];
        const maxLines = C.EDITOR.MAX_CLIENT_LOG_LINES;
        const merged = this.liveLogs.concat(batch);
        this.liveLogs =
          merged.length > maxLines ? merged.slice(-maxLines) : merged;
        if (this.showCliLogs) {
          this.$nextTick(() => this.scrollLogsToBottom(false));
        }
      },

      _isPureJobLogFrame(payload) {
        if (!payload || !payload.log_line || Array.isArray(payload.recent_logs)) {
          return false;
        }
        const cur = this.liveJob || {};
        const sameWarnings =
          !Array.isArray(payload.warnings) ||
          (Array.isArray(cur.warnings) &&
            payload.warnings.length === cur.warnings.length);
        return (
          (payload.job_id || null) === (cur.job_id || null) &&
          (payload.filepath ?? null) === (cur.filepath ?? null) &&
          (payload.status || C.STATUSES.IDLE) ===
            (cur.status || C.STATUSES.IDLE) &&
          (payload.stage ?? null) === (cur.stage ?? null) &&
          (payload.stage_label ?? null) === (cur.stage_label ?? null) &&
          Number(payload.percent ?? 0) === Number(cur.percent ?? 0) &&
          (payload.speed ?? null) === (cur.speed ?? null) &&
          (payload.eta ?? null) === (cur.eta ?? null) &&
          (payload.error_message ?? null) === (cur.error_message ?? null) &&
          sameWarnings
        );
      },

      _handleLibraryChangedEvent(payload) {
        if (!payload) return;

        // 1. File Editor: never wipe unsaved edits; warn immediately if THIS open file changed on disk.
        // Skip DB-only `metadata` status updates (e.g. read-only integrity verification) since the file is untouched.
        if (
          payload.action !== "metadata" &&
          this.route === C.ROUTES.EDITOR &&
          this.editorFile
        ) {
          const changedIds = Array.isArray(payload.file_ids)
            ? payload.file_ids
            : [];
          const changedPaths = Array.isArray(payload.filepaths)
            ? payload.filepaths
            : [];
          const matchesOpenFile =
            changedIds.includes(this.editorFile.id) ||
            changedPaths.includes(this.editorFile.filepath);
          if (matchesOpenFile) {
            this.editorExternalChange = {
              action: payload.action === "deleted" ? "deleted" : "updated",
              filename: this.editorFile.filename,
            };
          }
        }

        // 2. Dashboard & Library: coalesce bursty job + watcher updates into one refresh
        this._scheduleLibraryAndDashboardRefresh();
      },

      reloadEditorAfterExternalChange() {
        if (!this.editorFileId) return;
        this.editorExternalChange = null;
        this.loadEditor(this.editorFileId);
      },

      _handleJobEvent(payload) {
        if (!payload || typeof payload !== "object") return;
        const prev = this._lastJobStatus;
        const incomingJobId = payload.job_id || null;
        const maxLines = C.EDITOR.MAX_CLIENT_LOG_LINES;

        // Fast-path: pure log-line frames only buffer logs without cloning liveJob
        // or triggering reactive re-renders across the Library file grid.
        if (
          this._isPureJobLogFrame(payload) &&
          incomingJobId &&
          incomingJobId === this._liveLogJobId
        ) {
          this._enqueueLiveLogLine(payload.log_line);
          if (JL) {
            this.liveLogsByJobId = JL.appendJobLogLine(
              this.liveLogsByJobId,
              incomingJobId,
              payload.log_line,
              maxLines
            );
          }
          return;
        }

        // Apply multi-lane active job reducer
        const terminalStatuses = [
          C.STATUSES.COMPLETED,
          C.STATUSES.FAILED,
          C.STATUSES.CANCELLED,
        ];
        const reduced = JL
          ? JL.applySseEventToActiveMap(this.liveJobsById, payload)
          : {
              nextMap: this.liveJobsById,
              startedNewJob:
                prev !== C.STATUSES.RUNNING && payload.status === C.STATUSES.RUNNING,
              terminalJob: terminalStatuses.includes(payload.status)
                ? {
                    job_id: incomingJobId,
                    filepath: payload.filepath || "",
                    lane: payload.lane || "media",
                    status: payload.status,
                    error_message: payload.error_message || null,
                    wasTracked: prev === C.STATUSES.RUNNING,
                  }
                : null,
              isSnapshot: Array.isArray(payload.active_jobs),
            };
        this.liveJobsById = reduced.nextMap;

        // Hydrate per-job log buffers from reconnect snapshot or append incremental line
        if (Array.isArray(payload.active_jobs)) {
          const nextLogsMap = {};
          for (const snap of payload.active_jobs) {
            if (snap && snap.job_id && Array.isArray(snap.recent_logs)) {
              nextLogsMap[snap.job_id] = snap.recent_logs.slice(-maxLines);
            }
          }
          this.liveLogsByJobId = nextLogsMap;
          this._resetLiveLogBuffer();
          this._liveLogJobId = incomingJobId;
          this.liveLogs = Array.isArray(payload.recent_logs)
            ? payload.recent_logs.slice(-maxLines)
            : [];
          if (this.showCliLogs) {
            this.$nextTick(() => this.scrollLogsToBottom(false));
          }
        } else {
          if (Array.isArray(payload.recent_logs)) {
            this._resetLiveLogBuffer();
            this._liveLogJobId = incomingJobId;
            this.liveLogs = payload.recent_logs.slice(-maxLines);
            if (incomingJobId) {
              this.liveLogsByJobId = {
                ...this.liveLogsByJobId,
                [incomingJobId]: payload.recent_logs.slice(-maxLines),
              };
            }
            if (this.showCliLogs) {
              this.$nextTick(() => this.scrollLogsToBottom(false));
            }
          } else if (
            incomingJobId &&
            payload.status === C.STATUSES.RUNNING &&
            reduced.startedNewJob
          ) {
            this.liveLogsByJobId = {
              ...this.liveLogsByJobId,
              [incomingJobId]: [],
            };
            if (incomingJobId === this.activeJobId) {
              this._resetLiveLogBuffer();
              this._liveLogJobId = incomingJobId;
              this.liveLogs = [];
            }
          }
        }

        if (payload.log_line && incomingJobId) {
          if (JL) {
            this.liveLogsByJobId = JL.appendJobLogLine(
              this.liveLogsByJobId,
              incomingJobId,
              payload.log_line,
              maxLines
            );
          }
          if (incomingJobId === this._liveLogJobId || !this._liveLogJobId) {
            this._liveLogJobId = incomingJobId;
            this._enqueueLiveLogLine(payload.log_line);
          }
        }

        // Reconcile stale REST `jobsState.active_jobs` BEFORE rebuilding `liveJob` /
        // `activeJobsList` so a job that finished during an SSE reconnect cannot
        // resurrect itself into legacy `liveJob` as `running`.
        let snapshotPrunedStaleRest = false;
        if (reduced.isSnapshot) {
          const snapshotActiveIds = new Set(Object.keys(reduced.nextMap || {}));
          const prevRestList = Array.isArray(this.jobsState.active_jobs)
            ? this.jobsState.active_jobs
            : this.jobsState.active
            ? [this.jobsState.active]
            : [];
          const staleRestJobs = prevRestList.filter(
            (item) => item && item.id && !snapshotActiveIds.has(item.id)
          );
          if (staleRestJobs.length > 0) {
            const survivingRest = prevRestList.filter(
              (item) => item && item.id && snapshotActiveIds.has(item.id)
            );
            this.jobsState = {
              ...this.jobsState,
              active: survivingRest[0] || null,
              active_jobs: survivingRest,
            };
            snapshotPrunedStaleRest = true;
          }
        }

        const wasInRestActive = Boolean(
          incomingJobId &&
            ((this.jobsState.active_jobs || []).some(
              (item) => item && item.id === incomingJobId
            ) ||
              (this.jobsState.active &&
                this.jobsState.active.id === incomingJobId))
        );
        const isTrackedTerminal = Boolean(
          reduced.terminalJob &&
            (reduced.terminalJob.wasTracked ||
              wasInRestActive ||
              prev === C.STATUSES.RUNNING)
        );
        if (isTrackedTerminal && terminalStatuses.includes(payload.status)) {
          const remainingRestActive = (this.jobsState.active_jobs || []).filter(
            (item) => item && item.id !== incomingJobId
          );
          const remainingRestQueued = (this.jobsState.queued || []).filter(
            (item) => item && item.id !== incomingJobId
          );
          this.jobsState = {
            ...this.jobsState,
            active: remainingRestActive[0] || null,
            active_jobs: remainingRestActive,
            queued: remainingRestQueued,
          };
        }

        // Sync primary legacy `liveJob` to the primary remaining active job (or terminal payload).
        // Pass `null` for `legacyLiveJob` so the finishing job's own stale `this.liveJob`
        // (still `status: "running"`) can NEVER resurrect itself when the last lane finishes!
        const remainingActive = JL
          ? JL.buildActiveJobsList(this.liveJobsById, this.jobsState, null)
          : Object.values(this.liveJobsById || {}).filter(
              (item) => item && item.status === C.STATUSES.RUNNING
            );
        if (remainingActive.length > 0) {
          this.liveJob = { ...this.liveJob, ...remainingActive[0] };
          this._lastJobStatus = C.STATUSES.RUNNING;
        } else {
          this.liveJob = { ...this.liveJob, ...payload };
          this._lastJobStatus = payload.status || C.STATUSES.IDLE;
        }
        this._pruneBusySelection();

        if (reduced.startedNewJob) {
          this.loadJobs();
        }
        if (snapshotPrunedStaleRest) {
          this.loadJobs({ force: true });
          this._scheduleLibraryAndDashboardRefresh();
        }

        if (isTrackedTerminal && terminalStatuses.includes(payload.status)) {
          this._flushLiveLogs();
          if (incomingJobId && this.openLogJobIds[incomingJobId]) {
            const nextOpen = { ...this.openLogJobIds };
            delete nextOpen[incomingJobId];
            this.openLogJobIds = nextOpen;
          }
          this.loadJobs({ force: true });
          this._scheduleLibraryAndDashboardRefresh();
          if (
            this.route === C.ROUTES.EDITOR &&
            this.editorFile &&
            payload.filepath === this.editorFile.filepath &&
            payload.status === C.STATUSES.COMPLETED &&
            payload.stage !== "verifying" &&
            payload.stage !== C.SUBTITLES.STAGE_EXPORT
          ) {
            if (!Ed.isMp4File(this.editorFile)) {
              this.loadEditor(this.editorFile.id);
            }
          }

          if (
            payload.status === C.STATUSES.COMPLETED &&
            payload.stage === C.SUBTITLES.STAGE_EXPORT &&
            this.infoModal &&
            this.infoModal.data &&
            this.infoModal.data.filepath === payload.filepath
          ) {
            const openInfoId = this.infoModal.data.id;
            Api.getFileInfo(openInfoId)
              .then((refreshed) => {
                if (this.infoModal && this.infoModal.data && this.infoModal.data.id === openInfoId) {
                  this.infoModal = { ...this.infoModal, data: refreshed };
                }
              })
              .catch(() => {});
          }

          if (payload.status === C.STATUSES.COMPLETED) {
            this.showToast(
              `Finished ${Fmt.basenameOf(payload.filepath)}.`,
              "success"
            );
          } else if (payload.status === C.STATUSES.FAILED) {
            this.showToast(
              payload.error_message ||
                `Job failed for ${Fmt.basenameOf(payload.filepath)}.`,
              "error"
            );
          } else if (payload.status === C.STATUSES.CANCELLED) {
            this.showToast(
              `Cancelled ${Fmt.basenameOf(payload.filepath)}.`,
              "info"
            );
          }
        }
      },

      // Live CLI Log auto-scroll management
      onLogScroll(el) {
        if (!el) return;
        const distanceFromBottom =
          el.scrollHeight - el.scrollTop - el.clientHeight;
        this.logsAutoScroll =
          distanceFromBottom <= C.EDITOR.LOG_AUTOSCROLL_THRESHOLD_PX;
      },

      scrollLogsToBottom(force = false) {
        if (!this.showCliLogs) return;
        if (!force && !this.logsAutoScroll) return;
        const targets = [this.$refs.drawerLogBox, this.$refs.pageLogBox].filter(
          Boolean
        );
        targets.forEach((el) => {
          el.scrollTop = el.scrollHeight;
        });
        if (force) {
          this.logsAutoScroll = true;
        }
      },

      toggleCliLogs() {
        this.showCliLogs = !this.showCliLogs;
        if (this.showCliLogs) {
          this.logsAutoScroll = true;
          this.$nextTick(() => this.scrollLogsToBottom(true));
        }
      },

      // Data loaders
      _applyUserSettings(settings) {
        if (!settings || typeof settings !== "object") return;
        const merged = { ...C.DEFAULT_USER_SETTINGS, ...settings };
        this.userSettings = merged;
        const wasCustomOpen = Boolean(
          this.settingsProfileDraft && this.settingsProfileDraft.customOpen
        );
        const nextDraft = PP.createProfileDraftFromSettings(merged);
        if (wasCustomOpen && nextDraft.preset !== "neutral") {
          nextDraft.customOpen = true;
        }
        this.settingsProfileDraft = nextDraft;
        Theme.applyTheme(merged.theme_mode, merged.accent_color);
        Theme.applyFontScale(merged.font_scale);
        if (
          Number.isFinite(Number(merged.page_limit)) &&
          C.SETTINGS_OPTIONS.PAGE_LIMITS.includes(Number(merged.page_limit))
        ) {
          this.limit = Number(merged.page_limit);
        }
        if (this.uploadState && merged.upload_conflict_policy) {
          this.uploadState.conflictPolicy = merged.upload_conflict_policy;
          UploadCtrl.saveConflictPolicyPreference(merged.upload_conflict_policy);
        }
        if (typeof this._syncUploadWakeLock === "function") {
          this._syncUploadWakeLock();
        }
        if (typeof this._pumpUploadQueue === "function" && this.hasActiveMediaUploads()) {
          this._pumpUploadQueue();
        }
      },

      // Phase 15: Global Household Playback Profile Settings Actions
      async _saveSettingsPlaybackDraft(nextDraft) {
        this.settingsProfileDraft = nextDraft;
        const patch = PP.buildSettingsPatchFromDraft(nextDraft);
        const saved = await this.updateUserSettings(patch);
        if (saved) {
          this.loadDashboard();
          if (this.route === C.ROUTES.LIBRARY) {
            this.loadLibrary({ preserveSelection: true });
          }
        }
        return saved;
      },

      selectSettingsPlaybackPreset(presetId) {
        const nextDraft = PP.applyPresetToDraft(this.settingsProfileDraft, presetId);
        return this._saveSettingsPlaybackDraft(nextDraft);
      },

      toggleSettingsPlaybackCodec(codecKey) {
        const nextDraft = PP.toggleCodecInDraft(this.settingsProfileDraft, codecKey);
        return this._saveSettingsPlaybackDraft(nextDraft);
      },

      setSettingsPlaybackMaxChannels(ch) {
        const nextDraft = {
          ...this.settingsProfileDraft,
          preset: "custom",
          maxChannels: Number(ch),
          customOpen: true,
        };
        return this._saveSettingsPlaybackDraft(nextDraft);
      },

      setSettingsPlaybackPreferredCodec(codec) {
        const nextDraft = {
          ...this.settingsProfileDraft,
          preset: "custom",
          preferredCodec: codec,
          customOpen: true,
        };
        return this._saveSettingsPlaybackDraft(nextDraft);
      },

      resetSettingsPlaybackProfile() {
        const nextDraft = PP.applyPresetToDraft(this.settingsProfileDraft, "neutral");
        return this._saveSettingsPlaybackDraft(nextDraft);
      },

      setThemeMode(mode) {
        const normalized = Theme.normalizeThemeMode(mode);
        this.userSettings = { ...this.userSettings, theme_mode: normalized };
        Theme.applyTheme(normalized, this.userSettings.accent_color);
        return this.updateUserSettings({ theme_mode: normalized });
      },

      setAccentColor(accent) {
        const normalized = Theme.normalizeAccentColor(accent);
        this.userSettings = { ...this.userSettings, accent_color: normalized };
        Theme.applyTheme(this.userSettings.theme_mode, normalized);
        return this.updateUserSettings({ accent_color: normalized });
      },

      previewFontScale(scale) {
        const normalized = Theme.normalizeFontScale(scale);
        this.userSettings = { ...this.userSettings, font_scale: normalized };
        Theme.applyFontScale(normalized);
        return normalized;
      },

      setFontScale(scale) {
        const normalized = this.previewFontScale(scale);
        return this.updateUserSettings({ font_scale: normalized });
      },

      setUiLanguage(lang) {
        const normalized = I18n.normalizeLocale(lang);
        this.userSettings = { ...this.userSettings, language: normalized };
        return this.updateUserSettings({ language: normalized });
      },

      get effectiveAudioQuality() {
        return Ed.resolveDefaultAudioQuality(this.userSettings);
      },

      get resolvedDefaultAudioCodec() {
        return Ed.resolveDefaultAudioCodec(
          this.userSettings,
          this.activePlaybackProfile
        );
      },

      get isDefaultAudioCodecLossless() {
        return Boolean(Ed.getCodecMeta(this.resolvedDefaultAudioCodec).isLossless);
      },

      get defaultAudioCodecHelperText() {
        const mode =
          (this.userSettings && this.userSettings.default_audio_codec) ||
          C.EDITOR.AUDIO_CODEC_AUTO;
        const resolvedMeta = Ed.getCodecMeta(this.resolvedDefaultAudioCodec);
        const resolvedLabel = resolvedMeta.displayLabel || resolvedMeta.label;
        if (mode === C.EDITOR.AUDIO_CODEC_AUTO) {
          const profile = this.activePlaybackProfile;
          if (profile && profile.preset && profile.preset !== "neutral") {
            const presetObj = PP && typeof PP.getPresetById === "function"
              ? PP.getPresetById(profile.preset)
              : null;
            const profileLabel = presetObj
              ? presetObj.shortLabel
              : `Custom (${PP && typeof PP.formatChannelCapLabel === "function" ? PP.formatChannelCapLabel(profile.maxChannels) : "5.1"})`;
            return `Follows ${profileLabel} Playback Profile → ${resolvedLabel}.`;
          }
          return `Playback Profile is Neutral — defaults to ${resolvedLabel}.`;
        }
        return `Always defaults to ${resolvedLabel} in File Editor & Batch Studio (overrides Playback Profile).`;
      },

      get isDefaultAudioCodecAuto() {
        const value = String(
          (this.userSettings && this.userSettings.default_audio_codec) || "auto"
        ).toLowerCase();
        return !(C.EDITOR.ALL_TARGET_CODECS || []).includes(value);
      },

      get settingsAudioFormatSourceLabel() {
        if (!this.isDefaultAudioCodecAuto) return "Custom override";
        if (this.isPlaybackProfileConfigured) {
          return `From ${this.settingsProfileShortLabel}`;
        }
        return "App default";
      },

      get effectiveAudioQualityLabel() {
        const tiers = C.SETTINGS_OPTIONS.AUDIO_QUALITY_TIERS || [];
        const match = tiers.find((tier) => tier.id === this.effectiveAudioQuality);
        return match ? match.label : "High";
      },

      get defaultAudioCodecProfileConflict() {
        if (this.isDefaultAudioCodecAuto) return null;
        if (!this.isPlaybackProfileConfigured) return null;
        const profile = this.activePlaybackProfile;
        const codec = String(
          (this.userSettings && this.userSettings.default_audio_codec) || ""
        ).toLowerCase();
        if (!codec || PP.isCodecSupportedByProfile(profile, codec)) return null;
        const suggestedCodec = profile.preferredCodec;
        return {
          codec,
          codecLabel: Ed.getCodecMeta(codec).displayLabel || codec.toUpperCase(),
          profileLabel: this.settingsProfileShortLabel,
          suggestedCodec,
          suggestedLabel:
            Ed.getCodecMeta(suggestedCodec).displayLabel ||
            String(suggestedCodec || "").toUpperCase(),
        };
      },

      get settingsAudioOutcomeSummary() {
        const meta = Ed.getCodecMeta(this.resolvedDefaultAudioCodec);
        const codecLabel =
          meta.displayLabel || meta.label || String(this.resolvedDefaultAudioCodec).toUpperCase();
        const source = this.settingsAudioFormatSourceLabel;
        if (meta.isLossless) {
          return `New files are converted to ${codecLabel} (lossless) · source: ${source}.`;
        }
        return `New files are converted to ${codecLabel} at ${this.effectiveAudioQualityLabel} quality · source: ${source}.`;
      },

      get audioQualityReadout() {
        return Ed.formatQualityBitrateReadout(
          this.resolvedDefaultAudioCodec,
          this.effectiveAudioQuality
        );
      },

      setDefaultAudioCodec(codec) {
        const patch = { default_audio_codec: codec };
        if (codec === C.EDITOR.CODEC_EAC3 || codec === C.EDITOR.CODEC_AC3) {
          patch.default_dolby_codec = codec;
        }
        return this.updateUserSettings(patch);
      },

      setDefaultAudioQuality(tier) {
        if (this.isDefaultAudioCodecLossless) return;
        const legacyMap = C.EDITOR.QUALITY_TO_LEGACY_BITRATE || {};
        const patch = { default_audio_quality: tier };
        if (legacyMap[tier]) {
          patch.default_dolby_bitrate = legacyMap[tier];
        }
        return this.updateUserSettings(patch);
      },

      get smartFillFormatPreview() {
        const fmt =
          (this.userSettings && this.userSettings.smart_fill_track_format) ||
          C.DEFAULT_USER_SETTINGS.smart_fill_track_format;
        return typeof Ed.getSmartFillPreview === "function"
          ? Ed.getSmartFillPreview(fmt)
          : { audio: "", video: "", subtitle: "", converted: "" };
      },

      formatTrackBadgeForUser(track) {
        const fmt =
          (this.userSettings && this.userSettings.smart_fill_track_format) ||
          C.DEFAULT_USER_SETTINGS.smart_fill_track_format;
        return Ed.formatTrackBadge(track, fmt);
      },

      async loadProcessingRuntime() {
        if (typeof Api.getSettingsRuntime !== "function") return;
        try {
          this.processingRuntime = await Api.getSettingsRuntime();
        } catch (_err) {
          // Optional host diagnostics; keep safe fallback
        }
      },

      getScratchLocationInfo(modeId) {
        const map =
          this.processingRuntime && this.processingRuntime.scratch_locations;
        if (!map || typeof map !== "object") return null;
        return map[modeId] || null;
      },

      getScratchOptionPath(modeId) {
        const loc = this.getScratchLocationInfo(modeId);
        if (loc && loc.path) return loc.path;
        if (!this.processingRuntime) return "";
        if (modeId === "tmp") return this.processingRuntime.tmp_scratch_path || "";
        if (modeId === "data") return this.processingRuntime.data_scratch_path || "";
        if (modeId === "storage_folder") {
          return (
            this.processingRuntime.storage_folder_scratch_path ||
            (this.userSettings && this.userSettings.stage1_scratch_storage_folder
              ? `/storage/${this.userSettings.stage1_scratch_storage_folder}`
              : "")
          );
        }
        if (modeId === "custom") return this.processingRuntime.custom_scratch_path || "";
        return this.processingRuntime.storage_dir_path || "";
      },

      formatScratchFreeSpace(modeId) {
        const loc = this.getScratchLocationInfo(modeId);
        if (!loc || !loc.configured || !Number.isFinite(Number(loc.free_bytes))) {
          return "";
        }
        return `${Fmt.formatBytes(Number(loc.free_bytes))} free`;
      },

      formatScratchMountBadge(modeId) {
        const loc = this.getScratchLocationInfo(modeId);
        if (!loc) return null;
        if (!loc.configured) {
          return { text: "Not selected", tone: "neutral" };
        }
        if (!loc.writable) {
          return { text: "Read-only", tone: "warn" };
        }
        if (loc.is_tmpfs) {
          return { text: "RAM (tmpfs) · Zero SSD wear", tone: "ok" };
        }
        if (modeId === "tmp") {
          return { text: "Container disk (may use SSD)", tone: "neutral" };
        }
        if (modeId === "source") {
          return { text: "Same drive as /storage", tone: "neutral" };
        }
        if (loc.same_device_as_storage === true) {
          return { text: "Same drive as /storage", tone: "neutral" };
        }
        if (loc.same_device_as_storage === false) {
          return { text: "Separate mount", tone: "ok" };
        }
        return { text: "Writable", tone: "neutral" };
      },

      async selectStage1ScratchMode(modeId) {
        if (
          modeId === "storage_folder" &&
          !(this.userSettings && this.userSettings.stage1_scratch_storage_folder)
        ) {
          await this.openScratchStorageFolderPicker();
          return;
        }
        await this.updateUserSettings({ stage1_scratch_mode: modeId });
      },

      async openScratchStorageFolderPicker() {
        const currentRel =
          (this.userSettings && this.userSettings.stage1_scratch_storage_folder) ||
          "";
        const initialPath = currentRel
          ? FT.normalizeFolderPath(`/${currentRel}`)
          : C.FOLDER_TREE.ROOT_PATH;
        await this._openFolderPickerWithConfig({
          purpose: "scratch_storage_folder",
          initialPath,
          title: "Choose Stage 1 Temp Folder",
          confirmLabel: "Use as Temp Folder",
        });
      },

      async loadUserSettings() {
        try {
          const settings = await Api.getSettings();
          this._applyUserSettings(settings);
        } catch (_err) {
          // Keep defaults safely if offline or unavailable
        }
      },

      async updateUserSettings(patch) {
        this.settingsSaving = true;
        try {
          const updated = await Api.updateSettings(patch);
          this._applyUserSettings(updated);
          if (patch && patch.default_library_view) {
            this.libraryView = updated.default_library_view;
            try {
              window.localStorage.setItem(
                C.STORAGE_KEYS.LIBRARY_VIEW,
                updated.default_library_view
              );
            } catch (_err) {
              // Safe fallback
            }
          }
          if (patch && patch.default_folder_layout) {
            this.folderLayout = updated.default_folder_layout;
            try {
              window.localStorage.setItem(
                C.STORAGE_KEYS.FOLDER_LAYOUT,
                updated.default_folder_layout
              );
            } catch (_err) {
              // Safe fallback
            }
          }
          if (
            patch &&
            (patch.show_media_files_only !== undefined ||
              patch.visible_media_extensions !== undefined ||
              patch.page_limit !== undefined) &&
            this.route === C.ROUTES.LIBRARY
          ) {
            if (patch.page_limit !== undefined) {
              this.page = C.PAGINATION.DEFAULT_PAGE;
              this._syncUrlHash(true);
            }
            this.loadLibrary({ preserveSelection: true });
          }
          if (
            patch &&
            (patch.stage1_scratch_mode !== undefined ||
              patch.stage1_scratch_storage_folder !== undefined)
          ) {
            this.loadProcessingRuntime();
          }
          this.showToast("Settings saved.", "success");
          return this.userSettings;
        } catch (err) {
          this.showToast(err.message || "Failed to save setting.", "error");
          return null;
        } finally {
          this.settingsSaving = false;
        }
      },

      async loadMaintenanceStatus() {
        this.maintenanceLoading = true;
        this.maintenanceError = null;
        try {
          this.maintenanceStatus = await Api.getMaintenanceStatus();
        } catch (err) {
          if (err && err.status === 401) return;
          this.maintenanceError =
            err.message || "Failed to load maintenance diagnostics.";
        } finally {
          this.maintenanceLoading = false;
        }
      },

      openFactoryResetModal() {
        if (
          this.isJobRunning ||
          this.isScanRunning ||
          (this.maintenanceStatus && this.maintenanceStatus.busy)
        ) {
          this.showToast(
            "Wait for active jobs or scans to finish before resetting MKV Forge.",
            "info"
          );
          return;
        }
        this.factoryResetError = null;
        this.factoryResetPassword = "";
        this.factoryResetConfirmText = "";
        this.factoryResetModalOpen = true;
      },

      closeFactoryResetModal() {
        if (this.factoryResetBusy) return;
        this.factoryResetModalOpen = false;
        this.factoryResetError = null;
        this.factoryResetPassword = "";
        this.factoryResetConfirmText = "";
      },

      _clearClientStorageAndStateForReset() {
        try {
          Object.values(C.STORAGE_KEYS).forEach((key) => {
            window.localStorage.removeItem(key);
            window.sessionStorage.removeItem(key);
          });
        } catch (_err) {
          // Storage may be unavailable in restricted contexts
        }
        LR.clearOrigin();
        this._libraryReturnState = null;
        this._pendingLibraryScrollRestore = null;
        this.userSettings = { ...C.DEFAULT_USER_SETTINGS };
        this.settingsProfileDraft = PP.createProfileDraftFromSettings(
          C.DEFAULT_USER_SETTINGS
        );
        this.onboardingProfileDraft = PP.createProfileDraftFromSettings(
          C.DEFAULT_USER_SETTINGS
        );
        Theme.applyTheme(
          C.DEFAULT_USER_SETTINGS.theme_mode,
          C.DEFAULT_USER_SETTINGS.accent_color
        );
        Theme.applyFontScale(C.DEFAULT_USER_SETTINGS.font_scale);
        this.libraryView = C.DEFAULT_USER_SETTINGS.default_library_view;
        this.folderLayout = C.DEFAULT_USER_SETTINGS.default_folder_layout;
        this.limit = C.DEFAULT_USER_SETTINGS.page_limit;
        this.files = [];
        this.folders = [];
        this.subfolders = [];
        this.otherFiles = [];
        this.totalFiles = 0;
        this.totalPages = 0;
        this.needsConversion = false;
        this.noDolby = false;
        this.hasMetadata = false;
        this.audioType = "";
        this.audioCodec = "";
        this.videoCodec = "";
        this.resolution = "";
        this.dynamicRange = "";
        this.audioChannels = "";
        this.audioLanguage = "";
        this.noSubtitles = false;
        this.dashStorageLens = C.DASHBOARD_LENSES.STORAGE_DEFAULT;
        this.dashAudioLens = C.DASHBOARD_LENSES.AUDIO_DEFAULT;
        this.thumbLoadErrors = {};
        this.otherThumbLoadErrors = {};
        this.searchQuery = "";
        this.appliedSearchQuery = "";
        this.activeJob = null;
        this.queuedJobs = [];
        this.jobHistory = [];
        this.jobLogs = [];
        this.editorFile = null;
        this.editor = null;
        this.authUsers = [];
        this.apiKeys = [];
        this.maintenanceStatus = null;
        this.dashboard = {
          app_name: C.APP.NAME,
          app_version: C.APP.VERSION,
          stats: {
            total_files: 0,
            aac51_only: 0,
            has_metadata: 0,
            has_metadata_bytes: 0,
            needs_conversion: 0,
            needs_conversion_bytes: 0,
            untagged_audio: 0,
            untagged_audio_bytes: 0,
            no_subtitles: 0,
            with_subtitles: 0,
            playback_profile_configured: false,
            playback_profile_preset: "neutral",
            playback_profile_label: "Not Configured",
            last_scan_at: null,
            last_scan_status: null,
          },
          analytics: {
            storage: {
              disk_total_bytes: 0,
              disk_used_bytes: 0,
              disk_free_bytes: 0,
              mkv_bytes: 0,
              mkv_count: 0,
              mp4_bytes: 0,
              mp4_count: 0,
              media_bytes: 0,
              other_used_bytes: 0,
            },
            storage_by_codec: [],
            storage_by_resolution: [],
            total_audio_tracks: 0,
            audio_codecs: [],
            audio_channels: [],
            audio_languages: [],
            resolutions: [],
            video_codecs: [],
            dynamic_ranges: [],
          },
          scan_running: false,
          recent_activity: [],
        };
      },

      async submitFactoryReset() {
        if (!this.canSubmitFactoryReset) return;
        this.factoryResetBusy = true;
        this.factoryResetError = null;
        try {
          const payload = this.isLocalAuthEnabled
            ? { password: this.factoryResetPassword }
            : { confirm_text: String(this.factoryResetConfirmText || "").trim() };
          await Api.factoryReset(payload);

          this._disconnectStreams();
          this.factoryResetModalOpen = false;
          this.factoryResetPassword = "";
          this.factoryResetConfirmText = "";
          this.settingsModalOpen = false;
          this.jobsDrawerOpen = false;
          this._clearClientStorageAndStateForReset();

          this.onboardingAuthChoice = C.ONBOARDING.AUTH_CHOICE_LOCAL;
          this.onboardingForm = {
            username: "",
            display_name: "",
            password: "",
            confirmPassword: "",
          };
          this.onboardingWizardStep = C.ONBOARDING.STEP_ACCESS;
          this.onboardingDirection = C.ONBOARDING.DIR_FORWARD;
          this.onboardingActive = true;
          this.authNeedsSetup = true;
          this.authMode = C.AUTH_MODES.UNCONFIGURED;
          this.authUser = null;
          this.route = C.ROUTES.DASHBOARD;
          if (window.location.hash !== "#/") {
            window.history.replaceState(null, "", "#/");
          }
          await this.bootstrapSessionAndData();
          this.showToast(
            "MKV Forge was reset. Your media files were untouched.",
            "info"
          );
        } catch (err) {
          this.factoryResetError =
            err.message || "Factory reset failed. Please try again.";
        } finally {
          this.factoryResetBusy = false;
        }
      },

      async runMaintenance(action) {
        if (!action || this.maintenanceBusyAction) return;
        this.maintenanceBusyAction = action;
        this.maintenanceError = null;
        try {
          const result = await Api.runMaintenanceAction(action);
          if (action === "run-all") {
            const totalRemoved =
              Number(result.clean_temp?.removed_count || 0) +
              Number(result.prune_missing?.removed_count || 0) +
              Number(result.prune_jobs?.removed_count || 0);
            const reclaimedStr =
              result.total_bytes_reclaimed > 0
                ? ` • reclaimed ${Fmt.formatBytes(result.total_bytes_reclaimed)}`
                : "";
            this.showToast(
              `Cleanup complete (${totalRemoved} item(s) cleaned${reclaimedStr}).`,
              "success"
            );
          } else {
            const reclaimedStr =
              result.bytes_reclaimed > 0
                ? ` (${Fmt.formatBytes(result.bytes_reclaimed)} reclaimed)`
                : "";
            this.showToast(`${result.message}${reclaimedStr}`, "success");
          }
          await Promise.all([
            this.loadMaintenanceStatus(),
            this.loadDashboard(),
            this.loadJobs(),
          ]);
        } catch (err) {
          this.showToast(
            err.message || "Maintenance operation failed.",
            err.status === C.UNITS.HTTP_CONFLICT ? "info" : "error"
          );
          this.loadMaintenanceStatus();
        } finally {
          this.maintenanceBusyAction = null;
        }
      },

      async loadDashboard() {
        this.dashboardError = null;
        try {
          this.dashboard = await Api.getDashboard();
          if (this.dashboard && this.dashboard.user_settings) {
            this._applyUserSettings(this.dashboard.user_settings);
          }
        } catch (err) {
          if (err && err.status === 401) return;
          this.dashboardError = err.message || "Failed to load dashboard";
        } finally {
          this.dashboardLoading = false;
        }
      },

      async loadLibrary({
        clearStale = false,
        preserveSelection = false,
        silent = false,
      } = {}) {
        const reqSeq = ++this._libraryRequestSeq;
        if (this._libraryAbortController) {
          this._libraryAbortController.abort();
          this._libraryAbortController = null;
        }
        const abortController =
          typeof AbortController === "function" ? new AbortController() : null;
        this._libraryAbortController = abortController;

        const queryText = String(this.searchQuery || "").trim();
        const isSearching = Boolean(queryText);
        const includeFolderScope = this.isDirView && !isSearching;
        const focusFilepath = includeFolderScope
          ? this._pendingLibraryFocus || ""
          : "";
        // Search always runs recursively from root (/), and All Files is always root (/).
        const activeFolder = includeFolderScope
          ? FT.normalizeFolderPath(this.currentDir)
          : "";
        const targetScopeKey = includeFolderScope ? activeFolder : "__all__";
        const isFolderChanged =
          this._loadedLibraryFolderScope !== null &&
          this._loadedLibraryFolderScope !== targetScopeKey;
        const shouldClearStale = Boolean(clearStale || isFolderChanged);

        if (!silent) {
          this.libraryLoading = true;
        }
        this.libraryError = null;
        if (!preserveSelection) {
          this.selectedFileIds = [];
          this.closeContextMenu();
        }
        if (shouldClearStale) {
          this.files = [];
          this.subfolders = [];
          this.otherFiles = [];
          this.totalFiles = 0;
          this.totalPages = 0;
          this._loadedLibraryFolderScope = null;
        }
        try {
          const data = await Api.listFiles(
            {
              q: queryText,
              folder: activeFolder,
              focus_filepath: focusFilepath,
              audio_type: this.audioType,
              audio_codec: this.audioCodec,
              video_codec: this.videoCodec,
              resolution: this.resolution,
              dynamic_range: this.dynamicRange,
              audio_channels: this.audioChannels,
              audio_language: this.audioLanguage,
              no_subtitles: this.noSubtitles,
              has_metadata: this.hasMetadata,
              no_dolby: this.noDolby,
              needs_conversion: this.needsConversion,
              sort: this.sortField,
              order: this.sortOrder,
              page: this.page,
              limit: this.limit,
            },
            abortController ? { signal: abortController.signal } : {}
          );
          if (reqSeq !== this._libraryRequestSeq) return;

          // If the folder currently open in Folders view vanished on disk, step up cleanly
          if (
            includeFolderScope &&
            data.folder_exists === false &&
            FT.normalizeFolderPath(this.currentDir) !== C.FOLDER_TREE.ROOT_PATH
          ) {
            this._pendingLibraryReload = false;
            this._pendingLibraryFocus = null;
            if (!this._missingFolderFallbackOrigin) {
              this._missingFolderFallbackOrigin = FT.normalizeFolderPath(this.currentDir);
            }
            this.goUpDirectory({ replace: true });
            return;
          }

          if (this._missingFolderFallbackOrigin) {
            const missingOrigin = this._missingFolderFallbackOrigin;
            this._missingFolderFallbackOrigin = null;
            const landed = FT.normalizeFolderPath(this.currentDir);
            this.showToast(
              `Folder ${missingOrigin} no longer exists — opened ${landed}.`,
              "info"
            );
          }

          this.appliedSearchQuery = queryText;
          this._loadedLibraryFolderScope = targetScopeKey;
          if (focusFilepath) {
            this._pendingLibraryFocus = null;
            const focusId = Number(data.focus_file_id) || null;
            if (focusId) {
              this.page = Number(data.page) || this.page;
              this._pendingFileFocusId = focusId;
              this._syncUrlHash(true);
            } else if (data.folder_exists !== false) {
              this.showToast("File was deleted or moved.", "error");
            }
          }
          this.files = data.items || [];
          if (preserveSelection && this.selectedFileIds.length > 0) {
            const visibleIds = new Set(this.files.map((item) => item.id));
            this.selectedFileIds = this.selectedFileIds.filter((id) =>
              visibleIds.has(id)
            );
          }
          this.folders = data.folders || [];
          this.subfolders = includeFolderScope ? data.subfolders || [] : [];
          this.otherFiles = data.other_files || [];
          this.folderCounts = data.folder_counts || {};
          this.audioTypes = data.audio_types || [];
          this.facets = data.facets || {
            aac51_only: 0,
            has_metadata: 0,
            no_dolby: 0,
            audio_types: [],
          };
          this.totalFiles = data.total || 0;
          this.totalPages = data.total_pages || 0;
          if (this.totalPages > 0 && this.page > this.totalPages) {
            this.page = this.totalPages;
            this._syncUrlHash(true);
            this.loadLibrary({ preserveSelection });
            return;
          }
          this._lastLoadedLibraryHash = this._buildCurrentLibraryHash();
        } catch (err) {
          if (
            reqSeq !== this._libraryRequestSeq ||
            (err && (err.detail === "aborted" || err.status === 401))
          ) {
            return;
          }
          this.libraryError = err.message || "Failed to load library";
        } finally {
          if (this._libraryAbortController === abortController) {
            this._libraryAbortController = null;
          }
          if (reqSeq === this._libraryRequestSeq) {
            this.libraryLoading = false;
            if (this._pendingFileFocusId) {
              const focusId = this._pendingFileFocusId;
              this._pendingFileFocusId = null;
              this._scheduleLibraryFileFocus(focusId);
            }
            if (this._pendingLibraryReload && this.route === C.ROUTES.LIBRARY) {
              this._pendingLibraryReload = false;
              this.loadLibrary({ preserveSelection: true });
            } else if (
              this.route === C.ROUTES.LIBRARY &&
              this._pendingLibraryScrollRestore
            ) {
              this._scheduleLibraryScrollRestore({ consume: true });
            }
          }
        }
      },

      async loadJobs({ force = false } = {}) {
        if (this._loadJobsPromise) {
          if (force) {
            this._loadJobsPendingRefresh = true;
            await this._loadJobsPromise;
            if (this._loadJobsPromise) {
              return this._loadJobsPromise;
            }
            return;
          }
          return this._loadJobsPromise;
        }
        this._loadJobsPendingRefresh = false;
        this.jobsLoading = true;
        this.jobsError = null;
        let needsTrailingRefresh = false;
        const promise = (async () => {
          try {
            const data = await Api.getJobs();
            const normalizedActiveJobs = Array.isArray(data.active_jobs)
              ? data.active_jobs
              : data.active
              ? [data.active]
              : [];
            this.jobsState = {
              active: data.active || normalizedActiveJobs[0] || null,
              active_jobs: normalizedActiveJobs,
              queued: Array.isArray(data.queued) ? data.queued : [],
              history: Array.isArray(data.history) ? data.history : [],
            };
            if (JL) {
              this.liveJobsById = JL.syncActiveMapFromJobsState(
                this.liveJobsById,
                this.jobsState
              );
            }
            this._pruneBusySelection();
          } catch (err) {
            if (err && err.status === 401) return;
            this.jobsError = err.message || "Failed to load jobs";
          } finally {
            this.jobsLoading = false;
            needsTrailingRefresh = this._loadJobsPendingRefresh;
            this._loadJobsPendingRefresh = false;
            if (this._loadJobsPromise === promise) {
              this._loadJobsPromise = null;
            }
          }
          if (needsTrailingRefresh) {
            await this.loadJobs({ force: false });
          }
        })();
        this._loadJobsPromise = promise;
        return promise;
      },

      _pruneBusySelection() {
        if (!Array.isArray(this.selectedFileIds) || this.selectedFileIds.length === 0) {
          return;
        }
        const byId = new Map((this.files || []).map((f) => [f.id, f]));
        const next = this.selectedFileIds.filter((id) => {
          const f = byId.get(id);
          return !f || !this.isFileLocked(f);
        });
        if (next.length !== this.selectedFileIds.length) {
          this.selectedFileIds = next;
        }
      },

      async loadEditor(fileId) {
        this.editorLoading = true;
        this.editorError = null;
        this.editorConflictMessage = null;
        this.editorExternalChange = null;
        this.editorDiscardConfirmOpen = false;
        this.addAudioMenuOpen = false;
        this.addAudioModalOpen = false;
        this.addAudioDraft = null;
        this.importTrackModal = null;
        if (this.chaptersModal) {
          this.closeChaptersModal();
        }
        if (this.addAttachmentModal) {
          this.closeAddAttachmentModal();
        }
        this._cleanupEditorAttachmentPreviews();
        this._resetCliPreview();
        this.folderPickerOpen = false;
        this.folderTree = null;
        this._syncBodyScrollLock(true);
        try {
          const detail = await Api.getFileDetail(fileId);
          this.editorFile = detail;
          this.editor = Ed.createEditorState(detail, this.userSettings);
          const activeJob = this.getFileJobStatus(detail);
          if (activeJob && activeJob.state === C.STATUSES.QUEUED) {
            this.showToast(this._busyLockMessage(detail), "info");
          }
          if (this._pendingOpenChaptersFileId === detail.id) {
            this._pendingOpenChaptersFileId = null;
            this.openChaptersModal();
          }
          this._hydrateLibraryBehindColdEditor(detail);
        } catch (err) {
          if (err && err.status === 401) return;
          this.editorFile = null;
          this.editor = null;
          this.editorError = err.message || "Failed to load media file details";
          this._hydrateLibraryBehindColdEditor(null);
        } finally {
          this.editorLoading = false;
        }
      },

      _hydrateLibraryBehindColdEditor(detail) {
        if (this._lastLoadedLibraryHash || this.files.length > 0 || this.libraryLoading) {
          return;
        }
        if (
          detail &&
          detail.folder &&
          this.isDirView &&
          !this._getLibraryReturnOrigin()
        ) {
          this.currentDir = FT.normalizeFolderPath(detail.folder);
        }
        this.loadLibrary({ clearStale: false });
      },

      // Chapters Sheet controller methods (delegated from chapters_controller.js)
      ...ChCtrl.createMethods(),

      // Split / Trim & Join / Append Sheet controller methods (delegated from split_join_controller.js)
      ...SJCtrl.createMethods(),

      // Watch-Folder Auto-Processing (Inbox Rules) controller methods (delegated from inbox_controller.js)
      ...InboxCtrl.createMethods(),

      // Standalone Settings -> Templates manager controller methods (delegated from templates_controller.js)
      ...TemplatesCtrl.createMethods(),

      // System & Engine Telemetry controller methods (delegated from system_metrics_controller.js)
      ...SystemMetricsCtrl.createMethods(),

      // Resumable Single, Multi-File & Folder Library Upload controller methods (delegated from upload_controller.js)
      ...UploadCtrl.createMethods(),

      // Editor actions (+ Add Audio dropdown -> Progressive-Disclosure modal -> Inline track)
      _resolveDefaultBitrateForDraft(targetCodec, resolvedChannels) {
        const cfg = Ed.getBitrateConfigFor(targetCodec, resolvedChannels);
        if (!cfg.options || cfg.options.length === 0) return null;
        const tierBitrate = Ed.resolveQualityBitrate(
          targetCodec,
          resolvedChannels,
          this.effectiveAudioQuality
        );
        if (tierBitrate && cfg.options.includes(tierBitrate)) {
          return tierBitrate;
        }
        return cfg.defaultBitrate;
      },

      openAddAudioChoice(option, { expandAdvanced = false } = {}) {
        if (!this.editor || !option || this.isEditorFileBusy) return;
        this.addAudioMenuOpen = false;
        const tracks =
          Array.isArray(option.eligibleTracks) && option.eligibleTracks.length > 0
            ? option.eligibleTracks
            : this.editorAudioTracks;
        const preferred =
          tracks.find((t) => t.id === option.preferredSourceTrackId) || tracks[0];
        const sourceLang = preferred
          ? preferred.language || C.EDITOR.DEFAULT_LANGUAGE
          : C.EDITOR.DEFAULT_LANGUAGE;
        const sourceChannels = preferred
          ? Number(preferred.audio_channels || C.EDITOR.MAX_DOLBY_CHANNELS)
          : C.EDITOR.MAX_DOLBY_CHANNELS;
        const requestedChannels =
          option.targetChannels !== undefined ? option.targetChannels : null;
        const resolvedChannels = Ed.resolveTargetChannels(
          sourceChannels,
          option.codec,
          requestedChannels
        );
        const preferredBitrate = this._resolveDefaultBitrateForDraft(
          option.codec,
          resolvedChannels
        );

        this.addAudioDraft = {
          targetCodec: option.codec,
          targetChannels: requestedChannels,
          sourceTrackId: preferred ? preferred.id : null,
          bitrate: preferredBitrate,
          audioDynamics: C.EDITOR.AUDIO_DYNAMICS_ORIGINAL || "original",
          language: sourceLang,
          trackTitle: Ed.buildDefaultAudioTitle(
            sourceLang,
            option.codec,
            resolvedChannels,
            preferredBitrate,
            this.userSettings && this.userSettings.smart_fill_track_format,
            C.EDITOR.AUDIO_DYNAMICS_ORIGINAL || "original"
          ),
          titleManuallyEdited: false,
          setAsDefault: true,
          dropSourceTrack: false,
          advancedOpen: Boolean(expandAdvanced),
        };
        this.addAudioModalOpen = true;
      },

      openCustomAddAudio() {
        if (!this.editor || this.isEditorFileBusy) return;
        const recommended = this.editorRecommendedAudioOptions;
        if (recommended.length > 0) {
          this.openAddAudioChoice(recommended[0], { expandAdvanced: true });
          return;
        }
        const firstAudio = this.editorAudioTracks[0];
        if (!firstAudio) return;
        let preferredCodec = this.resolvedDefaultAudioCodec;
        if (
          Ed.getCodecMeta(preferredCodec).requiresLosslessSource &&
          !Ed.isLosslessAudioTrack(firstAudio)
        ) {
          preferredCodec = C.EDITOR.CODEC_EAC3;
        }
        this.openAddAudioChoice(
          {
            codec: preferredCodec,
            targetChannels: null,
            preferredSourceTrackId: firstAudio.id,
            eligibleTracks: this.editorAudioTracks,
          },
          { expandAdvanced: true }
        );
      },

      editAddedAudio() {
        if (!this.editor || !this.editor.audioFix.enabled || this.isEditorFileBusy) return;
        this.addAudioMenuOpen = false;
        this.addAudioDraft = {
          targetChannels: null,
          audioDynamics: C.EDITOR.AUDIO_DYNAMICS_ORIGINAL || "original",
          ...this.editor.audioFix,
          advancedOpen: false,
        };
        this.addAudioModalOpen = true;
      },

      closeAddAudioModal() {
        this.addAudioModalOpen = false;
        this.addAudioDraft = null;
      },

      _refreshDraftAudioTitle() {
        if (!this.addAudioDraft || this.addAudioDraft.titleManuallyEdited) return;
        const resolvedCh = this.editorDraftResolvedChannels;
        this.addAudioDraft.trackTitle = Ed.buildDefaultAudioTitle(
          this.addAudioDraft.language,
          this.addAudioDraft.targetCodec,
          resolvedCh,
          this.addAudioDraft.bitrate,
          this.userSettings && this.userSettings.smart_fill_track_format,
          this.addAudioDraft.audioDynamics
        );
      },

      onDraftBaseAudioChange() {
        if (!this.addAudioDraft) return;
        const src = this.editorDraftSourceTrack;
        if (src) {
          this.addAudioDraft.language =
            src.language || C.EDITOR.DEFAULT_LANGUAGE;
          const meta = Ed.getCodecMeta(this.addAudioDraft.targetCodec);
          if (meta.requiresLosslessSource && !Ed.isLosslessAudioTrack(src)) {
            const fallback = Ed.getAvailableTargetCodecs(src).find(
              (c) =>
                !Ed.isConversionCombinationBlocked(
                  src,
                  c.codec,
                  this.addAudioDraft.targetChannels
                ).blocked
            );
            let defaultCodec = this.resolvedDefaultAudioCodec;
            if (Ed.getCodecMeta(defaultCodec).requiresLosslessSource) {
              defaultCodec = C.EDITOR.CODEC_EAC3;
            }
            this.addAudioDraft.targetCodec = fallback
              ? fallback.codec
              : defaultCodec;
          }
          const srcCh = Number(src.audio_channels || C.EDITOR.MAX_DOLBY_CHANNELS);
          const maxCh = Math.min(
            srcCh,
            Ed.getCodecMeta(this.addAudioDraft.targetCodec).maxChannels ||
              C.EDITOR.MAX_DOLBY_CHANNELS
          );
          if (
            this.addAudioDraft.targetChannels !== null &&
            this.addAudioDraft.targetChannels >= maxCh
          ) {
            this.addAudioDraft.targetChannels = null;
          }
          const resolvedCh = this.editorDraftResolvedChannels;
          const rateCfg = Ed.getBitrateConfigFor(
            this.addAudioDraft.targetCodec,
            resolvedCh
          );
          if (rateCfg.options.length === 0) {
            this.addAudioDraft.bitrate = null;
          } else if (!rateCfg.options.includes(this.addAudioDraft.bitrate)) {
            this.addAudioDraft.bitrate = this._resolveDefaultBitrateForDraft(
              this.addAudioDraft.targetCodec,
              resolvedCh
            );
          }
        }
        this._refreshDraftAudioTitle();
      },

      onDraftTargetCodecChange(nextCodec) {
        if (!this.addAudioDraft || !nextCodec) return;
        this.addAudioDraft.targetCodec = nextCodec;
        if (Ed.getCodecMeta(nextCodec).isLossless) {
          this.addAudioDraft.audioDynamics =
            C.EDITOR.AUDIO_DYNAMICS_ORIGINAL || "original";
        }
        const src = this.editorDraftSourceTrack;
        const srcCh = Number((src && src.audio_channels) || C.EDITOR.MAX_DOLBY_CHANNELS);
        const maxCh = Math.min(
          srcCh,
          Ed.getCodecMeta(nextCodec).maxChannels || C.EDITOR.MAX_DOLBY_CHANNELS
        );
        if (
          this.addAudioDraft.targetChannels !== null &&
          this.addAudioDraft.targetChannels >= maxCh
        ) {
          this.addAudioDraft.targetChannels = null;
        }
        const resolvedCh = this.editorDraftResolvedChannels;
        this.addAudioDraft.bitrate = this._resolveDefaultBitrateForDraft(
          nextCodec,
          resolvedCh
        );
        this._refreshDraftAudioTitle();
      },

      onDraftChannelsChange(nextChannelValue) {
        if (!this.addAudioDraft) return;
        this.addAudioDraft.targetChannels =
          nextChannelValue === null || nextChannelValue === undefined
            ? null
            : Number(nextChannelValue);
        const resolvedCh = this.editorDraftResolvedChannels;
        this.addAudioDraft.bitrate = this._resolveDefaultBitrateForDraft(
          this.addAudioDraft.targetCodec,
          resolvedCh
        );
        this._refreshDraftAudioTitle();
      },

      onDraftLanguageChange() {
        this._refreshDraftAudioTitle();
      },

      onDraftBitrateChange(rate) {
        if (!this.addAudioDraft) return;
        this.addAudioDraft.bitrate = rate;
        this._refreshDraftAudioTitle();
      },

      onDraftAudioDynamicsChange(modeId) {
        if (!this.addAudioDraft || !modeId) return;
        if (this.editorDraftCodecMeta && this.editorDraftCodecMeta.isLossless) {
          this.addAudioDraft.audioDynamics =
            C.EDITOR.AUDIO_DYNAMICS_ORIGINAL || "original";
          return;
        }
        this.addAudioDraft.audioDynamics = modeId;
        this._refreshDraftAudioTitle();
      },

      toggleTrackCommentaryFlag(track) {
        if (!track) return;
        track.flag_commentary = !track.flag_commentary;
        if (track.flag_commentary && track.type === "audio") {
          track.default_track = false;
        }
      },

      clearDraftAudioTitle() {
        if (!this.addAudioDraft) return;
        this.addAudioDraft.trackTitle = "";
        this.addAudioDraft.titleManuallyEdited = true;
      },

      resetDraftAudioTitle() {
        if (!this.addAudioDraft) return;
        this.addAudioDraft.titleManuallyEdited = false;
        this._refreshDraftAudioTitle();
      },

      defaultAddedAudioTitle() {
        if (!this.editor || !this.editor.audioFix || !this.editor.audioFix.enabled) {
          return "";
        }
        const src = Ed.findSelectedSourceAudio(this.editor);
        const resolvedCh = Ed.resolveTargetChannels(
          src ? src.audio_channels : C.EDITOR.MAX_DOLBY_CHANNELS,
          this.editor.audioFix.targetCodec,
          this.editor.audioFix.targetChannels
        );
        return Ed.buildDefaultAudioTitle(
          this.editor.audioFix.language,
          this.editor.audioFix.targetCodec,
          resolvedCh,
          this.editor.audioFix.bitrate,
          this.userSettings && this.userSettings.smart_fill_track_format,
          this.editor.audioFix.audioDynamics
        );
      },

      sanitizeAddedAudioMetadata() {
        if (!this.editor || !this.editor.audioFix || !this.editor.audioFix.enabled) return;
        this.editor.audioFix.trackTitle = this.defaultAddedAudioTitle();
        this.editor.audioFix.titleManuallyEdited = false;
      },

      onDraftTitleInput() {
        if (!this.addAudioDraft) return;
        this.addAudioDraft.titleManuallyEdited = true;
      },

      confirmAddAudio() {
        if (!this.editor || !this.addAudioDraft) return;
        if (this.addAudioDraft.sourceTrackId === null) {
          this.showToast("Please choose a base audio track.", "error");
          return;
        }
        const status = this.editorDraftBlockStatus;
        if (status && status.blocked) {
          this.showToast(status.reason || "Invalid conversion combination.", "error");
          return;
        }
        const { advancedOpen: _ignoreUiFlag, ...persistedDraft } = this.addAudioDraft;
        this.editor.audioFix = {
          ...persistedDraft,
          enabled: true,
        };
        this.closeAddAudioModal();
      },

      removeAddedAudio() {
        if (!this.editor) return;
        this.editor.audioFix.enabled = false;
        this.editor.audioFix.sourceTrackId = null;
        this.editor.audioFix.dropSourceTrack = false;
      },

      // Phase 10: Import External Audio & Subtitles (From Storage or Device Upload)
      async openImportTrackModal(kind, existingExt = null) {
        if (!this.editor || this.isEditorFileBusy) return;
        this.addAudioMenuOpen = false;
        const normalizedKind =
          kind === C.EXTERNAL_TRACKS.KIND_AUDIO
            ? C.EXTERNAL_TRACKS.KIND_AUDIO
            : C.EXTERNAL_TRACKS.KIND_SUBTITLES;
        const isEditing = Boolean(existingExt && existingExt.id);

        if (
          !isEditing &&
          (this.editor.externalTracks || []).length >= C.EXTERNAL_TRACKS.MAX_PER_JOB
        ) {
          this.showToast(
            `Maximum ${C.EXTERNAL_TRACKS.MAX_PER_JOB} imported tracks per job.`,
            "error"
          );
          return;
        }

        const initialDir =
          (existingExt &&
            existingExt.source === C.EXTERNAL_TRACKS.SOURCE_STORAGE &&
            existingExt.path &&
            FT.normalizeFolderPath(
              existingExt.path.slice(0, existingExt.path.lastIndexOf("/")) || "/"
            )) ||
          (this.editorFile && this.editorFile.folder
            ? FT.normalizeFolderPath(this.editorFile.folder)
            : C.FOLDER_TREE.ROOT_PATH);

        this.importTrackModal = {
          isEditing,
          id: existingExt ? existingExt.id : null,
          kind: normalizedKind,
          source: existingExt
            ? existingExt.source
            : C.EXTERNAL_TRACKS.SOURCE_STORAGE,
          path: existingExt ? existingExt.path : null,
          uploadId: existingExt ? existingExt.uploadId : null,
          originalUploadId: existingExt ? existingExt.uploadId : null,
          originalFilename: existingExt ? existingExt.originalFilename : "",
          sizeBytes: existingExt ? Number(existingExt.sizeBytes || 0) : 0,
          trackName: existingExt ? existingExt.trackName || "" : "",
          titleManuallyEdited: Boolean(existingExt && existingExt.trackName),
          language: existingExt
            ? existingExt.language || C.EDITOR.DEFAULT_LANGUAGE
            : this.userSettings.preferred_language || "eng",
          defaultTrack: existingExt ? Boolean(existingExt.defaultTrack) : false,
          forcedTrack: existingExt ? Boolean(existingExt.forcedTrack) : false,
          convertToSrt: existingExt ? Boolean(existingExt.convertToSrt) : false,
          syncDelayMs: existingExt ? Number(existingExt.syncDelayMs || 0) : 0,
          storageDir: initialDir,
          storageSubfolders: [],
          storageFiles: [],
          storageLoading: false,
          uploading: false,
          uploadProgress: 0,
          error: null,
        };

        await this.browseImportStorageDir(initialDir);
      },

      async browseImportStorageDir(folderPath) {
        if (!this.importTrackModal) return;
        const normalized = FT.normalizeFolderPath(folderPath);
        this.importTrackModal.storageDir = normalized;
        this.importTrackModal.storageLoading = true;
        this.importTrackModal.error = null;
        try {
          const data = await Api.listFolders(normalized, {
            includeFiles: true,
            kind: this.importTrackModal.kind,
          });
          if (!this.importTrackModal) return;
          this.importTrackModal.storageDir = data.path || normalized;
          this.importTrackModal.storageSubfolders = data.entries || [];
          this.importTrackModal.storageFiles = data.files || [];
        } catch (err) {
          if (this.importTrackModal) {
            this.importTrackModal.error =
              err.message || "Failed to browse storage folder.";
          }
        } finally {
          if (this.importTrackModal) {
            this.importTrackModal.storageLoading = false;
          }
        }
      },

      goUpImportStorageDir() {
        if (!this.importTrackModal) return;
        const cur = FT.normalizeFolderPath(this.importTrackModal.storageDir);
        if (cur === C.FOLDER_TREE.ROOT_PATH) return;
        const idx = cur.lastIndexOf("/");
        const parent = idx <= 0 ? C.FOLDER_TREE.ROOT_PATH : cur.slice(0, idx);
        this.browseImportStorageDir(parent);
      },

      selectImportStorageFile(fileEntry) {
        if (!this.importTrackModal || !fileEntry) return;
        this.importTrackModal.source = C.EXTERNAL_TRACKS.SOURCE_STORAGE;
        this.importTrackModal.path = fileEntry.path;
        this.importTrackModal.originalFilename = fileEntry.name;
        this.importTrackModal.sizeBytes = Number(fileEntry.size_bytes || 0);
        this.importTrackModal.error = null;
        if (!Ed.isConvertibleExternalSubtitle(fileEntry.name)) {
          this.importTrackModal.convertToSrt = false;
        }
        if (!this.importTrackModal.titleManuallyEdited) {
          this.importTrackModal.trackName = Ed.buildDefaultExternalTitle(
            this.importTrackModal.language,
            this.importTrackModal.kind,
            fileEntry.name
          );
        }
      },

      async handleImportDeviceFile(file) {
        if (!this.importTrackModal || !file || this.importTrackModal.uploading) return;
        const modal = this.importTrackModal;
        const prevTempUploadId =
          modal.uploadId && modal.uploadId !== modal.originalUploadId
            ? modal.uploadId
            : null;

        modal.uploading = true;
        modal.uploadProgress = 0;
        modal.error = null;
        try {
          const staged = await Api.uploadExternalTrack(
            modal.kind,
            file,
            (pct) => {
              if (this.importTrackModal) {
                this.importTrackModal.uploadProgress = pct;
              }
            }
          );
          if (!this.importTrackModal) {
            // Modal closed mid-upload: clean up orphaned staged file
            Api.deleteUploadedTrack(staged.upload_id).catch(() => {});
            return;
          }
          if (prevTempUploadId) {
            Api.deleteUploadedTrack(prevTempUploadId).catch(() => {});
          }
          this.importTrackModal.source = C.EXTERNAL_TRACKS.SOURCE_UPLOAD;
          this.importTrackModal.uploadId = staged.upload_id;
          this.importTrackModal.originalFilename = staged.original_filename;
          this.importTrackModal.sizeBytes = Number(staged.size_bytes || 0);
          this.importTrackModal.uploadProgress = 100;
          if (!Ed.isConvertibleExternalSubtitle(staged.original_filename)) {
            this.importTrackModal.convertToSrt = false;
          }
          if (!this.importTrackModal.titleManuallyEdited) {
            this.importTrackModal.trackName = Ed.buildDefaultExternalTitle(
              this.importTrackModal.language,
              this.importTrackModal.kind,
              staged.original_filename
            );
          }
        } catch (err) {
          if (this.importTrackModal) {
            this.importTrackModal.error = err.message || "Upload failed.";
          }
        } finally {
          if (this.importTrackModal) {
            this.importTrackModal.uploading = false;
          }
        }
      },

      onImportLanguageChange() {
        if (!this.importTrackModal || this.importTrackModal.titleManuallyEdited) return;
        this.importTrackModal.trackName = Ed.buildDefaultExternalTitle(
          this.importTrackModal.language,
          this.importTrackModal.kind,
          this.importTrackModal.originalFilename
        );
      },

      closeImportTrackModal() {
        const modal = this.importTrackModal;
        this.importTrackModal = null;
        if (
          modal &&
          modal.uploadId &&
          modal.uploadId !== modal.originalUploadId
        ) {
          Api.deleteUploadedTrack(modal.uploadId).catch(() => {});
        }
      },

      confirmImportTrackModal() {
        const modal = this.importTrackModal;
        if (!this.editor || !modal || modal.uploading) return;

        if (modal.source === C.EXTERNAL_TRACKS.SOURCE_STORAGE && !modal.path) {
          modal.error = "Select a file from Storage or switch to Upload from Device.";
          return;
        }
        if (modal.source === C.EXTERNAL_TRACKS.SOURCE_UPLOAD && !modal.uploadId) {
          modal.error = "Upload a file from your device or switch to From Storage.";
          return;
        }

        // If replacing a previous staged upload on edit, clean up the old upload
        if (
          modal.originalUploadId &&
          (modal.source !== C.EXTERNAL_TRACKS.SOURCE_UPLOAD ||
            modal.uploadId !== modal.originalUploadId)
        ) {
          Api.deleteUploadedTrack(modal.originalUploadId).catch(() => {});
        }

        Ed.upsertExternalTrack(this.editor, {
          id: modal.id,
          kind: modal.kind,
          source: modal.source,
          path:
            modal.source === C.EXTERNAL_TRACKS.SOURCE_STORAGE ? modal.path : null,
          uploadId:
            modal.source === C.EXTERNAL_TRACKS.SOURCE_UPLOAD
              ? modal.uploadId
              : null,
          originalFilename: modal.originalFilename,
          sizeBytes: modal.sizeBytes,
          trackName: modal.trackName,
          language: modal.language,
          defaultTrack: modal.defaultTrack,
          forcedTrack: modal.forcedTrack,
          convertToSrt:
            modal.kind === C.EXTERNAL_TRACKS.KIND_SUBTITLES &&
            Boolean(modal.convertToSrt) &&
            Ed.isConvertibleExternalSubtitle(
              modal.originalFilename || modal.path || ""
            ),
          syncDelayMs: modal.syncDelayMs,
        });
        this.importTrackModal = null;
      },

      get canConvertImportedSubtitle() {
        const modal = this.importTrackModal;
        if (!modal || modal.kind !== C.EXTERNAL_TRACKS.KIND_SUBTITLES) return false;
        const candidateName = modal.originalFilename || modal.path || "";
        return Ed.isConvertibleExternalSubtitle(candidateName);
      },

      get isInfoModalReadonly() {
        if (!this.infoModal || !this.infoModal.data) return false;
        const data = this.infoModal.data;
        return (
          this.isFileBusy(data) ||
          this.isFileScanning(data) ||
          Boolean(this.exportingSubtitleFileIds[data.id])
        );
      },

      get infoModalActiveJob() {
        if (!this.infoModal || !this.infoModal.data) return null;
        return this.getFileJobStatus(this.infoModal.data);
      },

      async exportSubtitleTrack(fileId, trackId) {
        if (!fileId || trackId === null || trackId === undefined) return;
        if (this.exportingSubtitleFileIds[fileId]) return;
        this.exportingSubtitleFileIds = {
          ...this.exportingSubtitleFileIds,
          [fileId]: true,
        };
        try {
          const resp = await Api.exportSubtitles(fileId, [trackId]);
          if (resp && resp.job && resp.job.id) {
            const job = resp.job;
            if (job.status === C.STATUSES.RUNNING) {
              this.liveJobsById = {
                ...this.liveJobsById,
                [job.id]: {
                  job_id: job.id,
                  filepath: job.filepath,
                  status: C.STATUSES.RUNNING,
                  stage: C.SUBTITLES.STAGE_EXPORT,
                  stage_label: "Exporting subtitle to .srt",
                  percent: 0,
                  speed: null,
                  eta: null,
                  lane: job.lane || C.JOB_LANES.IO,
                },
              };
            } else {
              const curQueued = Array.isArray(this.jobsState.queued)
                ? this.jobsState.queued
                : [];
              if (!curQueued.some((q) => q && q.id === job.id)) {
                this.jobsState = {
                  ...this.jobsState,
                  queued: [...curQueued, job],
                };
              }
            }
          }
          const planned =
            Array.isArray(resp.planned_filenames) && resp.planned_filenames.length > 0
              ? resp.planned_filenames.join(", ")
              : ".srt";
          this.showToast(`Exporting subtitle → ${planned}`, "success");
          await this.loadJobs({ force: true });
        } catch (err) {
          this.showToast(
            (err && err.message) || "Failed to start subtitle export.",
            "error"
          );
        } finally {
          const next = { ...this.exportingSubtitleFileIds };
          delete next[fileId];
          this.exportingSubtitleFileIds = next;
        }
      },

      removeImportedTrack(extId) {
        if (!this.editor || !extId) return;
        const removed = Ed.removeExternalTrack(this.editor, extId);
        if (
          removed &&
          removed.source === C.EXTERNAL_TRACKS.SOURCE_UPLOAD &&
          removed.uploadId
        ) {
          Api.deleteUploadedTrack(removed.uploadId).catch(() => {});
        }
      },

      // Unified Folder Tree Picker modal actions (Save As / Move Files / Move Folder / Browse)
      async _openFolderPickerWithConfig({
        purpose,
        initialPath,
        title,
        confirmLabel,
        context = null,
      }) {
        this.folderPickerPurpose = purpose;
        this.folderPickerTitle = title;
        this.folderPickerConfirmLabel = confirmLabel;
        this.folderPickerContext = context;
        this.folderPickerSubmitting = false;
        this.folderTree = FT.createFolderTreeState(
          initialPath || C.FOLDER_TREE.ROOT_PATH
        );
        this.folderPickerOpen = true;
        this._scheduleMobileNavSync();

        const ancestors = FT.getAncestorPaths(this.folderTree.selectedPath);
        const toLoad = ancestors.length > 1 ? ancestors.slice(0, -1) : ancestors;
        for (const folderPath of toLoad) {
          await this._loadFolderChildren(folderPath);
        }
      },

      async openFolderPicker() {
        if (!this.editor || !this.editor.saveAs) return;
        const initialPath =
          this.editor.saveAs.folder ||
          (this.editorFile ? this.editorFile.folder : C.FOLDER_TREE.ROOT_PATH);
        await this._openFolderPickerWithConfig({
          purpose: "save_as",
          initialPath,
          title: "Choose Destination Folder",
          confirmLabel: "Select Folder",
        });
      },

      async openMoveFilesModal(fileIds) {
        const ids = Array.isArray(fileIds) ? fileIds.filter(Boolean) : [];
        if (ids.length === 0) return;
        this.bulkActionsMenuOpen = false;
        const countLabel = ids.length === 1 ? "1 File" : `${ids.length} Files`;
        await this._openFolderPickerWithConfig({
          purpose: "move_files",
          initialPath: this.isDirView ? this.currentDir : C.FOLDER_TREE.ROOT_PATH,
          title: `Move ${countLabel} To…`,
          confirmLabel: `Move ${countLabel}`,
          context: { fileIds: ids },
        });
      },

      async openCopyFilesModal(fileIds, { initialPath = null } = {}) {
        const ids = Array.isArray(fileIds) ? fileIds.filter(Boolean) : [];
        if (ids.length === 0) return;
        this.bulkActionsMenuOpen = false;
        const countLabel = ids.length === 1 ? "1 File" : `${ids.length} Files`;
        const resolvedInitial =
          initialPath ||
          (this.isDirView ? this.currentDir : C.FOLDER_TREE.ROOT_PATH);
        await this._openFolderPickerWithConfig({
          purpose: "copy_files",
          initialPath: resolvedInitial,
          title: `Copy ${countLabel} To…`,
          confirmLabel: "Copy Here",
          context: { fileIds: ids },
        });
      },

      openVerifyFilesModal(fileIds, { title = null } = {}) {
        const ids = Array.isArray(fileIds) ? fileIds.filter(Boolean) : [];
        if (ids.length === 0) return;
        this.bulkActionsMenuOpen = false;
        const countLabel = ids.length === 1 ? "1 File" : `${ids.length} Files`;
        const defaultMode =
          (C.VERIFY && C.VERIFY.MODES && C.VERIFY.MODES.QUICK) || "quick";
        this.verifyModal = {
          fileIds: ids,
          title: title || countLabel,
          mode: defaultMode,
          submitting: false,
          error: null,
        };
        this._syncBodyScrollLock();
        this._scheduleMobileNavSync();
      },

      closeVerifyFilesModal() {
        if (this.verifyModal && this.verifyModal.submitting) return;
        this.verifyModal = null;
        this._syncBodyScrollLock();
        this._scheduleMobileNavSync();
      },

      async submitVerifyFiles() {
        if (!this.verifyModal || this.verifyModal.submitting) return;
        const { fileIds, mode } = this.verifyModal;
        if (!Array.isArray(fileIds) || fileIds.length === 0) return;
        this.verifyModal.submitting = true;
        this.verifyModal.error = null;
        try {
          const res = await Api.verifyFiles(fileIds, mode);
          this.verifyModal = null;
          this._syncBodyScrollLock();
          this._scheduleMobileNavSync();
          this.clearSelection();
          this.loadJobs({ force: true });
          const modeLabel = mode === "deep" ? "Deep Decode" : "Quick Check";
          const enqueuedCount = Number(res.enqueued || 0);
          const failedCount = Number(res.failed || 0);
          if (failedCount > 0) {
            const firstErr =
              ((res.results || []).find((r) => !r.ok) || {}).error ||
              "some files skipped";
            this.showToast(
              `Queued ${enqueuedCount} ${modeLabel} ${enqueuedCount === 1 ? "check" : "checks"}, skipped ${failedCount}: ${firstErr}`,
              "info"
            );
          } else {
            this.showToast(
              `Queued ${modeLabel} for ${enqueuedCount} ${enqueuedCount === 1 ? "file" : "files"}.`,
              "success"
            );
          }
        } catch (err) {
          if (this.verifyModal) {
            this.verifyModal.error =
              (err && err.message) || "Failed to queue integrity verification.";
          }
        } finally {
          if (this.verifyModal) {
            this.verifyModal.submitting = false;
          }
        }
      },

      formatVerifyStatusSummary(item) {
        if (!item || !item.verify_status) return "";
        const modeLabel = item.verify_mode === "deep" ? "Deep" : "Quick";
        const timePart = item.verified_at
          ? ` • ${Fmt.formatDateTime(item.verified_at)}`
          : "";
        if (item.verify_status === "corrupt") {
          const count = Number(item.verify_error_count || 0);
          const errPart =
            count > 0 ? `${count} ${count === 1 ? "error" : "errors"}` : "errors found";
          return `Corrupt (${errPart} · ${modeLabel})${timePart}`;
        }
        return `Verified OK (${modeLabel})${timePart}`;
      },

      async openMoveOtherFileModal(otherFile) {
        if (!otherFile || !otherFile.filepath) return;
        await this._openFolderPickerWithConfig({
          purpose: "move_other_file",
          initialPath: this.isDirView ? this.currentDir : C.FOLDER_TREE.ROOT_PATH,
          title: `Move "${otherFile.name}" To…`,
          confirmLabel: "Move File Here",
          context: { filepath: otherFile.filepath, name: otherFile.name },
        });
      },

      async openMoveFolderModal(folderPath) {
        const normalized = FT.normalizeFolderPath(folderPath);
        if (normalized === C.FOLDER_TREE.ROOT_PATH) return;
        const parentIdx = normalized.lastIndexOf("/");
        const parentPath = parentIdx <= 0 ? C.FOLDER_TREE.ROOT_PATH : normalized.slice(0, parentIdx);
        await this._openFolderPickerWithConfig({
          purpose: "move_folder",
          initialPath: parentPath,
          title: `Move Folder "${Fmt.basenameOf(normalized)}" To…`,
          confirmLabel: "Move Folder Here",
          context: { path: normalized },
        });
      },

      closeFolderPicker() {
        this.folderPickerOpen = false;
        this.folderPickerSubmitting = false;
        this._scheduleMobileNavSync();
      },

      // Phase 16: Speaker & Audio System Test Generator modal lifecycle
      get testMediaEval() {
        return TM.evaluateTestMediaConfig(
          this.testMediaDraft,
          this.activePlaybackProfile
        );
      },

      get testMediaAllowedContainers() {
        if (!this.testMediaDraft) return [C.TEST_MEDIA.VIDEO_CONTAINER];
        return TM.getAllowedContainers(
          this.testMediaDraft.outputMode,
          this.testMediaDraft.codec
        );
      },

      get testMediaBitrateConfig() {
        if (!this.testMediaDraft) return { options: [], defaultBitrate: null };
        return TM.getBitrateConfig(
          this.testMediaDraft.codec,
          this.testMediaDraft.layout
        );
      },

      get testMediaProfilePresetSpec() {
        return TM.resolveProfileRecommendedSpec(this.activePlaybackProfile);
      },

      get testMediaActivePresetId() {
        if (!this.testMediaDraft) return null;
        return TM.detectMatchingPresetId(
          this.testMediaDraft,
          this.activePlaybackProfile,
          this.testMediaDraft.activePresetId || null
        );
      },

      openTestMediaModal({
        destinationDir = null,
        fromProfile = false,
      } = {}) {
        this.scanMenuOpen = false;
        this.folderBarMenuOpen = false;
        const resolvedDir =
          destinationDir ||
          (this.route === C.ROUTES.LIBRARY && this.isDirView
            ? this.currentDir
            : C.TEST_MEDIA.DEFAULT_DESTINATION_DIR);
        this.testMediaDraft = TM.createTestMediaDraft({
          playbackProfile: this.activePlaybackProfile,
          destinationDir: resolvedDir,
          fromProfile: Boolean(
            fromProfile ||
              (this.activePlaybackProfile &&
                this.activePlaybackProfile.preset !== "neutral")
          ),
        });
        this.testMediaBusy = false;
        this.testMediaError = null;
        this.testMediaResult = null;
        this.testMediaModalOpen = true;
      },

      closeTestMediaModal() {
        if (this.testMediaBusy) return;
        this.testMediaModalOpen = false;
        this.testMediaError = null;
      },

      async openTestMediaFolderPicker() {
        if (!this.testMediaDraft) return;
        await this._openFolderPickerWithConfig({
          purpose: "test_media",
          initialPath:
            this.testMediaDraft.destinationDir ||
            C.TEST_MEDIA.DEFAULT_DESTINATION_DIR,
          title: "Choose Destination Folder",
          confirmLabel: "Select Folder",
        });
      },

      _syncTestMediaDraftDefaults() {
        if (!this.testMediaDraft) return;
        const allowed = TM.getAllowedContainers(
          this.testMediaDraft.outputMode,
          this.testMediaDraft.codec
        );
        if (!allowed.includes(this.testMediaDraft.container)) {
          this.testMediaDraft.container = allowed[0];
        }
        const brCfg = TM.getBitrateConfig(
          this.testMediaDraft.codec,
          this.testMediaDraft.layout
        );
        if (
          brCfg.defaultBitrate === null ||
          !brCfg.options.includes(this.testMediaDraft.bitrate)
        ) {
          this.testMediaDraft.bitrate = brCfg.defaultBitrate;
        }
        if (!this.testMediaDraft.filenameEdited) {
          this.testMediaDraft.filename = TM.buildDefaultTestFilename(
            this.testMediaDraft
          );
        }
        this.testMediaDraft.activePresetId = TM.detectMatchingPresetId(
          this.testMediaDraft,
          this.activePlaybackProfile,
          null
        );
        this.testMediaError = null;
      },

      onTestMediaOutputModeChange(mode) {
        if (!this.testMediaDraft) return;
        this.testMediaDraft.outputMode = mode;
        this._syncTestMediaDraftDefaults();
      },

      onTestMediaCodecChange(codec) {
        if (!this.testMediaDraft) return;
        this.testMediaDraft.codec = codec;
        this._syncTestMediaDraftDefaults();
      },

      onTestMediaLayoutChange(layout) {
        if (!this.testMediaDraft) return;
        this.testMediaDraft.layout = layout;
        this._syncTestMediaDraftDefaults();
      },

      onTestMediaSignalChange(signalType) {
        if (!this.testMediaDraft) return;
        this.testMediaDraft.signalType = signalType;
        this._syncTestMediaDraftDefaults();
      },

      onTestMediaContainerChange(container) {
        if (!this.testMediaDraft) return;
        this.testMediaDraft.container = container;
        if (!this.testMediaDraft.filenameEdited) {
          this.testMediaDraft.filename = TM.buildDefaultTestFilename(
            this.testMediaDraft
          );
        }
        this.testMediaDraft.activePresetId = TM.detectMatchingPresetId(
          this.testMediaDraft,
          this.activePlaybackProfile,
          null
        );
        this.testMediaError = null;
      },

      onTestMediaPresetClick(presetId) {
        if (!this.testMediaDraft) return;
        this.testMediaDraft = TM.applyTestMediaPreset(
          this.testMediaDraft,
          presetId,
          this.activePlaybackProfile
        );
        this.testMediaError = null;
      },

      async submitTestMediaGenerate() {
        if (!this.testMediaDraft || this.testMediaBusy) return;
        const evalRes = this.testMediaEval;
        if (!evalRes.valid) {
          this.testMediaError = evalRes.blockReason || "Invalid configuration.";
          return;
        }
        this.testMediaBusy = true;
        this.testMediaError = null;
        try {
          const payload = TM.buildTestMediaPayload(this.testMediaDraft);
          const result = await Api.generateTestMedia(payload);
          this.testMediaResult = result;
          this.showToast(`Generated ${result.filename}`, "success");
          this.loadDashboard();
          if (this.route === C.ROUTES.LIBRARY) {
            this.loadLibrary({ preserveSelection: true, silent: true });
          }
        } catch (err) {
          this.testMediaError =
            err.message || "Failed to generate speaker test file.";
        } finally {
          this.testMediaBusy = false;
        }
      },

      viewGeneratedTestInLibrary() {
        const res = this.testMediaResult;
        const targetFolder =
          (res && res.folder) ||
          (this.testMediaDraft && this.testMediaDraft.destinationDir) ||
          C.FOLDER_TREE.ROOT_PATH;
        this.testMediaModalOpen = false;
        this.settingsModalOpen = false;
        this.openFolderInLibrary(targetFolder);
      },

      async _loadFolderChildren(folderPath) {
        if (!this.folderTree) return;
        const normalized = FT.normalizeFolderPath(folderPath);
        this.folderTree.loading = { ...this.folderTree.loading, [normalized]: true };
        this.folderTree.error = null;
        try {
          const data = await Api.listFolders(normalized);
          if (this.folderTree) {
            FT.mergeFolderChildren(this.folderTree, data.path, data.entries || []);
          }
        } catch (err) {
          if (this.folderTree) {
            this.folderTree.error = err.message || "Failed to load folders";
          }
        } finally {
          if (this.folderTree) {
            const nextLoading = { ...this.folderTree.loading };
            delete nextLoading[normalized];
            this.folderTree.loading = nextLoading;
          }
        }
      },

      async toggleFolderNode(row) {
        if (!this.folderTree || !row) return;
        const path = row.path;
        if (this.folderTree.expanded[path]) {
          const nextExpanded = { ...this.folderTree.expanded };
          delete nextExpanded[path];
          this.folderTree.expanded = nextExpanded;
          return;
        }
        this.folderTree.expanded = { ...this.folderTree.expanded, [path]: true };
        if (!this.folderTree.loadedPaths[path]) {
          await this._loadFolderChildren(path);
        }
      },

      selectFolderNode(path) {
        if (!this.folderTree) return;
        this.folderTree.selectedPath = FT.normalizeFolderPath(path);
        this.folderTree.error = null;
      },

      async confirmFolderPicker() {
        if (!this.folderTree || this.folderPickerSubmitting) return;
        const chosenPath = this.folderTree.selectedPath;

        if (this.folderPickerPurpose === "save_as") {
          if (this.editor && this.editor.saveAs) {
            this.editor.saveAs.folder = chosenPath;
          }
          this.closeFolderPicker();
          return;
        }

        if (this.folderPickerPurpose === "test_media") {
          if (this.testMediaDraft) {
            this.testMediaDraft.destinationDir = chosenPath;
            this.testMediaError = null;
          }
          this.closeFolderPicker();
          return;
        }

        if (this.folderPickerPurpose === "batch_save_as") {
          if (this.batchModal && this.batchModal.rule) {
            this.batchModal.rule.destination_folder = chosenPath;
            this.onBatchRuleChange();
          }
          this.closeFolderPicker();
          return;
        }

        if (this.folderPickerPurpose === "split_dest") {
          if (this.splitModal) {
            this.splitModal.destinationFolder = chosenPath;
            this.scheduleSplitPreview();
          }
          this.closeFolderPicker();
          return;
        }

        if (this.folderPickerPurpose === "join_dest") {
          if (this.joinModal) {
            this.joinModal.destinationFolder = chosenPath;
            this.scheduleJoinPreview();
          }
          this.closeFolderPicker();
          return;
        }

        if (this.folderPickerPurpose === "upload_dest") {
          const normalized = FT.normalizeFolderPath(chosenPath);
          this.uploadState.targetFolder = normalized;
          this.closeFolderPicker();
          this.openUploadFilePicker(normalized);
          return;
        }

        if (this.folderPickerPurpose === "inbox_folder") {
          const normalized = FT.normalizeFolderPath(chosenPath);
          if (normalized === C.FOLDER_TREE.ROOT_PATH) {
            this.folderTree.error =
              "Choose a dedicated subfolder (like /downloads) rather than the storage root.";
            return;
          }
          if (this.inboxRuleModal) {
            this.inboxRuleModal.folderPath = normalized;
            if (!String(this.inboxRuleModal.name || "").trim()) {
              const leaf = normalized.split("/").filter(Boolean).pop();
              if (leaf) {
                this.inboxRuleModal.name = `${leaf} Auto`;
              }
            }
            this.inboxRuleModal.error = null;
          }
          this.closeFolderPicker();
          return;
        }

        if (this.folderPickerPurpose === "inbox_dest") {
          const normalized = FT.normalizeFolderPath(chosenPath);
          if (this.inboxRuleModal) {
            this.inboxRuleModal.destinationFolderOverride = normalized;
            this.inboxRuleModal.error = null;
          }
          this.closeFolderPicker();
          return;
        }

        if (this.folderPickerPurpose === "template_dest") {
          const normalized = FT.normalizeFolderPath(chosenPath);
          if (this.templateModal && this.templateModal.rule) {
            this.templateModal.rule.destination_folder = normalized;
            this.templateModal.error = null;
          }
          this.closeFolderPicker();
          return;
        }

        if (this.folderPickerPurpose === "move_files") {
          const fileIds =
            (this.folderPickerContext && this.folderPickerContext.fileIds) || [];
          if (fileIds.length === 0) return;
          this.folderPickerSubmitting = true;
          this.folderTree.error = null;
          try {
            const res = await Api.moveFiles(fileIds, chosenPath);
            this.closeFolderPicker();
            this.clearSelection();
            await this.loadLibrary();
            this.loadDashboard();
            this.loadJobs({ force: true });
            if (res.failed > 0) {
              const firstErr =
                (res.results.find((r) => !r.ok) || {}).error || "some files failed";
              this.showToast(
                `Moved ${res.succeeded}, skipped ${res.failed}: ${firstErr}`,
                "info"
              );
            } else {
              this.showToast(
                `Moved ${res.succeeded} ${res.succeeded === 1 ? "file" : "files"} to ${chosenPath}.`,
                "success"
              );
            }
          } catch (err) {
            this.folderTree.error = err.message || "Failed to move files.";
          } finally {
            this.folderPickerSubmitting = false;
          }
          return;
        }

        if (this.folderPickerPurpose === "copy_files") {
          const fileIds =
            (this.folderPickerContext && this.folderPickerContext.fileIds) || [];
          if (fileIds.length === 0) return;
          this.folderPickerSubmitting = true;
          this.folderTree.error = null;
          try {
            const res = await Api.copyFiles(fileIds, chosenPath);
            this.closeFolderPicker();
            this.clearSelection();
            this.loadJobs({ force: true });
            const enqueuedCount = Number(res.enqueued || 0);
            const failedCount = Number(res.failed || 0);
            if (failedCount > 0) {
              const firstErr =
                (res.results.find((r) => !r.ok) || {}).error ||
                "some files skipped";
              this.showToast(
                `Queued ${enqueuedCount} ${enqueuedCount === 1 ? "copy" : "copies"}, skipped ${failedCount}: ${firstErr}`,
                "info"
              );
            } else {
              this.showToast(
                `Queued copy of ${enqueuedCount} ${enqueuedCount === 1 ? "file" : "files"} to ${chosenPath}.`,
                "success"
              );
            }
          } catch (err) {
            this.folderTree.error = err.message || "Failed to queue copy.";
          } finally {
            this.folderPickerSubmitting = false;
          }
          return;
        }

        if (this.folderPickerPurpose === "move_other_file") {
          const srcFilepath =
            this.folderPickerContext && this.folderPickerContext.filepath;
          const srcName =
            (this.folderPickerContext && this.folderPickerContext.name) ||
            Fmt.basenameOf(srcFilepath || "");
          if (!srcFilepath) return;
          this.folderPickerSubmitting = true;
          this.folderTree.error = null;
          try {
            await Api.moveOtherFile(srcFilepath, chosenPath);
            this.closeFolderPicker();
            await this.loadLibrary();
            this.loadJobs({ force: true });
            this.showToast(`Moved ${srcName} to ${chosenPath}.`, "success");
          } catch (err) {
            this.folderTree.error = err.message || "Failed to move file.";
          } finally {
            this.folderPickerSubmitting = false;
          }
          return;
        }

        if (this.folderPickerPurpose === "scratch_storage_folder") {
          const normalized = FT.normalizeFolderPath(chosenPath);
          if (normalized === C.FOLDER_TREE.ROOT_PATH) {
            this.folderTree.error =
              "Choose a subfolder inside /storage (not the library root).";
            return;
          }
          const relFolder = normalized.replace(/^\/+/, "");
          this.folderPickerSubmitting = true;
          this.folderTree.error = null;
          try {
            const updated = await Api.updateSettings({
              stage1_scratch_mode: "storage_folder",
              stage1_scratch_storage_folder: relFolder,
            });
            this._applyUserSettings(updated);
            await this.loadProcessingRuntime();
            this.closeFolderPicker();
            this.showToast(
              `Stage 1 temp folder set to /${relFolder} (excluded from library scans).`,
              "success"
            );
          } catch (err) {
            this.folderTree.error =
              err.message || "Failed to save temp folder.";
          } finally {
            this.folderPickerSubmitting = false;
          }
          return;
        }

        if (this.folderPickerPurpose === "move_folder") {
          const srcPath =
            this.folderPickerContext && this.folderPickerContext.path;
          if (!srcPath) return;
          this.folderPickerSubmitting = true;
          this.folderTree.error = null;
          try {
            const res = await Api.moveFolder(srcPath, chosenPath);
            this.closeFolderPicker();
            if (
              this.currentDir === srcPath ||
              this.currentDir.startsWith(`${srcPath}/`)
            ) {
              this.currentDir = res.new_path || chosenPath;
              this._syncUrlHash(true);
            }
            await this.loadLibrary();
            this.loadDashboard();
            this.loadJobs({ force: true });
            this.showToast(
              `Moved folder to ${res.new_path} (${res.affected_files} indexed files updated).`,
              "success"
            );
          } catch (err) {
            this.folderTree.error = err.message || "Failed to move folder.";
          } finally {
            this.folderPickerSubmitting = false;
          }
        }
      },

      async submitCreateSubfolder() {
        if (!this.folderTree || this.folderTree.creatingFolder) return;
        const name = String(this.folderTree.newFolderName || "").trim();
        if (!name) {
          this.folderTree.error = "Enter a folder name.";
          return;
        }
        const parentPath = this.folderTree.selectedPath || C.FOLDER_TREE.ROOT_PATH;
        this.folderTree.creatingFolder = true;
        this.folderTree.error = null;
        try {
          const created = await Api.createFolder(parentPath, name);
          this.folderTree.expanded = { ...this.folderTree.expanded, [parentPath]: true };
          await this._loadFolderChildren(parentPath);
          this.folderTree.selectedPath = created.path;
          this.folderTree.newFolderName = "";
          this.folderTree.newFolderOpen = false;
          if (this.route === C.ROUTES.LIBRARY && this.showSubfolders && this.currentDir === parentPath) {
            this.loadLibrary();
          }
          this.showToast(`Created folder ${created.path}.`, "success");
        } catch (err) {
          this.folderTree.error = err.message || "Failed to create folder.";
        } finally {
          if (this.folderTree) {
            this.folderTree.creatingFolder = false;
          }
        }
      },

      // =================================================================
      // Phase 9: Library Explorer Views, Context Menu & File/Folder Ops
      // =================================================================
      setLibraryView(viewMode) {
        if (
          viewMode !== C.LIBRARY_VIEWS.DIR &&
          viewMode !== C.LIBRARY_VIEWS.LIST
        ) {
          return;
        }
        this.scanMenuOpen = false;
        const viewChanged = this.libraryView !== viewMode;
        this.libraryView = viewMode;
        try {
          window.localStorage.setItem(C.STORAGE_KEYS.LIBRARY_VIEW, viewMode);
        } catch (_err) {
          // Safe fallback
        }
        if (this.route !== C.ROUTES.LIBRARY) {
          this._clearLibraryReturnOrigin();
          this.page = C.PAGINATION.DEFAULT_PAGE;
          this.clearSelection();
          this.navigate(C.ROUTES.LIBRARY);
          return;
        }
        if (!viewChanged) return;
        this._clearLibraryReturnOrigin();
        this.page = C.PAGINATION.DEFAULT_PAGE;
        this.clearSelection();
        this.closeContextMenu();
        this._syncUrlHash(true);
        this.loadLibrary({ clearStale: true });
      },

      toggleMobileSelectFromMenu() {
        this.scanMenuOpen = false;
        if (this.route !== C.ROUTES.LIBRARY) {
          this.mobileSelectMode = true;
          this.navigate(C.ROUTES.LIBRARY);
          return;
        }
        this.toggleMobileSelectMode();
      },

      setFolderLayout(layout) {
        this.folderBarMenuOpen = false;
        if (
          layout !== C.FOLDER_LAYOUTS.GRID &&
          layout !== C.FOLDER_LAYOUTS.LIST
        ) {
          return;
        }
        if (this.folderLayout === layout) return;
        this.folderLayout = layout;
        this.closeContextMenu();
        try {
          window.localStorage.setItem(C.STORAGE_KEYS.FOLDER_LAYOUT, layout);
        } catch (_err) {
          // Safe fallback
        }
      },

      openDirectory(folderPath, { replace = false } = {}) {
        this.folderBarMenuOpen = false;
        this._clearLibraryReturnOrigin();
        if (!replace) {
          this._missingFolderFallbackOrigin = null;
        }
        const normalized = FT.normalizeFolderPath(folderPath);
        this.currentDir = normalized;
        this.page = C.PAGINATION.DEFAULT_PAGE;
        this.clearSelection();
        this.closeContextMenu();
        this._syncUrlHash(Boolean(replace));
        this.loadLibrary({ clearStale: true });
      },

      goUpDirectory({ replace = false } = {}) {
        const normalized = FT.normalizeFolderPath(this.currentDir);
        if (normalized === C.FOLDER_TREE.ROOT_PATH) return;
        const idx = normalized.lastIndexOf("/");
        const parent = idx <= 0 ? C.FOLDER_TREE.ROOT_PATH : normalized.slice(0, idx);
        this.openDirectory(parent, { replace });
      },

      // Unified Context Menu (File & Folder actions)
      openOtherFileContextMenu(otherFile, event) {
        if (!otherFile) return;
        const pos = computeContextMenuPosition(
          event,
          C.CONTEXT_MENU.OTHER_FILE_MENU_HEIGHT_PX || C.CONTEXT_MENU.FOLDER_MENU_HEIGHT_PX
        );
        this.contextMenu = {
          kind: "other_file",
          otherFile,
          title: otherFile.name,
          left: pos.left,
          top: pos.top,
        };
      },

      openOtherFileNotice(otherFile) {
        if (!otherFile) return;
        this.showToast(
          `${otherFile.name} is not an editable MKV/MP4 container. Use the menu to download, rename, move, or delete.`,
          "info"
        );
      },

      openFileContextMenu(file, event) {
        if (!file) return;
        const pos = computeContextMenuPosition(
          event,
          C.CONTEXT_MENU.FILE_MENU_HEIGHT_PX
        );
        this.contextMenu = {
          kind: "file",
          file,
          title: file.filename,
          left: pos.left,
          top: pos.top,
        };
      },

      openFolderContextMenu(sub, event) {
        if (!sub || !sub.path) return;
        const pos = computeContextMenuPosition(
          event,
          C.CONTEXT_MENU.FOLDER_MENU_HEIGHT_PX
        );
        this.contextMenu = {
          kind: "folder",
          folder: sub,
          title: sub.name || Fmt.basenameOf(sub.path),
          left: pos.left,
          top: pos.top,
        };
      },

      closeContextMenu() {
        this.contextMenu = null;
        this._scheduleMobileNavSync();
      },

      async openFileInfoModal(file) {
        if (!file || !file.id) return;
        if (this.isFileScanning(file)) {
          this.showToast("Scanning metadata — ready in a moment.", "info");
          return;
        }
        if (this.isFileScanError(file)) {
          this.showToast(
            "Metadata scan failed — use Re-scan from the menu to retry.",
            "error"
          );
          return;
        }
        this.infoModal = {
          fileId: file.id,
          filename: file.filename || Fmt.basenameOf(file.filepath),
          loading: true,
          error: null,
          data: null,
        };
        this._scheduleMobileNavSync();
        try {
          const data = await Api.getFileInfo(file.id);
          if (this.infoModal && this.infoModal.fileId === file.id) {
            this.infoModal.data = data;
          }
        } catch (err) {
          if (this.infoModal && this.infoModal.fileId === file.id) {
            this.infoModal.error = err.message || "Failed to load media info.";
          }
        } finally {
          if (this.infoModal && this.infoModal.fileId === file.id) {
            this.infoModal.loading = false;
          }
        }
      },

      closeFileInfoModal() {
        this.infoModal = null;
        this._scheduleMobileNavSync();
      },

      _triggerNativeBrowserDownload(url, filename) {
        if (!url || typeof document === "undefined" || !document.createElement) return;
        const anchor = document.createElement("a");
        anchor.href = url;
        if (filename) {
          anchor.setAttribute("download", String(filename));
        } else {
          anchor.setAttribute("download", "");
        }
        anchor.rel = "noopener";
        anchor.style.display = "none";
        if (document.body && typeof document.body.appendChild === "function") {
          document.body.appendChild(anchor);
          anchor.click();
          document.body.removeChild(anchor);
        } else {
          anchor.click();
        }
      },

      async _preflightAndDownload(url, filename) {
        if (!url) return false;
        try {
          await Api.preflightDownload(url);
        } catch (err) {
          if (err && err.status === 401) return false;
          this.showToast(
            (err && err.message) || "Unable to download file right now.",
            err && err.status === 409 ? "info" : "error"
          );
          return false;
        }
        this._triggerNativeBrowserDownload(url, filename);
        return true;
      },

      async downloadMediaFile(file) {
        if (!file || !file.id) return false;
        if (this.isFileBusy(file)) {
          this.showToast(this._busyLockMessage(file), "info");
          return false;
        }
        if (this.isFileScanning(file)) {
          this.showToast("Scanning metadata — ready in a moment.", "info");
          return false;
        }
        const url = Api.getFileDownloadUrl(file.id);
        return this._preflightAndDownload(url, file.filename || Fmt.basenameOf(file.filepath));
      },

      async downloadOtherFile(otherFile) {
        if (!otherFile || !otherFile.filepath) return false;
        const url = Api.getOtherFileDownloadUrl(otherFile.filepath);
        return this._preflightAndDownload(url, otherFile.name || Fmt.basenameOf(otherFile.filepath));
      },

      runContextMenuAction(action) {
        const menu = this.contextMenu;
        this.closeContextMenu();
        if (!menu) return;

        if (menu.kind === "file" && menu.file) {
          if (action === "view_progress") {
            this.openJobsDrawer();
            return;
          }
          if (this.isFileBusy(menu.file)) {
            if (action === "info") {
              this.openFileInfoModal(menu.file);
              return;
            }
            this.showToast(this._busyLockMessage(menu.file), "info");
            return;
          }
          if (this.isFileScanning(menu.file)) {
            this.showToast("Scanning metadata — ready in a moment.", "info");
            return;
          }
          if (action === "process") {
            this.openEditor(menu.file);
            return;
          }
          if (action === "chapters") {
            this.openEditor(menu.file, { openChapters: true });
            return;
          }
          if (action === "info") {
            this.openFileInfoModal(menu.file);
            return;
          }
          if (action === "download") {
            this.downloadMediaFile(menu.file);
            return;
          }
          if (action === "rename") {
            this.openRenameFileModal(menu.file);
          } else if (action === "move") {
            this.openMoveFilesModal([menu.file.id]);
          } else if (action === "copy") {
            this.openCopyFilesModal([menu.file.id], {
              initialPath: menu.file.folder,
            });
          } else if (action === "verify") {
            this.openVerifyFilesModal([menu.file.id], {
              title: menu.file.filename,
            });
          } else if (action === "split") {
            this.openSplitModal(menu.file);
          } else if (action === "rescan") {
            this.rescanSingleFile(menu.file);
          } else if (action === "delete") {
            this.openDeleteFilesModal([menu.file]);
          }
          return;
        }

        if (menu.kind === "other_file" && menu.otherFile) {
          if (action === "download") {
            this.downloadOtherFile(menu.otherFile);
          } else if (action === "rename") {
            this.openRenameOtherFileModal(menu.otherFile);
          } else if (action === "move") {
            this.openMoveOtherFileModal(menu.otherFile);
          } else if (action === "delete") {
            this.openDeleteOtherFileModal(menu.otherFile);
          }
          return;
        }

        if (menu.kind === "folder" && menu.folder) {
          if (action === "upload_folder") {
            this.openUploadFilePicker(menu.folder.path);
          } else if (action === "batch_folder") {
            this.openBatchModalForFolder(menu.folder.path);
          } else if (action === "inbox_rule") {
            this.openInboxRuleEditorForFolder(menu.folder.path);
          } else if (action === "rename") {
            this.openRenameFolderModal(menu.folder.path);
          } else if (action === "move") {
            this.openMoveFolderModal(menu.folder.path);
          } else if (action === "delete") {
            this.openDeleteFolderModal(menu.folder.path);
          }
        }
      },

      // Multi-Select Helpers
      isFileSelected(fileId) {
        return this.selectedFileIds.includes(fileId);
      },

      toggleFileSelection(fileId) {
        const target = (this.files || []).find((f) => f.id === fileId);
        if (target && this.isFileLocked(target)) {
          this.selectedFileIds = this.selectedFileIds.filter((id) => id !== fileId);
          this._scheduleMobileNavSync();
          return;
        }
        if (this.isFileSelected(fileId)) {
          this.selectedFileIds = this.selectedFileIds.filter((id) => id !== fileId);
        } else {
          this.selectedFileIds = [...this.selectedFileIds, fileId];
        }
        this._scheduleMobileNavSync();
      },

      toggleSelectAllPage() {
        if (this.allPageFilesSelected) {
          this.selectedFileIds = [];
        } else {
          this.selectedFileIds = (this.files || [])
            .filter((f) => !this.isFileLocked(f))
            .map((f) => f.id);
        }
        this._scheduleMobileNavSync();
      },

      clearSelection() {
        this.selectedFileIds = [];
        this.mobileSelectMode = false;
        this.bulkActionsMenuOpen = false;
        this._scheduleMobileNavSync();
      },

      toggleMobileSelectMode() {
        this.mobileSelectMode = !this.mobileSelectMode;
        if (!this.mobileSelectMode) {
          this.selectedFileIds = [];
        }
        this._scheduleMobileNavSync();
      },

      // Touch Long-Press Selection Helpers (400ms hold, 10px scroll cancel, ghost-click suppression)
      _longPressTimer: null,
      _longPressStartX: 0,
      _longPressStartY: 0,
      _longPressFileId: null,
      _suppressClickUntilMs: 0,
      _suppressClickFileId: null,
      _touchPressActive: false,

      startFileLongPress(file, event) {
        if (!file || !file.id || this.isFileLocked(file)) return;
        const touches = event && event.touches;
        if (!touches || touches.length !== 1) {
          this.cancelFileLongPress();
          return;
        }
        this.cancelFileLongPress();
        this._touchPressActive = true;
        this._longPressFileId = file.id;
        this._longPressStartX = Number(touches[0].clientX) || 0;
        this._longPressStartY = Number(touches[0].clientY) || 0;
        this._longPressTimer = setTimeout(() => {
          this._longPressTimer = null;
          if (!this.isFileLocked(file)) {
            this.mobileSelectMode = true;
            if (!this.isFileSelected(file.id)) {
              this.toggleFileSelection(file.id);
            }
            this._suppressClickFileId = file.id;
            this._suppressClickUntilMs =
              Date.now() + C.LONG_PRESS.GHOST_CLICK_SUPPRESS_MS;
            try {
              if (
                typeof navigator !== "undefined" &&
                typeof navigator.vibrate === "function"
              ) {
                navigator.vibrate(C.LONG_PRESS.HAPTIC_MS);
              }
            } catch (_err) {
              // Ignore unsupported haptics
            }
          }
        }, C.LONG_PRESS.DURATION_MS);
      },

      moveFileLongPress(event) {
        if (!this._longPressTimer) return;
        const touches = event && event.touches;
        if (!touches || touches.length !== 1) {
          this.cancelFileLongPress();
          return;
        }
        const dx = (Number(touches[0].clientX) || 0) - this._longPressStartX;
        const dy = (Number(touches[0].clientY) || 0) - this._longPressStartY;
        if (Math.hypot(dx, dy) > C.LONG_PRESS.MOVE_CANCEL_PX) {
          this.cancelFileLongPress();
        }
      },

      cancelFileLongPress() {
        if (this._longPressTimer !== null) {
          clearTimeout(this._longPressTimer);
          this._longPressTimer = null;
        }
        this._longPressFileId = null;
      },

      endFileLongPress() {
        this.cancelFileLongPress();
        this._touchPressActive = false;
      },

      handleFileCardContextMenu(file, event) {
        const isTouchTriggered = Boolean(
          this._touchPressActive ||
            Date.now() <= this._suppressClickUntilMs ||
            (event && event.pointerType === "touch") ||
            (event &&
              event.sourceCapabilities &&
              event.sourceCapabilities.firesTouchEvents)
        );
        if (isTouchTriggered) {
          return;
        }
        this.openFileContextMenu(file, event);
      },

      onFileTileClick(file) {
        if (!file || !file.id) return;
        if (
          this._suppressClickFileId === file.id &&
          Date.now() <= this._suppressClickUntilMs
        ) {
          this._suppressClickFileId = null;
          this._suppressClickUntilMs = 0;
          return;
        }
        if (this.mobileSelectMode) {
          if (!this.isFileLocked(file)) {
            this.toggleFileSelection(file.id);
          }
          return;
        }
        this.openFileInfoModal(file);
      },

      // New Folder Modal (in Library Directory View)
      openNewFolderModal(parentPath = null) {
        this.folderBarMenuOpen = false;
        this.newFolderModal = {
          parent: FT.normalizeFolderPath(parentPath || this.currentDir),
          name: "",
          submitting: false,
          error: null,
        };
      },

      async submitNewFolderModal() {
        if (!this.newFolderModal || this.newFolderModal.submitting) return;
        const name = String(this.newFolderModal.name || "").trim();
        if (!name) {
          this.newFolderModal.error = "Enter a folder name.";
          return;
        }
        this.newFolderModal.submitting = true;
        this.newFolderModal.error = null;
        try {
          const created = await Api.createFolder(this.newFolderModal.parent, name);
          this.newFolderModal = null;
          await this.loadLibrary();
          this.showToast(`Created folder ${created.path}.`, "success");
        } catch (err) {
          this.newFolderModal.error = err.message || "Failed to create folder.";
        } finally {
          if (this.newFolderModal) {
            this.newFolderModal.submitting = false;
          }
        }
      },

      // Rename Modal (File or Folder)
      openRenameFileModal(file) {
        if (!file) return;
        this.renameModal = {
          kind: "file",
          fileId: file.id,
          originalName: file.filename,
          newName: file.filename,
          submitting: false,
          error: null,
        };
      },

      openRenameOtherFileModal(otherFile) {
        if (!otherFile || !otherFile.filepath) return;
        this.renameModal = {
          kind: "other_file",
          filepath: otherFile.filepath,
          originalName: otherFile.name,
          newName: otherFile.name,
          submitting: false,
          error: null,
        };
      },

      openRenameFolderModal(folderPath) {
        const normalized = FT.normalizeFolderPath(folderPath);
        if (normalized === C.FOLDER_TREE.ROOT_PATH) return;
        const currentName = Fmt.basenameOf(normalized);
        this.renameModal = {
          kind: "folder",
          path: normalized,
          originalName: currentName,
          newName: currentName,
          submitting: false,
          error: null,
        };
      },

      async submitRenameModal() {
        if (!this.renameModal || this.renameModal.submitting) return;
        const newName = String(this.renameModal.newName || "").trim();
        if (!newName) {
          this.renameModal.error = "Enter a new name.";
          return;
        }
        this.renameModal.submitting = true;
        this.renameModal.error = null;
        try {
          if (this.renameModal.kind === "file") {
            const updated = await Api.renameFile(this.renameModal.fileId, newName);
            this.renameModal = null;
            this.clearSelection();
            await this.loadLibrary();
            this.loadJobs({ force: true });
            this.showToast(`Renamed to ${updated.filename}.`, "success");
          } else if (this.renameModal.kind === "other_file") {
            const res = await Api.renameOtherFile(this.renameModal.filepath, newName);
            this.renameModal = null;
            await this.loadLibrary();
            this.loadJobs({ force: true });
            this.showToast(
              res.promoted_to_media
                ? `Renamed to ${Fmt.basenameOf(res.new_filepath)} — scanning metadata…`
                : `Renamed to ${Fmt.basenameOf(res.new_filepath || newName)}.`,
              "success"
            );
          } else {
            const oldPath = this.renameModal.path;
            const res = await Api.renameFolder(oldPath, newName);
            this.renameModal = null;
            if (
              this.currentDir === oldPath ||
              this.currentDir.startsWith(`${oldPath}/`)
            ) {
              this.currentDir = res.new_path || C.FOLDER_TREE.ROOT_PATH;
              this._syncUrlHash(true);
            }
            await this.loadLibrary();
            this.loadJobs({ force: true });
            this.showToast(`Renamed folder to ${res.new_path}.`, "success");
          }
        } catch (err) {
          this.renameModal.error = err.message || "Rename failed.";
        } finally {
          if (this.renameModal) {
            this.renameModal.submitting = false;
          }
        }
      },

      get shouldConfirmDeleteFile() {
        return (
          !this.userSettings ||
          this.userSettings.confirm_delete_file !== false
        );
      },

      // Delete Confirmation Modal (Files, Other Files, Folder, or Save As + Delete Original)
      openDeleteFilesModal(fileList) {
        const items = Array.isArray(fileList) ? fileList.filter(Boolean) : [];
        if (items.length === 0) return;
        this.deleteModal = {
          kind: "files",
          fileIds: items.map((f) => f.id),
          names: items.map((f) => f.filename),
          submitting: false,
          error: null,
        };
        if (!this.shouldConfirmDeleteFile) {
          this.submitDeleteModal();
        }
      },

      openDeleteSelectedFilesModal() {
        const selected = this.files.filter((f) => this.selectedFileIds.includes(f.id));
        this.openDeleteFilesModal(selected);
      },

      openDeleteOtherFileModal(otherFile) {
        if (!otherFile || !otherFile.filepath) return;
        this.deleteModal = {
          kind: "other_file",
          filepath: otherFile.filepath,
          names: [otherFile.name],
          submitting: false,
          error: null,
        };
        if (!this.shouldConfirmDeleteFile) {
          this.submitDeleteModal();
        }
      },

      openDeleteFolderModal(folderPath) {
        const normalized = FT.normalizeFolderPath(folderPath);
        if (normalized === C.FOLDER_TREE.ROOT_PATH) return;
        const count = Number(this.folderCounts[normalized] || 0);
        this.deleteModal = {
          kind: "folder",
          path: normalized,
          name: Fmt.basenameOf(normalized),
          indexedFileCount: count,
          recursive: false,
          submitting: false,
          error: null,
        };
        if (!this.shouldConfirmDeleteFile && count === 0) {
          this.submitDeleteModal();
        }
      },

      async submitDeleteModal() {
        if (!this.deleteModal || this.deleteModal.submitting) return;
        if (this.deleteModal.kind === "save_as_delete_original") {
          this.deleteModal = null;
          await this.submitEditorJob(true);
          return;
        }
        this.deleteModal.submitting = true;
        this.deleteModal.error = null;
        try {
          if (this.deleteModal.kind === "files") {
            const res = await Api.deleteFiles(this.deleteModal.fileIds);
            this.deleteModal = null;
            this.clearSelection();
            await this.loadLibrary();
            this.loadDashboard();
            this.loadJobs({ force: true });
            if (res.failed > 0) {
              const firstErr =
                (res.results.find((r) => !r.ok) || {}).error || "some files failed";
              this.showToast(
                `Deleted ${res.succeeded}, failed ${res.failed}: ${firstErr}`,
                "error"
              );
            } else {
              this.showToast(
                `Deleted ${res.succeeded} ${res.succeeded === 1 ? "file" : "files"}.`,
                "success"
              );
            }
          } else if (this.deleteModal.kind === "other_file") {
            const name = (this.deleteModal.names && this.deleteModal.names[0]) || "file";
            await Api.deleteOtherFile(this.deleteModal.filepath);
            this.deleteModal = null;
            await this.loadLibrary();
            this.loadJobs({ force: true });
            this.showToast(`Deleted ${name}.`, "success");
          } else {
            const targetPath = this.deleteModal.path;
            const res = await Api.deleteFolder(targetPath, this.deleteModal.recursive);
            this.deleteModal = null;
            if (
              this.currentDir === targetPath ||
              this.currentDir.startsWith(`${targetPath}/`)
            ) {
              const idx = targetPath.lastIndexOf("/");
              this.currentDir = idx <= 0 ? C.FOLDER_TREE.ROOT_PATH : targetPath.slice(0, idx);
              this._syncUrlHash(true);
            }
            await this.loadLibrary();
            this.loadDashboard();
            this.loadJobs({ force: true });
            this.showToast(
              `Deleted folder ${targetPath}${res.affected_files > 0 ? ` (${res.affected_files} files removed)` : ""}.`,
              "success"
            );
          }
        } catch (err) {
          this.deleteModal.error = err.message || "Delete failed.";
        } finally {
          if (this.deleteModal) {
            this.deleteModal.submitting = false;
          }
        }
      },

      async rescanEditorFile() {
        if (!this.editorFile || this.editorRescanning || this.isEditorFileBusy) return;
        this.editorRescanning = true;
        this.editorConflictMessage = null;
        try {
          const updated = await Api.rescanFile(this.editorFile.id);
          this._cleanupEditorAttachmentPreviews();
          this._resetCliPreview();
          this.editorFile = updated;
          this.editor = Ed.createEditorState(updated, this.userSettings);
          this.loadDashboard();
          this.showToast(`Re-scanned ${updated.filename}.`, "success");
        } catch (err) {
          if (err.status === C.UNITS.HTTP_NOT_FOUND) {
            this.showToast("File was removed from disk.", "info");
            this.backToLibrary();
          } else {
            this.showToast(err.message || "Failed to re-scan file.", "error");
          }
        } finally {
          this.editorRescanning = false;
        }
      },

      clearContainerTitle() {
        if (!this.editor) return;
        this.editor.containerTitle = "";
      },

      moveEditorTrack(index, delta) {
        if (!this.editor) return;
        this.editor.tracks = Ed.moveTrack(this.editor.tracks, index, delta);
      },

      moveEditorTrackItem(orderKey, delta) {
        if (!this.editor || !orderKey) return;
        Ed.moveOrderedTrack(this.editor, orderKey, delta);
      },

      toggleTrackEnabled(track) {
        track.enabled = !track.enabled;
        if (!this.editorAllVideoUnchecked && this.editor) {
          this.editor.confirmNoVideo = false;
        }
      },

      sanitizeTrackMetadata(track) {
        if (!track || !track.enabled) return;
        track.track_name = this.formatTrackBadgeForUser(track);
      },

      get allTracksSanitized() {
        if (!this.editor || !Array.isArray(this.editor.tracks)) return true;
        const activeTracks = this.editor.tracks.filter((t) => t && t.enabled);
        const sourceDone =
          activeTracks.length > 0 &&
          activeTracks.every((t) => t.track_name === this.formatTrackBadgeForUser(t));
        const addedDone =
          !this.editor.audioFix ||
          !this.editor.audioFix.enabled ||
          this.editor.audioFix.trackTitle === this.defaultAddedAudioTitle();
        return sourceDone && addedDone;
      },

      sanitizeAllTracksMetadata() {
        if (!this.editor || !Array.isArray(this.editor.tracks)) return;
        this.editor.tracks.forEach((track) => {
          if (track && track.enabled) {
            track.track_name = this.formatTrackBadgeForUser(track);
          }
        });
        if (this.editor.audioFix && this.editor.audioFix.enabled) {
          this.sanitizeAddedAudioMetadata();
        }
      },

      async submitEditorJob(bypassDeleteConfirm = false) {
        if (!this.editor || !this.editorFile || this.editorSubmitting || this.isEditorFileBusy) return;
        this.editorConflictMessage = null;

        if (!this.editorHasChanges) {
          this.showToast("No changes selected to process.", "info");
          return;
        }

        if (this.editorKeptTrackCount === 0) {
          this.showToast("Select at least one track to keep before processing.", "error");
          return;
        }

        if (this.editorAllVideoUnchecked && !this.editor.confirmNoVideo) {
          this.showToast(
            "Warning: No video track selected. Confirm the warning checkbox to proceed.",
            "error"
          );
          return;
        }

        if (this.editorOutputPreview.isSaveAsInvalid) {
          this.showToast(
            this.editorOutputPreview.validationError ||
            "Choose a valid Save As destination path.",
            "error"
          );
          return;
        }

        if (
          this.editor.outputMode === C.EDITOR.OUTPUT_SAVE_AS &&
          this.editor.saveAs &&
          this.editor.saveAs.deleteOriginal &&
          !bypassDeleteConfirm &&
          this.shouldConfirmDeleteFile
        ) {
          this.deleteModal = {
            kind: "save_as_delete_original",
            names: [this.editorFile.filename],
            targetPath: this.editorOutputPreview.targetDisplayPath,
            submitting: false,
            error: null,
          };
          return;
        }

        this.editorSubmitting = true;
        try {
          const payload = Ed.buildJobRequestPayload(this.editor, this.editorFile);
          await Api.createJob(payload);
          this.showToast(`Queued ${this.editorFile.filename}.`, "success");
          this.loadJobs({ force: true });
          this.backToParentFolder();
          this.openJobsDrawer();
        } catch (err) {
          if (err.status === C.UNITS.HTTP_CONFLICT) {
            this.editorConflictMessage =
              err.message || "A job is already queued or running for this file.";
            this.showToast("Job already queued or running for this file.", "info");
            this.loadJobs();
          } else {
            this.showToast(err.message || "Failed to submit job.", "error");
          }
        } finally {
          this.editorSubmitting = false;
        }
      },

      // Job cancel & warnings helpers
      isCancellingJob(jobId) {
        return Boolean(this.cancellingJobIds[jobId]);
      },

      _resolveJobSummaryForCancel(jobId) {
        const activeMatch = this.activeJobsList.find(
          (item) => item && (item.job_id === jobId || item.id === jobId)
        );
        if (activeMatch) {
          const fp = activeMatch.filepath || "";
          return {
            jobId,
            filepath: fp,
            filename: Fmt.basenameOf(fp) || jobId,
            isRunning: true,
          };
        }
        const queued = (this.jobsState.queued || []).find((j) => j.id === jobId);
        const fp = (queued && queued.filepath) || "";
        return {
          jobId,
          filepath: fp,
          filename: Fmt.basenameOf(fp) || jobId,
          isRunning: false,
        };
      },

      closeCancelJobModal() {
        if (this.cancelJobModal && this.cancelJobModal.submitting) return;
        this.cancelJobModal = null;
      },

      async confirmCancelJobModal() {
        if (!this.cancelJobModal || this.cancelJobModal.submitting) return;
        const { jobId, dontAskAgain } = this.cancelJobModal;
        this.cancelJobModal.submitting = true;
        if (dontAskAgain) {
          this.userSettings = {
            ...this.userSettings,
            confirm_cancel_job: false,
          };
          this.updateUserSettings({ confirm_cancel_job: false });
        }
        try {
          await this._executeCancelJob(jobId);
        } finally {
          this.cancelJobModal = null;
        }
      },

      async cancelJobById(jobId, options = {}) {
        if (!jobId || this.isCancellingJob(jobId)) return;
        const shouldConfirm =
          !options.skipConfirm &&
          (!this.userSettings || this.userSettings.confirm_cancel_job !== false);
        if (shouldConfirm) {
          const info = this._resolveJobSummaryForCancel(jobId);
          this.cancelJobModal = {
            ...info,
            dontAskAgain: false,
            submitting: false,
          };
          return;
        }
        await this._executeCancelJob(jobId);
      },

      async _executeCancelJob(jobId) {
        if (!jobId || this.isCancellingJob(jobId)) return;
        this.cancellingJobIds = { ...this.cancellingJobIds, [jobId]: true };
        try {
          await Api.cancelJob(jobId);
          this.showToast("Cancellation requested.", "info");
          await this.loadJobs({ force: true });
          this.loadDashboard();
        } catch (err) {
          this.showToast(err.message || "Failed to cancel job.", "error");
        } finally {
          const next = { ...this.cancellingJobIds };
          delete next[jobId];
          this.cancellingJobIds = next;
        }
      },

      toggleHistoryWarnings(jobId) {
        this.expandedHistoryWarnings = {
          ...this.expandedHistoryWarnings,
          [jobId]: !this.expandedHistoryWarnings[jobId],
        };
      },

      isDeletingHistory(jobId) {
        return Boolean(this.deletingHistoryIds[jobId]);
      },

      async deleteHistoryItem(jobId) {
        if (!jobId || this.isDeletingHistory(jobId)) return;
        this.deletingHistoryIds = { ...this.deletingHistoryIds, [jobId]: true };
        try {
          await Api.deleteJobHistoryItem(jobId);
          this.confirmClearHistory = false;
          await this.loadJobs({ force: true });
          this.loadDashboard();
        } catch (err) {
          this.showToast(err.message || "Failed to remove history item.", "error");
        } finally {
          const next = { ...this.deletingHistoryIds };
          delete next[jobId];
          this.deletingHistoryIds = next;
        }
      },

      async clearAllHistory() {
        if (this.clearingHistory) return;
        this.clearingHistory = true;
        try {
          const res = await Api.clearJobHistory();
          this.confirmClearHistory = false;
          this.expandedHistoryWarnings = {};
          await this.loadJobs({ force: true });
          this.loadDashboard();
          const count = Number((res && res.deleted) || 0);
          this.showToast(
            count > 0
              ? `Cleared ${count} ${count === 1 ? "job" : "jobs"} from history.`
              : "Job history is already empty.",
            "info"
          );
        } catch (err) {
          this.showToast(err.message || "Failed to clear job history.", "error");
        } finally {
          this.clearingHistory = false;
        }
      },

      // Library filter, search, sort & pagination actions
      toggleWorkflowChip(filterKey) {
        if (filterKey === C.FILTERS.ALL) {
          if (
            !this.needsConversion &&
            !this.noDolby &&
            !this.hasMetadata &&
            !this.audioType &&
            !this.audioCodec &&
            !this.videoCodec &&
            !this.resolution &&
            !this.dynamicRange &&
            !this.audioChannels &&
            !this.audioLanguage &&
            !this.noSubtitles
          ) {
            return;
          }
          this.needsConversion = false;
          this.noDolby = false;
          this.hasMetadata = false;
          this.audioType = "";
          this.audioCodec = "";
          this.videoCodec = "";
          this.resolution = "";
          this.dynamicRange = "";
          this.audioChannels = "";
          this.audioLanguage = "";
          this.noSubtitles = false;
        } else if (filterKey === C.FILTERS.NEEDS_CONVERSION) {
          this.needsConversion = !this.needsConversion;
          this.noDolby = false;
        } else if (filterKey === C.FILTERS.NO_DOLBY) {
          this.noDolby = !this.noDolby;
        } else if (filterKey === C.FILTERS.HAS_METADATA) {
          this.hasMetadata = !this.hasMetadata;
        }
        this._clearLibraryReturnOrigin();
        this.page = C.PAGINATION.DEFAULT_PAGE;
        this._syncUrlHash(true);
        this.loadLibrary();
      },

      toggleAudioType(soundType) {
        this._clearLibraryReturnOrigin();
        this.audioType = this.audioType === soundType ? "" : soundType;
        this.page = C.PAGINATION.DEFAULT_PAGE;
        this._syncUrlHash(true);
        this.loadLibrary();
      },

      onSearchInput() {
        if (this._searchTimer !== null) {
          clearTimeout(this._searchTimer);
        }
        this._searchTimer = setTimeout(() => {
          this._searchTimer = null;
          this._clearLibraryReturnOrigin();
          this.page = C.PAGINATION.DEFAULT_PAGE;
          this._syncUrlHash(true);
          this.loadLibrary();
        }, C.TIMINGS_MS.SEARCH_DEBOUNCE);
      },

      clearSearch() {
        if (this._searchTimer !== null) {
          clearTimeout(this._searchTimer);
          this._searchTimer = null;
        }
        this._clearLibraryReturnOrigin();
        this.searchQuery = "";
        this.appliedSearchQuery = "";
        this.page = C.PAGINATION.DEFAULT_PAGE;
        this._syncUrlHash(true);
        this.loadLibrary({ clearStale: true });
      },

      toggleSort(field) {
        if (this.sortField === field) {
          this.sortOrder =
            this.sortOrder === C.SORT_ORDERS.ASC
              ? C.SORT_ORDERS.DESC
              : C.SORT_ORDERS.ASC;
        } else {
          this.sortField = field;
          this.sortOrder = C.SORT_ORDERS.ASC;
        }
        this._clearLibraryReturnOrigin();
        this.page = C.PAGINATION.DEFAULT_PAGE;
        this._syncUrlHash(true);
        this.loadLibrary();
      },

      goToPage(nextPage) {
        if (
          nextPage < C.PAGINATION.DEFAULT_PAGE ||
          (this.totalPages > 0 && nextPage > this.totalPages)
        ) {
          return;
        }
        this._clearLibraryReturnOrigin();
        this.page = nextPage;
        this._syncUrlHash(true);
        this.loadLibrary();
        if (this.$refs?.libraryScrollContainer) {
          this.$refs.libraryScrollContainer.scrollTo({ top: 0, behavior: "smooth" });
        } else {
          window.scrollTo({ top: 0, behavior: "smooth" });
        }
      },

      // Scan & per-row rescan actions
      async triggerScan(full = false) {
        this.scanMenuOpen = false;
        if (this.scanTriggering || this.isScanRunning) {
          this.showToast("A library scan is already running.", "info");
          return;
        }
        this.scanTriggering = true;
        try {
          const initial = await Api.triggerScan(full);
          this._lastScanStatus = initial.status || C.STATUSES.RUNNING;
          this.scanProgress = { ...this.scanProgress, ...initial };
          this._connectStreams();
          this.showToast(
            full ? "Started full library re-scan." : "Started incremental scan.",
            "info"
          );
        } catch (err) {
          if (err.status === C.UNITS.HTTP_CONFLICT) {
            this.showToast("A library scan is already in progress.", "info");
          } else {
            this.showToast(err.message || "Failed to start scan.", "error");
          }
        } finally {
          this.scanTriggering = false;
        }
      },

      isRescanning(fileId) {
        return Boolean(this.rescanningIds[fileId]);
      },

      async rescanSingleFile(file) {
        if (!file || this.isRescanning(file.id) || this.isFileBusy(file)) return;
        this.rescanningIds = { ...this.rescanningIds, [file.id]: true };
        try {
          const updated = await Api.rescanFile(file.id);
          this.files = this.files.map((item) =>
            item.id === file.id ? { ...item, ...updated } : item
          );
          this.loadDashboard();
          this.showToast(`Re-scanned ${file.filename}.`, "success");
        } catch (err) {
          if (err.status === C.UNITS.HTTP_NOT_FOUND) {
            this.files = this.files.filter((item) => item.id !== file.id);
            this.totalFiles = Math.max(0, this.totalFiles - 1);
            this.loadDashboard();
            this.showToast(`${file.filename} was removed from disk.`, "info");
          } else {
            this.showToast(
              err.message || `Failed to re-scan ${file.filename}.`,
              "error"
            );
          }
        } finally {
          const next = { ...this.rescanningIds };
          delete next[file.id];
          this.rescanningIds = next;
        }
      },

      // Floating toast stack helpers
      showToast(message, type = C.TOAST.TYPE_INFO) {
        const result = TS.pushToast(this.toasts, message, type, ++this._toastSeq);
        if (!result.toast) return;
        (result.removed || []).forEach((old) => this._clearToastTimer(old.id));
        this.toasts = result.stack;
        const id = result.toast.id;
        this._toastTimers[id] = setTimeout(
          () => this.dismissToast(id),
          result.toast.durationMs
        );
      },

      dismissToast(id) {
        this._clearToastTimer(id);
        this.toasts = TS.dismissToast(this.toasts, id);
      },

      _clearToastTimer(id) {
        if (this._toastTimers[id] !== undefined) {
          clearTimeout(this._toastTimers[id]);
          delete this._toastTimers[id];
        }
      },

      // -----------------------------------------------------------------------
      // Phase 18: Rule-Based Batch Studio & Reusable Templates
      // -----------------------------------------------------------------------

      formatBatchPlanBadge(item) {
        return Batch.formatPlanStageBadge(item);
      },

      get batchSelectedEnqueueIds() {
        if (!this.batchModal || !this.batchModal.preview) return [];
        const excluded = this.batchModal.excludedFileIds || {};
        return (this.batchModal.preview.items || [])
          .filter(
            (item) =>
              item.action === C.BATCH.ACTION_ENQUEUE && !excluded[item.file_id]
          )
          .map((item) => item.file_id);
      },

      get batchActiveTemplate() {
        if (!this.batchModal || !this.batchModal.selectedTemplateId) return null;
        return (
          (this.batchTemplates || []).find(
            (t) => t.id === this.batchModal.selectedTemplateId
          ) || null
        );
      },

      get isBatchTemplateDirty() {
        const active = this.batchActiveTemplate;
        if (!active || !this.batchModal || !this.batchModal.templateBaselineRuleJson) {
          return false;
        }
        return (
          Batch.serializeBatchRule(this.batchModal.rule, this.userSettings) !==
          this.batchModal.templateBaselineRuleJson
        );
      },

      get batchAudioApplyToOptions() {
        const codec =
          this.batchModal &&
          this.batchModal.rule &&
          this.batchModal.rule.audio
            ? this.batchModal.rule.audio.target_codec
            : C.EDITOR.CODEC_EAC3;
        return Batch.getAudioApplyToOptions(codec);
      },

      get batchAudioBitrateOptions() {
        const codec =
          this.batchModal &&
          this.batchModal.rule &&
          this.batchModal.rule.audio
            ? this.batchModal.rule.audio.target_codec
            : C.EDITOR.CODEC_EAC3;
        return Batch.getBitrateOptionsForCodec(codec);
      },

      onBatchTargetCodecChange() {
        if (!this.batchModal || !this.batchModal.rule || !this.batchModal.rule.audio) return;
        const audioRule = this.batchModal.rule.audio;
        const nextBitrate = Ed.resolveQualityBitrate(
          audioRule.target_codec,
          audioRule.target_channels || C.EDITOR.MAX_DOLBY_CHANNELS,
          this.effectiveAudioQuality
        );
        audioRule.bitrate = nextBitrate;
        Batch.normalizeAudioRuleForTargetCodec(audioRule, this.userSettings);
        this.onBatchRuleChange(C.BATCH.OVERRIDE_AUDIO_CONVERT);
      },

      onBatchMatchConditionChange() {
        if (!this.batchModal || !this.batchModal.rule || !this.batchModal.rule.audio) return;
        Batch.normalizeAudioRuleForTargetCodec(
          this.batchModal.rule.audio,
          this.userSettings
        );
        this.onBatchRuleChange(C.BATCH.OVERRIDE_AUDIO_CONVERT);
      },

      selectBatchTab(tabId, el) {
        if (!this.batchModal) return;
        if (!C.BATCH.TAB_IDS.includes(tabId)) return;
        this.batchModal.activeTab = tabId;
        if (el && typeof el.scrollIntoView === "function") {
          el.scrollIntoView(C.BATCH.TAB_SCROLL_OPTIONS);
        }
      },

      get batchAudioTabSummary() {
        return this.batchModal ? Batch.formatAudioTabSummary(this.batchModal.rule) : "";
      },

      get batchMetadataTabSummary() {
        return this.batchModal ? Batch.formatMetadataTabSummary(this.batchModal.rule) : "";
      },

      get batchOutputTabSummary() {
        return this.batchModal ? Batch.formatOutputTabSummary(this.batchModal.rule) : "";
      },

      get batchHasCollisions() {
        return Boolean(
          this.batchModal &&
            this.batchModal.preview &&
            Number(this.batchModal.preview.collision_count || 0) > 0
        );
      },

      async openBatchDestinationFolderPicker() {
        if (!this.batchModal || !this.batchModal.rule) return;
        const initialPath =
          this.batchModal.rule.destination_folder ||
          this.batchModal.folder ||
          (this.isDirView ? this.currentDir : C.FOLDER_TREE.ROOT_PATH);
        await this._openFolderPickerWithConfig({
          purpose: "batch_save_as",
          initialPath,
          title: "Choose Batch Destination Folder",
          confirmLabel: "Select Folder",
        });
      },

      async openSplitDestinationFolderPicker() {
        if (!this.splitModal) return;
        await this._openFolderPickerWithConfig({
          purpose: "split_dest",
          initialPath: this.splitModal.destinationFolder || C.FOLDER_TREE.ROOT_PATH,
          title: "Choose Split Output Folder",
          confirmLabel: "Select Folder",
        });
      },

      async openJoinDestinationFolderPicker() {
        if (!this.joinModal) return;
        await this._openFolderPickerWithConfig({
          purpose: "join_dest",
          initialPath: this.joinModal.destinationFolder || C.FOLDER_TREE.ROOT_PATH,
          title: "Choose Join Output Folder",
          confirmLabel: "Select Folder",
        });
      },

      onBatchOutputModeChange() {
        if (!this.batchModal || !this.batchModal.rule) return;
        if (
          this.batchModal.rule.output_mode === C.EDITOR.OUTPUT_SAVE_AS &&
          !this.batchModal.rule.destination_folder
        ) {
          this.batchModal.rule.destination_folder =
            this.batchModal.folder ||
            (this.isDirView ? this.currentDir : C.FOLDER_TREE.ROOT_PATH);
        }
        this.onBatchRuleChange();
      },

      insertBatchRenameToken(token) {
        if (!this.batchModal || !this.batchModal.rule || !this.batchModal.rule.rename) return;
        this.batchModal.rule.rename.enabled = true;
        const current = String(this.batchModal.rule.rename.pattern || "");
        this.batchModal.rule.rename.pattern = `${current}${token}`;
        this.onBatchRuleChange(C.BATCH.OVERRIDE_OUTPUT_FILENAME);
      },

      startInlineBatchRename(item) {
        if (!this.batchModal || !item) return;
        this.batchModal.editingRenameFileId = item.file_id;
        this.batchModal.editingRenameDraft = item.output_filename || item.filename || "";
      },

      cancelInlineBatchRename() {
        if (!this.batchModal) return;
        this.batchModal.editingRenameFileId = null;
        this.batchModal.editingRenameDraft = "";
      },

      commitInlineBatchRename(fileId) {
        if (!this.batchModal) return;
        const draft = String(this.batchModal.editingRenameDraft || "").trim();
        this.batchModal.editingRenameFileId = null;
        this.batchModal.editingRenameDraft = "";
        this.batchModal.fileOverrides = Batch.setFileOutputFilenameOverride(
          this.batchModal.fileOverrides,
          fileId,
          draft
        );
        if (this._batchPreviewTimer) {
          clearTimeout(this._batchPreviewTimer);
          this._batchPreviewTimer = null;
        }
        this.refreshBatchPreview();
      },

      clearInlineBatchRename(fileId) {
        if (!this.batchModal) return;
        this.batchModal.fileOverrides = Batch.setFileOutputFilenameOverride(
          this.batchModal.fileOverrides,
          fileId,
          ""
        );
        this.refreshBatchPreview();
      },

      get batchRetagLanguageOptions() {
        const detected =
          this.batchModal &&
          this.batchModal.preview &&
          this.batchModal.preview.inventory &&
          Array.isArray(this.batchModal.preview.inventory.detected_audio_languages)
            ? this.batchModal.preview.inventory.detected_audio_languages
            : [];
        const current =
          this.batchModal &&
          this.batchModal.rule &&
          this.batchModal.rule.track_filter
            ? this.batchModal.rule.track_filter.retag_und_target_language
            : C.EDITOR.DEFAULT_LANGUAGE;
        return Batch.buildRetagLanguageOptions(detected, current);
      },

      batchChipsForCategory(item, category) {
        return Batch.getChipsByCategory(item, category);
      },

      batchVisibleChips(item, category) {
        const all = Batch.getChipsByCategory(item, category);
        const key = `${item.file_id}:${category}`;
        const expanded = Boolean(
          this.batchModal &&
            this.batchModal.expandedChipGroups &&
            this.batchModal.expandedChipGroups[key]
        );
        if (expanded || all.length <= C.BATCH.MAX_VISIBLE_CHIPS_PER_GROUP) {
          return all;
        }
        return all.slice(0, C.BATCH.MAX_VISIBLE_CHIPS_PER_GROUP);
      },

      batchHiddenChipCount(item, category) {
        const all = Batch.getChipsByCategory(item, category);
        const key = `${item.file_id}:${category}`;
        const expanded = Boolean(
          this.batchModal &&
            this.batchModal.expandedChipGroups &&
            this.batchModal.expandedChipGroups[key]
        );
        if (expanded || all.length <= C.BATCH.MAX_VISIBLE_CHIPS_PER_GROUP) {
          return 0;
        }
        return all.length - C.BATCH.MAX_VISIBLE_CHIPS_PER_GROUP;
      },

      isBatchChipGroupExpanded(fileId, category) {
        const key = `${fileId}:${category}`;
        return Boolean(
          this.batchModal &&
            this.batchModal.expandedChipGroups &&
            this.batchModal.expandedChipGroups[key]
        );
      },

      toggleBatchChipGroupExpanded(fileId, category) {
        if (!this.batchModal) return;
        const key = `${fileId}:${category}`;
        const map = { ...(this.batchModal.expandedChipGroups || {}) };
        if (map[key]) {
          delete map[key];
        } else {
          map[key] = true;
        }
        this.batchModal.expandedChipGroups = map;
      },

      toggleBatchFileChip(fileId, chip) {
        if (!this.batchModal || !chip || chip.disabled) return;
        this.batchModal.fileOverrides = Batch.toggleFileChipOverride(
          this.batchModal.fileOverrides,
          fileId,
          chip
        );
        if (this._batchPreviewTimer) {
          clearTimeout(this._batchPreviewTimer);
          this._batchPreviewTimer = null;
        }
        this.refreshBatchPreview();
      },

      resetBatchFileOverrides(fileId) {
        if (!this.batchModal) return;
        this.batchModal.fileOverrides = Batch.resetFileOverrides(
          this.batchModal.fileOverrides,
          fileId
        );
        if (this._batchPreviewTimer) {
          clearTimeout(this._batchPreviewTimer);
          this._batchPreviewTimer = null;
        }
        this.refreshBatchPreview();
      },

      isBatchFileIncluded(item) {
        if (!item || item.action !== C.BATCH.ACTION_ENQUEUE) return false;
        if (!this.batchModal || !this.batchModal.excludedFileIds) return true;
        return !this.batchModal.excludedFileIds[item.file_id];
      },

      toggleBatchFileIncluded(fileId) {
        if (!this.batchModal) return;
        const map = { ...(this.batchModal.excludedFileIds || {}) };
        if (map[fileId]) {
          delete map[fileId];
        } else {
          map[fileId] = true;
        }
        this.batchModal.excludedFileIds = map;
      },

      async loadBatchTemplates() {
        try {
          const res = await Api.listTemplates();
          this.batchTemplates = Array.isArray(res && res.templates)
            ? res.templates
            : [];
        } catch (_err) {
          // Keep existing templates list on transient failure
        }
      },

      async openBatchModalForSelection() {
        const ids = Array.isArray(this.selectedFileIds)
          ? [...this.selectedFileIds]
          : [];
        if (ids.length === 0) return;
        await this._openBatchModal({
          scopeMode: "files",
          fileIds: ids,
          folder: null,
          includeSubfolders: false,
        });
      },

      async openBatchModalForFolder(folderPath) {
        const normalized = FT.normalizeFolderPath(folderPath || this.currentDir);
        await this._openBatchModal({
          scopeMode: "folder",
          fileIds: null,
          folder: normalized,
          includeSubfolders: true,
        });
      },

      async _openBatchModal({ scopeMode, fileIds, folder, includeSubfolders }) {
        this.closeContextMenu();
        this.folderBarMenuOpen = false;
        const defaultRule = Batch.createDefaultBatchRule(this.userSettings);
        if (defaultRule.output_mode === C.EDITOR.OUTPUT_SAVE_AS && !defaultRule.destination_folder) {
          defaultRule.destination_folder =
            folder || (this.isDirView ? this.currentDir : C.FOLDER_TREE.ROOT_PATH);
        }
        this.batchModal = {
          scopeMode,
          fileIds,
          folder,
          includeSubfolders: Boolean(includeSubfolders),
          activeTab: C.BATCH.TAB_AUDIO,
          selectedTemplateId: "",
          templateBaselineRuleJson: "",
          updateTemplateOnQueue: true,
          userTouchedRetagLang: false,
          retagLangAutoInitialized: false,
          editingRenameFileId: null,
          editingRenameDraft: "",
          rule: defaultRule,
          fileOverrides: {},
          expandedChipGroups: {},
          preview: null,
          previewLoading: true,
          submitting: false,
          error: null,
          excludedFileIds: {},
          saveTemplateOpen: false,
          saveTemplateName: "",
          saveTemplateDescription: "",
          saveTemplateBusy: false,
          saveTemplateError: null,
        };
        this._scheduleMobileNavSync();
        await Promise.all([
          this.loadBatchTemplates(),
          this.refreshBatchPreview(),
        ]);
      },

      closeBatchModal() {
        if (this._batchPreviewTimer) {
          clearTimeout(this._batchPreviewTimer);
          this._batchPreviewTimer = null;
        }
        this.batchModal = null;
        this._scheduleMobileNavSync();
      },

      applyBatchTemplate(templateId) {
        if (!this.batchModal) return;
        const cleanId = String(templateId || "");
        this.batchModal.selectedTemplateId = cleanId;
        this.batchModal.updateTemplateOnQueue = true;
        if (!cleanId) {
          this.batchModal.templateBaselineRuleJson = "";
          return;
        }
        const found = (this.batchTemplates || []).find(
          (t) => t.id === cleanId
        );
        if (!found) {
          this.batchModal.templateBaselineRuleJson = "";
          return;
        }
        const cloned = Batch.cloneBatchRule(found.rule, this.userSettings);
        this.batchModal.rule = cloned;
        this.batchModal.templateBaselineRuleJson = Batch.serializeBatchRule(
          cloned,
          this.userSettings
        );
        this.batchModal.userTouchedRetagLang = true;
        this.batchModal.fileOverrides = {};
        this.scheduleBatchPreview();
      },

      onBatchRuleChange(changedOverrideKey = null, trackCategory = null) {
        if (!this.batchModal) return;
        if (changedOverrideKey) {
          const items =
            this.batchModal.preview && Array.isArray(this.batchModal.preview.items)
              ? this.batchModal.preview.items
              : [];
          this.batchModal.fileOverrides = Batch.clearOverrideFieldForAllFiles(
            this.batchModal.fileOverrides,
            changedOverrideKey,
            items,
            trackCategory
          );
        }
        this.scheduleBatchPreview();
      },

      onBatchRetagLanguageChange() {
        if (!this.batchModal) return;
        this.batchModal.userTouchedRetagLang = true;
        this.onBatchRuleChange(C.BATCH.OVERRIDE_RETAG_UND);
      },

      scheduleBatchPreview() {
        if (!this.batchModal) return;
        if (this._batchPreviewTimer) {
          clearTimeout(this._batchPreviewTimer);
        }
        this.batchModal.previewLoading = true;
        this._batchPreviewTimer = setTimeout(() => {
          this._batchPreviewTimer = null;
          this.refreshBatchPreview();
        }, C.BATCH.PREVIEW_DEBOUNCE_MS);
      },

      async refreshBatchPreview() {
        if (!this.batchModal) return;
        const seq = ++this._batchPreviewSeq;
        this.batchModal.previewLoading = true;
        this.batchModal.error = null;

        const payload =
          this.batchModal.scopeMode === "folder"
            ? {
                folder: this.batchModal.folder,
                include_subfolders: Boolean(this.batchModal.includeSubfolders),
                rule: this.batchModal.rule,
                file_overrides: this.batchModal.fileOverrides || {},
              }
            : {
                file_ids: this.batchModal.fileIds,
                rule: this.batchModal.rule,
                file_overrides: this.batchModal.fileOverrides || {},
              };

        let shouldFollowUpForRetagLang = false;
        try {
          const preview = await Api.previewBatchJobs(payload);
          if (!this.batchModal || seq !== this._batchPreviewSeq) return;
          this.batchModal.preview = preview;

          // Auto-select majority detected audio language (or 'und' if none tagged) on first load
          if (
            !this.batchModal.retagLangAutoInitialized &&
            !this.batchModal.userTouchedRetagLang &&
            !this.batchModal.selectedTemplateId &&
            preview &&
            preview.inventory
          ) {
            this.batchModal.retagLangAutoInitialized = true;
            const detectedMajority =
              preview.inventory.detected_majority_audio_language ||
              C.EDITOR.DEFAULT_LANGUAGE;
            const prevLang =
              this.batchModal.rule.track_filter.retag_und_target_language;
            if (detectedMajority !== prevLang) {
              this.batchModal.rule.track_filter.retag_und_target_language =
                detectedMajority;
              if (preview.inventory.untagged_audio_count > 0) {
                shouldFollowUpForRetagLang = true;
              }
            }
          }
        } catch (err) {
          if (!this.batchModal || seq !== this._batchPreviewSeq) return;
          this.batchModal.error =
            err.message || "Failed to generate dry-run preview.";
        } finally {
          if (this.batchModal && seq === this._batchPreviewSeq && !shouldFollowUpForRetagLang) {
            this.batchModal.previewLoading = false;
          }
        }

        if (shouldFollowUpForRetagLang && this.batchModal && seq === this._batchPreviewSeq) {
          await this.refreshBatchPreview();
        }
      },

      async submitSaveBatchTemplate() {
        if (!this.batchModal || this.batchModal.saveTemplateBusy) return;
        const name = String(this.batchModal.saveTemplateName || "").trim();
        const description = String(
          this.batchModal.saveTemplateDescription || ""
        ).trim();
        if (!name) {
          this.batchModal.saveTemplateError = "Enter a template name.";
          return;
        }
        this.batchModal.saveTemplateBusy = true;
        this.batchModal.saveTemplateError = null;
        try {
          const created = await Api.createTemplate({
            name,
            description,
            rule: this.batchModal.rule,
          });
          await this.loadBatchTemplates();
          if (this.batchModal) {
            this.batchModal.selectedTemplateId = created.id;
            this.batchModal.templateBaselineRuleJson = Batch.serializeBatchRule(
              created.rule,
              this.userSettings
            );
            this.batchModal.updateTemplateOnQueue = true;
            this.batchModal.saveTemplateOpen = false;
            this.batchModal.saveTemplateName = "";
            this.batchModal.saveTemplateDescription = "";
          }
          this.showToast(`Saved template "${created.name}".`, "success");
        } catch (err) {
          if (this.batchModal) {
            this.batchModal.saveTemplateError =
              err.message || "Failed to save template.";
          }
        } finally {
          if (this.batchModal) {
            this.batchModal.saveTemplateBusy = false;
          }
        }
      },

      async deleteActiveCustomTemplate() {
        const active = this.batchActiveTemplate;
        if (!active || !active.template_id) return;
        try {
          await Api.deleteTemplate(active.template_id);
          await this.loadBatchTemplates();
          if (this.batchModal) {
            this.batchModal.selectedTemplateId = "";
            this.batchModal.templateBaselineRuleJson = "";
            this.batchModal.updateTemplateOnQueue = true;
          }
          this.showToast(`Deleted template "${active.name}".`, "info");
        } catch (err) {
          this.showToast(err.message || "Failed to delete template.", "error");
        }
      },

      async submitBatchEnqueue() {
        if (!this.batchModal || this.batchModal.submitting || this.batchHasCollisions) return;
        const targetIds = this.batchSelectedEnqueueIds;
        if (targetIds.length === 0) return;

        this.batchModal.submitting = true;
        this.batchModal.error = null;
        let updatedTemplateName = null;
        try {
          const active = this.batchActiveTemplate;
          if (
            active &&
            active.template_id &&
            this.isBatchTemplateDirty &&
            this.batchModal.updateTemplateOnQueue
          ) {
            await Api.updateTemplate(active.template_id, {
              name: active.name,
              description: active.description || "",
              rule: this.batchModal.rule,
            });
            updatedTemplateName = active.name;
          }

          const previewItems =
            this.batchModal.preview && Array.isArray(this.batchModal.preview.items)
              ? this.batchModal.preview.items
              : [];
          const includedSet = new Set(targetIds);
          const allScopeIds =
            previewItems.length > 0
              ? previewItems.map((item) => item.file_id)
              : targetIds;
          const excludedIds = allScopeIds.filter((id) => !includedSet.has(id));

          const enqueuePayload = {
            file_ids: allScopeIds,
            rule: this.batchModal.rule,
            file_overrides: this.batchModal.fileOverrides || {},
          };
          if (excludedIds.length > 0) {
            enqueuePayload.excluded_file_ids = excludedIds;
          }
          const res = await Api.enqueueBatchJobs(enqueuePayload);
          if (updatedTemplateName) {
            await this.loadBatchTemplates();
          }
          this.closeBatchModal();
          this.clearSelection();
          this.loadJobs({ force: true });
          this.loadLibrary({ preserveSelection: false });
          this.loadDashboard();
          this.openJobsDrawer();
          const tplNote = updatedTemplateName
            ? `Updated "${updatedTemplateName}" & queued `
            : "Queued ";
          this.showToast(
            `${tplNote}${res.enqueued_count} batch ${res.enqueued_count === 1 ? "job" : "jobs"}${res.skipped_count > 0 ? ` (${res.skipped_count} skipped)` : ""}.`,
            "success"
          );
        } catch (err) {
          if (this.batchModal) {
            this.batchModal.error =
              err.message || "Failed to queue batch jobs.";
          }
        } finally {
          if (this.batchModal) {
            this.batchModal.submitting = false;
          }
        }
      },
    };
  };
})(window);
