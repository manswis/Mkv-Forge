/* Accessible modal focus trap manager with injectable DOM hooks for offline tests. */

(function attachFocusManager(global) {
  const DIALOG_SELECTOR =
    '[role="dialog"][aria-modal="true"], [role="alertdialog"][aria-modal="true"]';
  const FOCUSABLE_SELECTOR = [
    "a[href]",
    "area[href]",
    "input:not([disabled])",
    "select:not([disabled])",
    "textarea:not([disabled])",
    "button:not([disabled])",
    "iframe",
    "object",
    "embed",
    '[contenteditable="true"]',
    "[tabindex]",
  ].join(", ");
  const MUTATION_ATTRIBUTES = [
    "style",
    "class",
    "hidden",
    "aria-hidden",
    "role",
    "aria-modal",
    "tabindex",
    "inert",
  ];
  const NATIVE_FOCUSABLE_TAGS = [
    "BUTTON",
    "INPUT",
    "SELECT",
    "TEXTAREA",
    "IFRAME",
    "OBJECT",
    "EMBED",
    "SUMMARY",
  ];

  function _tagName(el) {
    return String((el && el.tagName) || "").toUpperCase();
  }

  function _getAttr(el, name) {
    if (!el || typeof el.getAttribute !== "function") return null;
    try {
      return el.getAttribute(name);
    } catch (_err) {
      return null;
    }
  }

  function _hasAttr(el, name) {
    if (!el) return false;
    if (typeof el.hasAttribute === "function") {
      try {
        return Boolean(el.hasAttribute(name));
      } catch (_err) {
        return false;
      }
    }
    return _getAttr(el, name) !== null;
  }

  function _isElementNode(node) {
    return Boolean(node && node.nodeType === 1);
  }

  function _getComputedStyleSafe(el, doc) {
    if (!el) return null;
    try {
      const view = doc && doc.defaultView ? doc.defaultView : null;
      if (view && typeof view.getComputedStyle === "function") {
        return view.getComputedStyle(el);
      }
      if (typeof global.getComputedStyle === "function") {
        return global.getComputedStyle(el);
      }
    } catch (_err) {
      // Cross-origin or detached nodes may reject getComputedStyle.
    }
    return null;
  }

  function isVisible(el, doc) {
    if (!_isElementNode(el)) return false;
    let node = el;
    while (_isElementNode(node)) {
      if (node.hidden === true) return false;
      if (_hasAttr(node, "hidden")) return false;
      if (_getAttr(node, "aria-hidden") === "true") return false;
      if (_hasAttr(node, "inert")) return false;
      if (node.style) {
        if (String(node.style.display || "").toLowerCase() === "none") return false;
        if (String(node.style.visibility || "").toLowerCase() === "hidden") return false;
      }
      const styleAttr = _getAttr(node, "style");
      if (
        styleAttr &&
        /(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)/i.test(styleAttr)
      ) {
        return false;
      }
      const computed = _getComputedStyleSafe(node, doc);
      if (computed) {
        if (computed.display === "none" || computed.visibility === "hidden") {
          return false;
        }
      }
      node = node.parentElement || node.parentNode || null;
    }
    return true;
  }

  function _isDisabled(el) {
    if (!el) return true;
    if (el.disabled === true) return true;
    if (_hasAttr(el, "disabled")) return true;
    return false;
  }

  function _isHiddenInput(el) {
    if (_tagName(el) !== "INPUT") return false;
    const type = String(el.type || _getAttr(el, "type") || "text").toLowerCase();
    return type === "hidden";
  }

  function _supportsProgrammaticFocus(el) {
    if (!el || typeof el.focus !== "function") return false;
    const tag = _tagName(el);
    if (tag === "A" || tag === "AREA") {
      return _hasAttr(el, "href") || _hasAttr(el, "tabindex");
    }
    if (NATIVE_FOCUSABLE_TAGS.indexOf(tag) !== -1) return true;
    if (_hasAttr(el, "tabindex")) return true;
    return _getAttr(el, "contenteditable") === "true";
  }

  function _canReceiveFocus(el, doc, { allowNegativeTabindex = true } = {}) {
    if (!_isElementNode(el) || !isVisible(el, doc)) return false;
    if (_isDisabled(el) || _isHiddenInput(el)) return false;
    if (!_supportsProgrammaticFocus(el)) return false;
    if (!allowNegativeTabindex) {
      const rawTabindex = _getAttr(el, "tabindex");
      if (rawTabindex !== null && rawTabindex !== "") {
        const parsed = parseInt(rawTabindex, 10);
        if (Number.isFinite(parsed) && parsed < 0) return false;
      }
    }
    return true;
  }

  function _isTabbable(el, doc) {
    return _canReceiveFocus(el, doc, { allowNegativeTabindex: false });
  }

  function getFocusableElements(container, doc) {
    if (!container || typeof container.querySelectorAll !== "function") return [];
    let nodes;
    try {
      nodes = container.querySelectorAll(FOCUSABLE_SELECTOR);
    } catch (_err) {
      return [];
    }
    const resolvedDoc = doc || container.ownerDocument || null;
    return Array.prototype.slice
      .call(nodes || [])
      .filter((el) => _canReceiveFocus(el, resolvedDoc, { allowNegativeTabindex: false }));
  }

  function getInitialFocusTarget(container, doc) {
    if (!container) return null;
    const resolvedDoc = doc || container.ownerDocument || null;
    let preferredNodes = [];
    try {
      if (typeof container.querySelectorAll === "function") {
        preferredNodes = Array.prototype.slice.call(
          container.querySelectorAll("[data-autofocus]") || []
        );
      } else if (typeof container.querySelector === "function") {
        const single = container.querySelector("[data-autofocus]");
        preferredNodes = single ? [single] : [];
      }
    } catch (_err) {
      preferredNodes = [];
    }
    const preferred = preferredNodes.find((el) =>
      _canReceiveFocus(el, resolvedDoc, { allowNegativeTabindex: true })
    );
    if (preferred) return preferred;
    const focusables = getFocusableElements(container, resolvedDoc);
    if (focusables.length > 0) return focusables[0];
    return container;
  }

  function getNextTabIndex(focusables, activeElement, shiftKey) {
    const list = Array.isArray(focusables) ? focusables : [];
    if (list.length === 0) return -1;
    const currentIndex = list.indexOf(activeElement);
    if (currentIndex < 0) {
      return shiftKey ? list.length - 1 : 0;
    }
    const delta = shiftKey ? -1 : 1;
    return (currentIndex + delta + list.length) % list.length;
  }

  function _matchesOpenDialog(el) {
    if (!_isElementNode(el)) return false;
    const role = String(_getAttr(el, "role") || "").toLowerCase();
    if (role !== "dialog" && role !== "alertdialog") return false;
    return _getAttr(el, "aria-modal") === "true";
  }

  function _isOpenDialog(el, doc) {
    if (!el || el.isConnected === false) return false;
    if (!_matchesOpenDialog(el)) return false;
    return isVisible(el, doc);
  }

  function createFocusManager(options = {}) {
    const doc =
      options.document ||
      (typeof global.document !== "undefined" ? global.document : null);
    const win =
      options.window ||
      (doc && doc.defaultView) ||
      (typeof global.window !== "undefined" ? global.window : null);
    const MutationObserverCtor =
      options.MutationObserver ||
      (win && typeof win.MutationObserver === "function" ? win.MutationObserver : null) ||
      (typeof global.MutationObserver === "function" ? global.MutationObserver : null);

    let started = false;
    let stack = [];
    let observer = null;

    function _activeElement() {
      if (!doc) return null;
      try {
        return doc.activeElement || null;
      } catch (_err) {
        return null;
      }
    }

    function _contains(container, el) {
      if (!container || !el) return false;
      if (container === el) return true;
      if (typeof container.contains === "function") {
        try {
          return Boolean(container.contains(el));
        } catch (_err) {
          // Fall through to parent walking.
        }
      }
      let node = el;
      while (node) {
        if (node === container) return true;
        node = node.parentElement || node.parentNode || null;
      }
      return false;
    }

    function _safeFocus(el) {
      if (!el || typeof el.focus !== "function") return false;
      try {
        el.focus({ preventScroll: false });
      } catch (_err) {
        try {
          el.focus();
        } catch (_err2) {
          return false;
        }
      }
      return true;
    }

    function _getVisibleDialogs() {
      if (!doc || typeof doc.querySelectorAll !== "function") return [];
      let nodes;
      try {
        nodes = doc.querySelectorAll(DIALOG_SELECTOR);
      } catch (_err) {
        return [];
      }
      return Array.prototype.slice
        .call(nodes || [])
        .filter((el) => _isOpenDialog(el, doc));
    }

    function _ensureContainerFocusable(entry) {
      if (!entry || !entry.dialog) return;
      if (_hasAttr(entry.dialog, "tabindex")) return;
      if (typeof entry.dialog.setAttribute === "function") {
        entry.dialog.setAttribute("tabindex", "-1");
        entry.addedTabindex = true;
      }
    }

    function _focusDialogEntry(entry) {
      if (!entry || !entry.dialog) return;
      const target = getInitialFocusTarget(entry.dialog, doc);
      if (!target) return;
      if (target === entry.dialog) {
        _ensureContainerFocusable(entry);
      }
      _safeFocus(target);
    }

    function _canRestoreFocus(el) {
      if (!_isElementNode(el)) return false;
      if (el.isConnected === false) return false;
      return _canReceiveFocus(el, doc, { allowNegativeTabindex: true });
    }

    function _restoreFocus(removedEntries, remainingStack) {
      let candidate = null;
      for (let i = removedEntries.length - 1; i >= 0; i -= 1) {
        const previous = removedEntries[i] && removedEntries[i].previousFocus;
        if (_canRestoreFocus(previous)) {
          candidate = previous;
          break;
        }
      }
      if (!candidate && remainingStack.length > 0) {
        const topEntry = remainingStack[remainingStack.length - 1];
        candidate = getInitialFocusTarget(topEntry.dialog, doc);
        if (candidate === topEntry.dialog) {
          _ensureContainerFocusable(topEntry);
        }
      }
      if (!candidate && doc && doc.body) {
        candidate = doc.body;
      }
      if (candidate) _safeFocus(candidate);
    }

    function _openEntry(dialog) {
      const entry = {
        dialog,
        previousFocus: _activeElement(),
        addedTabindex: false,
      };
      stack.push(entry);
      _focusDialogEntry(entry);
      return entry;
    }

    function sync() {
      if (!doc) return stack.slice();
      const visibleDialogs = _getVisibleDialogs();
      const visibleSet = new Set(visibleDialogs);
      const previousTop = stack.length > 0 ? stack[stack.length - 1] : null;
      const removed = [];
      const stillOpen = [];
      stack.forEach((entry) => {
        if (visibleSet.has(entry.dialog) && _isOpenDialog(entry.dialog, doc)) {
          stillOpen.push(entry);
        } else {
          removed.push(entry);
        }
      });
      stack = stillOpen;

      const openSet = new Set(stack.map((entry) => entry.dialog));
      const newlyVisible = visibleDialogs.filter((dialog) => !openSet.has(dialog));
      newlyVisible.forEach((dialog) => {
        _openEntry(dialog);
      });

      if (
        newlyVisible.length === 0 &&
        previousTop &&
        removed.indexOf(previousTop) !== -1
      ) {
        _restoreFocus(removed, stack);
      }
      return stack.slice();
    }

    function handleKeydown(event) {
      if (!event || event.key !== "Tab") return;
      sync();
      if (stack.length === 0) return;
      const topEntry = stack[stack.length - 1];
      if (!_isOpenDialog(topEntry.dialog, doc)) return;
      const focusables = getFocusableElements(topEntry.dialog, doc);
      if (focusables.length === 0) {
        if (typeof event.preventDefault === "function") event.preventDefault();
        _ensureContainerFocusable(topEntry);
        _safeFocus(topEntry.dialog);
        return;
      }
      const active = _activeElement();
      const nextIndex = getNextTabIndex(focusables, active, Boolean(event.shiftKey));
      if (typeof event.preventDefault === "function") event.preventDefault();
      if (nextIndex >= 0 && focusables[nextIndex]) {
        _safeFocus(focusables[nextIndex]);
      }
    }

    function handleFocusIn(event) {
      if (!event || !event.target) return;
      if (stack.length === 0) return;
      const topEntry = stack[stack.length - 1];
      if (!_isOpenDialog(topEntry.dialog, doc)) return;
      if (_contains(topEntry.dialog, event.target)) return;
      _focusDialogEntry(topEntry);
    }

    function start() {
      if (started) return api;
      started = true;
      if (doc && typeof doc.addEventListener === "function") {
        doc.addEventListener("keydown", handleKeydown, true);
        doc.addEventListener("focusin", handleFocusIn, true);
      }
      const observeRoot = doc && (doc.documentElement || doc.body);
      if (MutationObserverCtor && observeRoot && typeof observeRoot === "object") {
        try {
          observer = new MutationObserverCtor(() => {
            sync();
          });
          observer.observe(observeRoot, {
            childList: true,
            subtree: true,
            attributes: true,
            attributeFilter: MUTATION_ATTRIBUTES,
          });
        } catch (_err) {
          observer = null;
        }
      }
      sync();
      return api;
    }

    function stop() {
      if (!started) return api;
      started = false;
      if (doc && typeof doc.removeEventListener === "function") {
        doc.removeEventListener("keydown", handleKeydown, true);
        doc.removeEventListener("focusin", handleFocusIn, true);
      }
      if (observer && typeof observer.disconnect === "function") {
        try {
          observer.disconnect();
        } catch (_err) {
          // Ignore observer teardown failures.
        }
      }
      observer = null;
      stack = [];
      return api;
    }

    const api = {
      start,
      stop,
      sync,
      handleKeydown,
      handleFocusIn,
      isStarted() {
        return started;
      },
      getStack() {
        return stack.slice();
      },
      getTopDialog() {
        return stack.length > 0 ? stack[stack.length - 1].dialog : null;
      },
    };
    return api;
  }

  function install(options = {}) {
    return createFocusManager(options).start();
  }

  global.MKVForgeFocusManager = Object.freeze({
    DIALOG_SELECTOR,
    FOCUSABLE_SELECTOR,
    isVisible,
    getFocusableElements,
    getInitialFocusTarget,
    getNextTabIndex,
    createFocusManager,
    install,
  });
})(typeof window !== "undefined" ? window : globalThis);
