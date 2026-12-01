const dom = (() => {
  const testId = (node) => node?.getAttribute('data-testid');
  const view = '[data-testid="conversation-view"]';
  const viewport = '[data-testid="autoscroll-viewport"]';
  const turnRoot = '[data-quotable-root]';
  const responseBranch = '[data-testid="agent-response"][data-quotable]';
  const chatSearch = '[data-testid="agent-remote-session-search"]';
  const chatSearchResults = '[data-testid="agent-remote-session-search-results"]';
  const chatSearchInput = 'input[role="searchbox"][data-testid="agent-remote-session-search-input"]';
  const chatSearchButtons = [
    'button[data-testid="agent-remote-session-search-clear"]',
    'button[data-testid="agent-remote-session-search-prev"]',
    'button[data-testid="agent-remote-session-search-next"]',
    'button[data-testid="agent-remote-session-search-close"]',
    'button[data-testid="agent-remote-session-search-count"]',
  ].join(', ');
  const chatSearchStatus = [
    'button[data-testid="agent-remote-session-search-count"]',
    'button[data-testid="agent-remote-session-search-load-more"]',
    'button[data-testid="agent-remote-session-search-load-older"]',
    'button[data-testid="agent-remote-session-search-retry"]',
    '[data-testid="agent-remote-session-search-loading"]',
    '[data-testid="agent-remote-session-search-page-filtered"]',
    '[data-testid="agent-remote-session-search-empty"]',
  ].join(', ');
  const sidebarMenu = '[data-testid="customize-sidebar-menu"]';
  const swarmSidecarId = 'swarm/swarm_board';
  const swarmTabId = 'sidecar__' + swarmSidecarId + '__/';
  const SIDEBAR_MENU_TESTIDS = new Set([
    'customize-inbox-mode', 'customize-group-by', 'filter-sort-by',
    'customize-archived-only', 'customize-advanced-trigger',
    'customize-fold-working', 'customize-subtitles', 'filter-mark-all-read',
  ]);
  const SIDEBAR_MENU_OPTIONS = new Set([
    'customize-group-by-option-project', 'customize-group-by-option-repo',
    'customize-group-by-option-location', 'customize-group-by-option-status',
    'customize-group-by-option-none', 'filter-sort-by-last_updated',
    'filter-sort-by-last_user_prompt', 'filter-sort-by-custom',
  ]);
  const SIDEBAR_MENU_LABELS = new Set([
    'Inbox Mode', 'Group By', 'Sort By', 'Project', 'Workspace', 'Repo', 'Status', 'None',
    'Environment', 'Last Updated', 'Last Prompt', 'Manual Order', 'Locked while grouped by Status',
    'Archived Only', 'Advanced', 'Working Section', 'Subtitles', 'Show Subtitles', 'Mark All as Read',
  ]);
  const APP_MENU_TESTIDS = new Set([
    'app-logo-menu', 'app-logo-menu-file-submenu', 'app-logo-menu-zoom-submenu',
  ]);
  const APP_MENU_LABELS = new Set([
    'File', 'New Conversation', 'Create Project', 'Open Command Palette', 'Zoom',
    'Zoom In', 'Zoom Out', 'Reset Zoom', 'Check for Updates',
  ]);
  const stepContainer = '[data-step-list], [data-step-rows]';
  const statusInteriorMarker = stepContainer + ', ' + responseBranch;

  const PROTECTED_TAGS = new Set([
    'SCRIPT', 'STYLE', 'PRE', 'CODE', 'SVG', 'MATH', 'IFRAME', 'OBJECT', 'EMBED', 'CANVAS',
    'NOSCRIPT', 'TEMPLATE', 'OPTION', 'ARTICLE', 'BLOCKQUOTE',
  ]);
  const HARD_PROTECTED_TESTIDS = new Set([
    'user-message', 'user-input-step', 'inline-permission-error',
    'gcp-project-combobox-list', 'project-selector-item', 'project-selector-github-repo-item',
    'overview-panel-host-header', 'overview-panel-row-review-detail', 'overview-panel-row-review-diff-stats',
    'agent-remote-session-search-result', 'agent-remote-session-search-highlight',
    'feed-card-body', 'feed-card-latest-reply', 'feed-details-plan-content',
    'side-question-answer', 'side-question-followup-user', 'side-question-quote-pill',
    'side-question-question',
    'onboarding-auth-code-error', 'permission-trigger-command', 'permission-target-editor',
  ]);

  const statusIds = new Set([
    'worked-for-collapsible', 'thinking-collapsible-trigger',
    'progress-updates-collapsible', 'tool-group-collapsible',
  ]);
  const permissionButtons = new Set([
    'inline-permission-allow', 'inline-permission-deny', 'inline-permission-add-note',
  ]);
  const sidebarActions = new Set(['new-conversation-button', 'automations-button', 'plugins-button']);
  const titlebarActions = new Set([
    'titlebar-more-actions', 'toggle-overview-panel', 'toggle-aux-sidebar',
    'toggle-vm-panel', 'toggle-maximize-pane', 'close-pane-button',
    'open-in-cider', 'toggle-bottom-terminal-panel', 'running-items-panel-toggle',
  ]);
  const SHELL_TESTIDS = new Set([
    // Settings, app bar, models & core UI controls
    'settings-sidebar', 'settings-app-version-card', 'settings-button',
    'app-update-button', 'manual-update-button', 'title-menu-bar',
    'voice-picker', 'voice-speed-panel', 'orchestrator-picker-effort',
    'plugins-tabs', 'plugins-section-header', 'plugin-detail',
    'marketplace-filter-menu', 'permissions-menu', 'model-selector-panel',
    'mcp-config-modal',
    // Fixed modal action buttons & warnings only (explicitly excluding business-value modal bodies)
    'declared-permissions-confirm', 'declared-permissions-next', 'declared-permissions-arg-folder',
    'access-grant-group-toggle',
    'cancel-plugin-source-caution', 'confirm-plugin-source-caution', 'review-plugin-source-caution',
    'cancel-plugin-install-conflict', 'replace-conflicting-plugin',
    'confirm-delete-mcp', 'cancel-delete-mcp',
    'confirm-delete-skill', 'cancel-delete-skill',
    'delete-skill-reinstall-note', 'delete-skill-permanent-warning',
    'confirm-delete-sidecar', 'cancel-delete-sidecar', 'add-mcp-button',
    'confirm-delete-conversation', 'mcp-config-confirm',
    // Bottom terminal fixed chrome
    'bottom-terminal-panel-title', 'bottom-terminal-panel-new',
    'bottom-terminal-panel-empty', 'bottom-terminal-panel-empty-new',
    'bottom-terminal-panel-close', 'bottom-terminal-panel-menu-split',
    'bottom-terminal-panel-menu-kill', 'bottom-terminal-panel-starting',
    // Builtin browser fixed chrome
    'builtin-browser-back', 'builtin-browser-forward', 'builtin-browser-reload',
    'builtin-browser-placeholder', 'builtin-browser-download-dir-change',
    'builtin-browser-download-dir-reset', 'browser-error-retry-button',
    'browser-clear-data-button', 'browser-clear-data-confirm', 'browser-clear-data-cancel',
    'clear-browser-history-button', 'browser-site-data-manage-button',
    'webview-url-bar-open-external', 'webview-url-bar-downloads',
    'webview-downloads-clear-all', 'webview-agent-cursor-stop-button',
    'preview-url-bar-open-new-tab',
    // File tree fixed chrome
    'file-explorer-refresh', 'file-tree-filter-input',
    'file-tree-filter-clear', 'file-tree-filter-empty', 'file-tree-filter-error',
    // Sidebar, palette, customize & project selector fixed controls
    'sidebar-toggle', 'sidebar-search-button', 'customize-sidebar-button',
    'customize-group-by', 'customize-auto-pin', 'customize-archived-only',
    'customize-idle-limit', 'customize-subtitles', 'customize-filter-scheduled',
    'customize-filter-plugins',
    'app-icon-new-conversation-button', 'extension-new-conversation',
    'conversation-archive-button', 'conversation-archive-menu-item', 'conversation-delete-menu-item',
    'filter-sort-button', 'filter-submenu-trigger', 'group-by-submenu-trigger',
    'display-submenu-trigger', 'conversations-palette-filter-trigger',
    'project-selector-search', 'project-selector-create-project-trigger',
    'project-selector-new-workspace', 'project-selector-connect-github',
    'project-selector-connect-ssh-host', 'project-selector-configure-github-app',
    // Toolbar overflow, composer triggers, modals, sidecar & verified static action buttons
    'toolbar-overflow-trigger', 'overflow-menu',
    'model-selector-refresh', 'send-button-loading',
    'automation-settings-save', 'automation-settings-cancel', 'schedule-editor-save',
    'coordinator-settings-save', 'setup-script-save-button',
    'comments-modal-close', 'sidecar-detail-close',
    'comment-box-cancel', 'comment-box-delete', 'comment-card-delete',
    'confirm-add-github-repos', 'external-link-confirm-copy',
    'external-link-confirm-cancel', 'external-link-confirm-open',
    'terminal-dismiss-password-warning', 'new-tab-search-clear',
    'subagent-deny', 'subagent-node-children-toggle', 'subagents-see-more-toggle',
    'ssh-connect-button', 'github-overview-connect-plugin',
    'voice-picker-settings-link', 'voice-try-again', 'voice-reload',
    'inline-card-skip', 'inline-card-submit', 'inline-card-next',
    'interaction-skip-button', 'interaction-continue-button',
    'onboarding-back', 'onboarding-cancel-sign-in',
    'onboarding-other-options-toggle', 'onboarding-switch-to-auth-code',
    'onboarding-auth-code-submit', 'onboarding-copy-sign-in-link',
    'new-sidecar-back', 'new-sidecar-submit', 'project-folder-selection-next',
    'new-sidecar-add-trigger', 'new-sidecar-remove-trigger',
    'credential-delete-confirm', 'credential-delete-cancel',
    'csv-filter-clear', 'trigger-cel-clear',
    'cloud-trigger-detail-delete', 'cloud-trigger-detail-run-now',
    'sidecar-action-restart', 'sidecar-action-run-now', 'sidecar-detail-run-now',
    'mcp-server-restart', 'plugins-create-with-prompt',
    'running-confirm-stop', 'running-selection-stop',
    'side-question-insert-to-main', 'side-question-popout',
    'side-question-reply-send', 'side-question-tab-delete', 'side-question-tab-promote', 'side-question-tab-stop',
    'feed-card-comment-on-plan', 'feed-details-comment-on-plan', 'feed-caught-up',
    'feed-reply-send', 'feed-details-resize-handle', 'sidebar-list-skeleton', 'customizations-empty-state',
    'selection-quote-button', 'selection-popup-quote-button',
    'selection-btw-button', 'selection-comment-button',
  ]);
  const MENU_SCOPED_TESTIDS = new Set([
    'palette-filter-archived', 'palette-filter-scheduled', 'palette-filter-unread',
    'palette-sort-last_updated', 'palette-sort-last_user_prompt',
    'composer-connectors-submenu',
  ]);
  const SELF_OWNED_MENU_TESTIDS = new Set([
    'permissions-menu', 'marketplace-filter-menu', 'overflow-menu',
  ]);
  const FIXED_MENU_TRIGGER_TESTIDS = new Set([
    'conversations-palette-filter-trigger',
    'customize-group-by',
    'customize-idle-limit',
  ]);
  const HI_MODAL_TESTIDS = new Set([
    'delete-mcp-modal',
    'delete-skill-modal',
    'delete-sidecar-modal',
    'plugin-source-caution-modal',
    'plugin-install-conflict-modal',
    'declared-permissions-modal',
    'customize-sidebar-modal',
  ]);
  const CUSTOMIZE_SIDEBAR_FIXED_TESTIDS = new Set([
    'customize-group-by',
    'customize-auto-pin',
    'customize-archived-only',
    'customize-idle-limit',
    'customize-subtitles',
    'customize-filter-scheduled',
    'customize-filter-plugins',
  ]);
  const CUSTOMIZE_SECTION_TITLES = new Map([
    ['Subtitles', '副标题'],
    ['Decorations', '装饰项'],
    ['Filters', '筛选'],
  ]);
  const MODAL_FOOTER_ACTIONS = new Map([
    ['Back', '返回'],
    ['Cancel', '取消'],
  ]);
  const OVERVIEW_ROW_TESTIDS = new Set([
    'overview-panel-row-review',
    'overview-panel-row-files',
    'overview-panel-row-terminal',
    'overview-panel-row-plugins',
  ]);
  const OVERVIEW_AUX_SECTION_TESTIDS = new Set([
    'aux-pane-background-tasks-section',
    'aux-pane-terminals-section',
  ]);

  const input = 'textarea, input:not([type]), input[type="text"], input[type="search"], input[type="email"], input[type="url"]';
  const slot = (format, dynamic = false, isTooltip = false, isMenu = false) => ({
    format, dynamic, isTooltip, isMenu,
  });
  const statusSlot = slot(formats.status, true);
  const timeSlot = slot(formats.time, true);
  const summarySlot = slot(formats.fileSummary, true);
  const fileActionSlot = slot(formats.fileAction);
  const permissionTitleSlot = slot(formats.permissionTitle);
  const permissionButtonSlot = slot(formats.permissionButton, true);
  const artifactSlot = slot(formats.artifactAction);
  const composerSlot = slot(formats.composer, true);
  const homeGreetingSlot = slot(formats.homeGreeting);
  const shellOptions = { allowRelTime: true, allowBareRelTime: false, allowCoreWords: true, allowExtraLabels: true };
  const shellSlot = slot((text) => formats.shell(text, shellOptions));
  const shellAttrOptions = { allowRelTime: false, allowBareRelTime: false, allowCoreWords: true, allowExtraLabels: false };
  const shellAttr = (text) => formats.shell(text, shellAttrOptions);
  const placeholderSlot = slot(shellAttr, true);
  const strictDictionaryOptions = { allowRelTime: false, allowBareRelTime: false, allowCoreWords: false, allowExtraLabels: false };
  const strictDictionarySlot = slot((text) => formats.shell(text, strictDictionaryOptions));
  const fixedLabelSlot = slot(formats.dictionaryLabel, true);
  const swarmTitle = (text) => {
    if (text === 'Swarm') return '蜂群';
    if (text === 'Swarm tab') return '蜂群标签页';
    return text;
  };
  const swarmTitleSlot = slot(swarmTitle, true);
  const sidebarLabel = (text) => SIDEBAR_MENU_LABELS.has(text.trim()) ? formats.dictionaryLabel(text) : text;
  const sidebarMenuSlot = slot(sidebarLabel, true);
  const appMenuLabel = (text) => {
    if (APP_MENU_LABELS.has(text.trim())) return formats.dictionaryLabel(text);
    return /^Version\s/.test(text.trim()) ? formats.shell(text, strictDictionaryOptions) : text;
  };
  const appMenuSlot = slot(appMenuLabel, true);
  const automationNameLabel = (text) => text === 'Name' ? '名称' : text;
  const automationNamePlaceholder = (text) => text === 'Untitled' ? '未命名' : text;
  const searchCountSlot = slot((text) => {
    const match = text.trim().match(/^(\d+\+?) match(?:es)?$/);
    return match ? match[1] + ' 条匹配' : formats.dictionaryLabel(text);
  }, true);
  const searchEmptySlot = slot((text) => {
    switch (text) {
      case 'No messages matching “': return '找不到与“';
      case '”': return '”匹配的消息';
      case ' in loaded messages.': return '（仅搜索已加载的消息）。';
      case '.': return '。';
      default: return text;
    }
  }, true);
  const settingsEmptySlot = slot((text) => {
    if (text === 'No settings match “') return '找不到与“';
    return text === '”' ? '”匹配的设置' : text;
  }, true);
  const tooltipSlot = slot((text) => formats.shell(text, strictDictionaryOptions), true, true, false);
  const menuSlot = slot((text) => formats.shell(text, strictDictionaryOptions), false, false, true);
  const connectorsOnMenuSlot = slot(
    (text) => (text === ' on' ? ' 个已开启' : formats.shell(text, strictDictionaryOptions)),
    false,
    false,
    true
  );
  const permIntroSlot = slot(formats.permIntro);
  const permDetailSlot = slot(formats.permDetail);
  const deleteSkillBodySlot = slot(formats.deleteSkillBody);
  const conflictCardLabelSlot = slot(formats.conflictCardLabel);
  const modalTitleSlot = slot(formats.modalTitle);
  const modalBodySlot = slot(formats.modalBody);
  const modalActionSlot = slot((text) => {
    const t = text?.trim?.();
    return t && MODAL_FOOTER_ACTIONS.has(t) ? MODAL_FOOTER_ACTIONS.get(t) : text;
  });
  const customizeSectionHeadingSlot = slot((text) => {
    const t = text?.trim?.();
    return t && CUSTOMIZE_SECTION_TITLES.has(t) ? CUSTOMIZE_SECTION_TITLES.get(t) : text;
  });
  const strictDictionaryFormat = (text) => formats.shell(text, strictDictionaryOptions);

  function formatOverviewExpand(text) {
    if (!text || typeof text !== 'string') return text;
    const trimmed = text.trim();
    if (
      trimmed === 'Show more' ||
      trimmed === 'Show less' ||
      trimmed === 'See all' ||
      trimmed === 'See less' ||
      /^Show\s+\d+\s+more$/i.test(trimmed) ||
      /^See\s+\d+\s+more$/i.test(trimmed) ||
      /^See all\s*\(.+?\)$/i.test(trimmed)
    ) {
      return formats.shell(text, strictDictionaryOptions);
    }
    return text;
  }
  const overviewExpandSlot = slot(formatOverviewExpand);
  const confirmTitles = new Set(['Confirm Undo', 'Confirm Redo', '确认撤销', '确认重做']);

  let tooltipRev = 1;
  const tooltipCache = new WeakMap();
  const menuCache = new WeakMap();
  let portalBlocker = null;

  function bumpTooltipRev() {
    tooltipRev++;
  }

  function invalidatePortal(el) {
    if (el) {
      tooltipCache.delete(el);
      menuCache.delete(el);
    } else {
      tooltipRev++;
    }
  }

  function getPortalOwner(el) {
    return menuCache.get(el)?.trigger || tooltipCache.get(el)?.trigger || null;
  }

  function setPortalBlocker(fn) {
    portalBlocker = typeof fn === 'function' ? fn : null;
  }

  const parentElement = (element) => element.parentElement;

  function up(element, levels, parentOf = parentElement) {
    for (let i = 0; element && i < levels; i++) element = parentOf(element);
    return element;
  }

  function isSettingsWorkspaceName(element, tid) {
    if (element.tagName !== 'BUTTON' || !tid?.startsWith('settings-nav-item-')) return false;
    const collection = element.parentElement?.parentElement;
    const heading = collection?.previousElementSibling?.firstElementChild;
    return heading?.tagName === 'H2' &&
      /^(Workspaces|工作区)$/.test(heading.textContent.trim()) &&
      Boolean(collection.closest('[data-testid="settings-sidebar"]'));
  }

  function isHardProtectedNode(el, hasAttrs = el?.hasAttributes?.(), tid, role) {
    if (!el || el.nodeType !== 1) return false;
    if (PROTECTED_TAGS.has(el.tagName)) return true;
    if (!hasAttrs) return false;
    const id = el.id;
    if (id && id.startsWith('agy-monitor-')) return true;
    const resolvedTid = tid !== undefined ? tid : el.getAttribute('data-testid');
    if (
      resolvedTid &&
      (HARD_PROTECTED_TESTIDS.has(resolvedTid) ||
        resolvedTid.startsWith('overview-decorator-') ||
        resolvedTid.startsWith('overview-accumulated-section-') ||
        isSettingsWorkspaceName(el, resolvedTid))
    ) {
      return true;
    }
    if (
      el.hasAttribute('data-markdown') ||
      el.hasAttribute('data-markdown-root') ||
      el.hasAttribute('data-message-content') ||
      el.hasAttribute('data-diagnostic') ||
      el.hasAttribute('data-agy-turn-host') ||
      el.hasAttribute('data-lexical-editor') ||
      el.hasAttribute('data-artifact-content') ||
      el.hasAttribute('data-artifact-preview')
    ) {
      return true;
    }
    const ce = el.getAttribute('contenteditable');
    if (ce !== null && ce !== 'false') return true;
    const resolvedRole = role !== undefined ? role : el.getAttribute('role');
    if (resolvedRole === 'textbox') return true;
    const cl = el.classList;
    if (
      cl.length &&
      (cl.contains('prose') ||
        cl.contains('monaco-editor') ||
        cl.contains('xterm') ||
        cl.contains('katex') ||
        cl.contains('bleed-contain') ||
        cl.contains('artifact-preview') ||
        cl.contains('group/user-input-step'))
    ) {
      return true;
    }
    const cls = typeof el.className === 'string' ? el.className : '';
    if (
      cls &&
      cls.includes('-content') &&
      (cls.includes('thought-content') ||
        cls.includes('thinking-content') ||
        cls.includes('reasoning-content'))
    ) {
      return true;
    }
    return false;
  }

  function isStandaloneSettingsBody(el) {
    if (!el.classList.contains('grow') || !el.classList.contains('w-full') ||
        el.ownerDocument.location?.pathname !== '/settings-standalone') return false;
    const p1 = el.parentElement;
    const p2 = p1?.parentElement;
    const root = p2?.parentElement;
    return Boolean(
      root &&
      p1.classList.contains('overflow-auto') &&
      p2.classList.contains('relative') &&
      p2.classList.contains('flex-grow') &&
      p2.classList.contains('min-h-0') &&
      root.hasAttribute('data-split-root')
    );
  }

  function inspectAncestors(element) {
    const info = {
      hardProtected: false,
      artifactView: null,
      artifactHeader: null,
      inArtifactSidebar: false,
      inChat: false,
      inChatBody: false,
      inSearchPanel: false,
      shellMatch: null,
      toolbarEl: null,
      toolbarAction: null,
      overviewPanel: null,
      overviewRow: null,
      overviewCustomizeTrigger: false,
      auxSection: null,
      hoverLabel: null,
      expandButton: null,
      tooltipEl: null,
      menuEl: null,
      inShortcutNode: false,
      composerFooter: false,
      composerSurface: false,
      composerBox: null,
      agentResponse: null,
      changedFilesHeader: null,
      feedbackBar: null,
      permissionCard: null,
      dialogEl: null,
      hiModal: null,
      fastpickEl: null,
      conflictCard: null,
    };

    let nearestAction = null;
    for (let cur = element; cur && cur.nodeType === 1; cur = cur.parentElement) {
      const tag = cur.tagName;
      if (PROTECTED_TAGS.has(tag)) {
        info.hardProtected = true;
        return info;
      }
      if (tag === 'KBD') {
        info.inShortcutNode = true;
      }
      if (!nearestAction && (tag === 'A' || tag === 'BUTTON')) {
        nearestAction = cur;
      }
      const hasAttrs = cur.hasAttributes();
      if (!hasAttrs) continue;

      const cl = cur.classList;
      const tid = cur.getAttribute('data-testid');
      const role = cur.getAttribute('role');

      if (isHardProtectedNode(cur, hasAttrs, tid, role)) {
        info.hardProtected = true;
        return info;
      }

      if (!info.inShortcutNode && cur.hasAttribute('data-keybinding')) {
        info.inShortcutNode = true;
      }

      if (!info.hoverLabel && cl.contains('agy-hover-label')) {
        info.hoverLabel = cur;
      }

      if (
        !info.expandButton &&
        tag === 'BUTTON' &&
        cur.getAttribute('type') === 'button' &&
        cur.hasAttribute('aria-expanded')
      ) {
        info.expandButton = cur;
      }

      if (!info.inArtifactSidebar && cl.contains('artifact-sidebar')) {
        info.inArtifactSidebar = true;
      }

      const inBodyBoundary =
        tid === 'autoscroll-viewport' ||
        tid === 'agent-response' ||
        cur.hasAttribute('data-quotable-root') ||
        role === 'log' ||
        cl.contains('chat-messages') ||
        cl.contains('chat-scroll-pane');
      if (!info.inChatBody && inBodyBoundary) {
        info.inChatBody = true;
      }
      if (!info.inChat && (inBodyBoundary || tid === 'conversation-view')) {
        info.inChat = true;
      }
      if (tid === 'agent-remote-session-search') info.inSearchPanel = true;

      if (!info.artifactHeader && tid === 'artifact-editor-header') {
        info.artifactHeader = cur;
      }

      if (!info.artifactView && tid === 'artifact-view') info.artifactView = cur;

      if (!info.overviewRow && tid && OVERVIEW_ROW_TESTIDS.has(tid)) {
        info.overviewRow = cur;
      }
      if (!info.overviewCustomizeTrigger && tid === 'overview-panel-customize-trigger') {
        info.overviewCustomizeTrigger = true;
      }
      if (!info.auxSection && tid && OVERVIEW_AUX_SECTION_TESTIDS.has(tid)) {
        info.auxSection = cur;
      }
      if (!info.overviewPanel && tid === 'overview-panel') {
        info.overviewPanel = cur;
      }

      if (!info.tooltipEl && role === 'tooltip' && cur.hasAttribute('id')) {
        info.tooltipEl = cur;
      }

      if (
        !info.menuEl &&
        role === 'menu' &&
        cl.contains('agy-overlay') &&
        (!tid || !SELF_OWNED_MENU_TESTIDS.has(tid))
      ) {
        info.menuEl = cur;
      }

      if (!info.fastpickEl && tid === 'fastpick' && cl.contains('agy-fastpick')) {
        info.fastpickEl = cur;
      }

      if (!info.conflictCard && (tid === 'conflict-current-plugin' || tid === 'conflict-incoming-plugin')) {
        info.conflictCard = cur;
      }

      if (!info.toolbarEl && (tid === 'pane-titlebar-toolbar' || tid === 'sidebar-navigation-items')) {
        info.toolbarEl = cur;
        info.toolbarAction = nearestAction;
      }

      if (
        !info.shellMatch &&
        ((tid && SHELL_TESTIDS.has(tid)) ||
          (role === 'dialog' && cl.contains('settings-modal-container')) ||
          (cur.hasAttribute('data-select-popup') && cl.contains('agy-overlay') && tid !== 'gcp-project-combobox-popup') ||
          isStandaloneSettingsBody(cur))
      ) {
        info.shellMatch = cur;
      }

      if (!info.hiModal && tid && HI_MODAL_TESTIDS.has(tid)) {
        info.hiModal = cur;
      }

      if (!info.composerFooter && cur.hasAttribute('data-agent-composer-root') && cl.contains('agy-composer-footer')) {
        info.composerFooter = true;
      }
      if (!info.composerSurface && cl.contains('surface-composer')) {
        info.composerSurface = true;
        info.composerBox = cur.parentElement;
      }
      if (!info.agentResponse && tid === 'agent-response' && cur.hasAttribute('data-quotable')) {
        info.agentResponse = cur;
      }
      if (!info.changedFilesHeader && tid === 'changed-files-card-header') {
        info.changedFilesHeader = cur;
      }
      if (!info.feedbackBar && tid === 'cascade-system-message-toolbar') {
        info.feedbackBar = cur;
      }
      if (
        !info.permissionCard &&
        tid === 'inline-permission-card' &&
        cur.getAttribute('data-permission-surface') === 'chat'
      ) {
        info.permissionCard = cur;
      }
      if (!info.dialogEl && role === 'dialog' && cl.contains('agy-dialog')) {
        info.dialogEl = cur;
      }
    }

    return info;
  }

  // 2.34 AutoScroll owns viewport > width wrapper > list > quotable roots.
  // Each turn owns its response and action fieldset four levels under that root.
  function ownsTurnBranch(branch, parentOf = parentElement) {
    const root = up(branch, 4, parentOf);
    const scroll = up(root, 3, parentOf);
    return root?.matches(turnRoot) &&
      scroll?.matches(viewport) &&
      parentOf(scroll)?.hasAttribute('data-autoscroll-overlay-host');
  }

  function statusCandidate(button) {
    return button?.tagName === 'BUTTON' && statusIds.has(testId(button));
  }

  function ownsStatusHeader(button, parentOf, isFirstChild) {
    // The collapse component mounts the trigger before its optional body. With
    // trailing controls the trigger is the first child of a dedicated flex row.
    const row = parentOf(button);
    const trailing = row?.matches('div.flex.min-w-0.items-center');
    const header = trailing ? row : button;
    const collapse = parentOf(header);
    if (!collapse?.matches('div.relative') || !isFirstChild(header) ||
        (trailing && !isFirstChild(button))) return false;
    if (button.matches(stepContainer) || collapse.matches(statusInteriorMarker) ||
        (trailing && row.matches(statusInteriorMarker))) return false;
    const list = parentOf(collapse);
    if (!list?.matches(stepContainer)) return false;
    const parent = parentOf(list);
    const response = list.matches(responseBranch) ? list :
      parent?.matches(responseBranch) ? parent :
      list.hasAttribute('data-step-rows') && parent?.hasAttribute('data-step-list') ? parentOf(parent) : null;
    return response?.matches(responseBranch) && ownsTurnBranch(response, parentOf);
  }

  function statusButton(element) {
    const button = element.closest('button[data-testid][aria-expanded]');
    return statusCandidate(button) && ownsStatusHeader(button, parentElement,
      (node) => !node.previousElementSibling) ? button : null;
  }

  function fileHeader(element, info) {
    const header = info.changedFilesHeader;
    if (!header || testId(header.parentElement) !== 'changed-files-card') return null;
    const cards = up(header, 2);
    const response = cards?.parentElement;
    return testId(cards) === 'turn-cards-container' &&
      response && testId(response) === 'agent-response' && response.hasAttribute('data-quotable') &&
      ownsTurnBranch(response) ? header : null;
  }

  function feedbackToolbar(info) {
    const bar = info.feedbackBar;
    if (!bar) return null;
    const fieldset = up(bar, 2);
    return fieldset?.tagName === 'FIELDSET' && ownsTurnBranch(fieldset) ? bar : null;
  }

  function feedbackButton(element, info = inspectAncestors(element)) {
    if (!element.matches('button.agy-button-icon[data-tooltip-id][aria-label]')) return false;
    const bar = feedbackToolbar(info);
    return Boolean(bar && up(element, 3) === bar);
  }

  function permissionSlot(element, info) {
    const card = info.permissionCard;
    if (!card) return null;
    const wrapper = card.parentElement;
    const response = wrapper?.parentElement;
    const validResponse = info.agentResponse && ownsTurnBranch(info.agentResponse) ? info.agentResponse : null;
    if (!response || testId(wrapper) !== 'inline-permission-slot' || response !== validResponse) return null;
    const button = element.closest('button[data-testid]');
    if (button && card.contains(button)) {
      const tid = testId(button);
      if (button.hasAttribute('data-decision-row') &&
          (tid?.startsWith('inline-permission-scope-') || tid === 'inline-permission-deny')) {
        const label = button.lastElementChild?.firstElementChild?.firstElementChild;
        // Split or emphasized labels can contain a resource name.
        return element === label && label.childNodes.length === 1 && label.firstChild.nodeType === 3
          ? permissionButtonSlot : null;
      }
      if (permissionButtons.has(tid)) return permissionButtonSlot;
      if (tid === 'inline-permission-in-chat') return fixedLabelSlot;
    }
    const badge = element.closest('[data-testid="inline-permission-badge"]');
    if (badge && card.firstElementChild?.contains(badge)) return fixedLabelSlot;
    const warning = element.closest('[data-testid="inline-permission-unsandboxed-warning"]');
    if (warning && card.contains(warning)) return fixedLabelSlot;
    const titleGroup = card.firstElementChild?.lastElementChild?.lastElementChild;
    return element.parentElement === titleGroup && element.matches('span.text-compact.font-semibold')
      ? permissionTitleSlot : null;
  }

  function inComposer(info) {
    return Boolean(info.composerSurface && testId(info.composerBox) === 'agent-input-box' && !info.inChatBody);
  }

  function inChatSearch(element, info) {
    return !info.inChatBody && !info.artifactView && !info.inArtifactSidebar &&
      element.closest(`${chatSearch}, ${chatSearchResults}`)?.matches(chatSearch);
  }

  function chatSearchButton(element, info) {
    return element.tagName === 'BUTTON' && element.matches(chatSearchButtons) && inChatSearch(element, info);
  }

  function queryMessageSlot(element, text, length, messageSlot) {
    if (!text || element.childElementCount || element.childNodes.length > 2 * length) return null;
    const parts = Array.from(element.childNodes).filter(node => node.nodeType === 3);
    // React renders the query as the second text node. Match the known
    // element and fragment count before authorizing the surrounding copy.
    return parts.length === length && parts[1] !== text ? messageSlot : null;
  }

  function searchStatusSlot(element, info, text) {
    if (!info.inSearchPanel || info.inChatBody || info.inArtifactSidebar) return null;
    const status = element.closest(chatSearchStatus);
    if (!status) return null;
    const tid = testId(status);
    if (tid === 'agent-remote-session-search-empty') {
      return queryMessageSlot(status, text, 4, searchEmptySlot);
    }
    return tid === 'agent-remote-session-search-count' ? searchCountSlot : fixedLabelSlot;
  }

  function sidebarMenuItem(element, info) {
    if (info.inChat || info.inArtifactSidebar || info.inShortcutNode) return null;
    const menu = info.menuEl;
    if (!menu) return null;
    const item = element.closest('[role="menuitem"][data-testid], [role="menuitemradio"][data-testid], [role="menuitemcheckbox"][data-testid]');
    if (!item || !menu.contains(item)) return null;
    return (SIDEBAR_MENU_TESTIDS.has(testId(item)) && item.closest(sidebarMenu)) ||
      (item.getAttribute('role') === 'menuitemradio' && SIDEBAR_MENU_OPTIONS.has(testId(item))) ? item : null;
  }

  function authorizationSlot(element) {
    if (element.tagName !== 'P' && element.tagName !== 'LABEL') return null;
    if (element.matches('[data-testid="onboarding-auth-code-panel"] > p:first-child, '
        + '[data-testid="onboarding-auth-code-panel"] > div > label[for="onboarding-auth-code-input"]')) {
      return fixedLabelSlot;
    }
    return null;
  }

  function pluginSectionHeader(element) {
    return element.tagName === 'BUTTON' && element.parentElement?.tagName === 'H3' && element.matches(
      '[data-testid="customizations-installed-plugins"] > div:first-child > h3 > button, ' +
      '[data-testid="customizations-installed-bundles"] > div:first-child > h3 > button',
    );
  }

  function fixedInputFormatter(element, name, info) {
    if (element.tagName !== 'INPUT' || info.inChat || info.inArtifactSidebar) return null;
    if (name !== 'placeholder' && name !== 'aria-label') return null;
    if (element.matches('[role="combobox"][data-testid="settings-search-input"]')) return formats.dictionaryLabel;
    if (element.matches('[data-testid="new-sidecar-modal"] input[data-testid="new-sidecar-name"]')) {
      return name === 'placeholder' ? automationNamePlaceholder : automationNameLabel;
    }
    if (name === 'placeholder' &&
        element.matches('[data-testid="onboarding-auth-code-panel"] input[data-testid="onboarding-auth-code-input"]')) {
      return formats.dictionaryLabel;
    }
    return null;
  }

  function composerControl(element, info = inspectAncestors(element)) {
    return Boolean(info.composerFooter && inComposer(info));
  }

  function composerPlaceholder(element, info) {
    // Lexical renders the placeholder as a sibling of the editable draft.
    return element.matches('p.pointer-events-none.select-none.text-ellipsis') &&
      element.previousElementSibling?.hasAttribute('data-lexical-editor') && inComposer(info);
  }

  function homeGreeting(element, info) {
    const greeting = element.closest('[data-testid="home-greeting"]');
    return Boolean(
      greeting &&
      !info.inChatBody &&
      element.matches('h1.home-greeting-title') &&
      element.parentElement === greeting
    );
  }

  function confirmSlot(element, info) {
    const dialog = info.dialogEl;
    if (!dialog) return null;
    const heading = dialog.firstElementChild?.firstElementChild;
    if (!heading?.matches('h2.text-lg.font-medium') ||
        heading.firstChild?.nodeType !== 3 || !confirmTitles.has(heading.firstChild.data.trim())) return null;
    if (element === heading) return permissionTitleSlot;
    const body = dialog.children[1]?.firstElementChild;
    if (element === body?.firstElementChild && element.tagName === 'P') return permissionTitleSlot;
    const footer = body?.lastElementChild;
    const button = element.closest('button');
    if (footer?.matches('.items-center.justify-end.pt-3') && up(button, 2) === footer) return permissionButtonSlot;
    return null;
  }

  function shellOwner(element, info = inspectAncestors(element)) {
    if (info.hardProtected) return null;
    if (info.toolbarEl) {
      const action = info.toolbarAction;
      if (!action || !info.toolbarEl.contains(action)) return null;
      if (testId(info.toolbarEl) === 'pane-titlebar-toolbar') {
        return titlebarActions.has(testId(action)) ? action : null;
      }
      const customizationsLink = action.tagName === 'A' &&
        action.hasAttribute('data-tooltip-id') &&
        action.parentElement === info.toolbarEl &&
        action.pathname === '/customizations';
      return sidebarActions.has(testId(action)) || customizationsLink ? action : null;
    }
    return info.shellMatch;
  }

  function editable(element) {
    return element.isContentEditable || element.matches('textarea, input, [role="textbox"]');
  }

  function inProtectedBoundary(element, allowArtifactHeader) {
    let child = null;
    for (let node = element; node?.nodeType === 1; child = node, node = node.parentElement) {
      const hasAttrs = node.hasAttributes();
      const tid = hasAttrs ? testId(node) : null;
      if (isHardProtectedNode(node, hasAttrs, tid)) return true;
      if (tid === 'artifact-view' &&
          (!allowArtifactHeader || (child && testId(child) !== 'artifact-editor-header'))) return true;
    }
    return false;
  }

  function isProtected(element) {
    return inProtectedBoundary(element, false);
  }

  function shouldPrune(element) {
    return inProtectedBoundary(element, true);
  }

  function artifactHeaderButton(element, info) {
    if (!info.artifactHeader || editable(element)) return false;
    const btn = element.closest('button');
    if (!btn || !info.artifactHeader.contains(btn)) return false;
    return !info.artifactView || info.artifactHeader.parentElement === info.artifactView;
  }

  function overviewSlot(element, info = inspectAncestors(element)) {
    if (info.hardProtected) return null;
    if (info.auxSection) {
      return info.hoverLabel ? strictDictionarySlot : null;
    }
    const panel = info.overviewPanel;
    if (!panel) return null;
    if (info.overviewCustomizeTrigger) return strictDictionarySlot;

    const row = info.overviewRow;
    if (row && panel.contains(row)) {
      return info.hoverLabel && row.contains(info.hoverLabel) ? strictDictionarySlot : null;
    }

    const hoverLabel = info.hoverLabel;
    if (hoverLabel && panel.contains(hoverLabel)) {
      const a6Header = hoverLabel.parentElement;
      if (a6Header?.parentElement?.parentElement === panel) return strictDictionarySlot;
      const section = a6Header?.parentElement;
      if (
        section &&
        !a6Header.previousElementSibling &&
        section.classList.contains('p-1') &&
        section.parentElement?.parentElement === panel
      ) {
        return strictDictionarySlot;
      }
    }

    const expandBtn = info.expandButton;
    if (expandBtn && panel.contains(expandBtn)) {
      const section = expandBtn.parentElement;
      if (
        expandBtn.previousElementSibling &&
        section?.classList.contains('p-1') &&
        section.parentElement?.parentElement === panel
      ) {
        return overviewExpandSlot;
      }
    }
    return null;
  }

  function escapeAttrSelector(value) {
    if (typeof CSS !== 'undefined' && typeof CSS.escape === 'function') {
      return CSS.escape(value);
    }
    return String(value).replace(/["\\\]\r\n]/g, '\\$&');
  }

  function isTriggerAuthorized(trigger) {
    if (!trigger || editable(trigger)) return false;
    const tInfo = inspectAncestors(trigger);
    if (tInfo.hardProtected || tInfo.artifactView) return false;
    if (portalBlocker && portalBlocker(trigger)) return false;
    if (
      feedbackButton(trigger, tInfo) ||
      statusButton(trigger) === trigger ||
      composerControl(trigger, tInfo) ||
      chatSearchButton(trigger, tInfo)
    ) {
      return true;
    }
    if (tInfo.inChat || tInfo.inArtifactSidebar) return false;
    const tid = testId(trigger);
    if (tid === 'running-row-stop') return true;
    const idleRowCtrl = trigger.firstElementChild?.children?.[1]?.firstElementChild;
    if (idleRowCtrl && testId(idleRowCtrl) === 'customize-idle-limit') return true;
    return Boolean(shellOwner(trigger, tInfo) || overviewSlot(trigger, tInfo));
  }

  function verifiedTooltipSlot(element, info) {
    const tip = info.tooltipEl;
    if (!tip || info.inShortcutNode || !tip.isConnected) return null;
    const tipId = tip.getAttribute('id');
    if (!tipId || /\s/.test(tipId)) return null;

    const cached = tooltipCache.get(tip);
    if (cached && cached.rev === tooltipRev && cached.tipId === tipId) {
      return cached.allowed ? tooltipSlot : null;
    }

    const doc = element.ownerDocument;
    if (!doc?.querySelectorAll) return null;
    const sameId = doc.querySelectorAll(`[id="${escapeAttrSelector(tipId)}"]`);
    if (sameId.length !== 1 || sameId[0] !== tip) {
      tooltipCache.set(tip, { rev: tooltipRev, allowed: false, trigger: null, tipId });
      return null;
    }
    const triggers = doc.querySelectorAll(`[aria-describedby~="${escapeAttrSelector(tipId)}"]`);
    const trigger = triggers.length === 1 ? triggers[0] : null;
    const allowed = Boolean(trigger && trigger.isConnected && isTriggerAuthorized(trigger));
    tooltipCache.set(tip, { rev: tooltipRev, allowed, trigger: allowed ? trigger : null, tipId });
    return allowed ? tooltipSlot : null;
  }

  function isMenuTriggerAuthorized(trigger) {
    if (!trigger || trigger.tagName !== 'BUTTON') return false;
    if (trigger.getAttribute('aria-haspopup') !== 'menu') return false;
    if (editable(trigger)) return false;
    const tInfo = inspectAncestors(trigger);
    if (tInfo.hardProtected || tInfo.artifactView) return false;
    if (portalBlocker && portalBlocker(trigger)) return false;
    if (composerControl(trigger, tInfo)) {
      const lbl = trigger.getAttribute('aria-label');
      return lbl === 'Add context' || lbl === '添加上下文';
    }
    if (tInfo.inChat || tInfo.inArtifactSidebar) return false;
    const tid = testId(trigger);
    if (!tid || !FIXED_MENU_TRIGGER_TESTIDS.has(tid)) return false;
    if (tid === 'conversations-palette-filter-trigger') {
      return Boolean(tInfo.fastpickEl);
    }
    if (tid === 'customize-group-by' || tid === 'customize-idle-limit') {
      return Boolean(
        tInfo.hiModal &&
        testId(tInfo.hiModal) === 'customize-sidebar-modal' &&
        tInfo.dialogEl &&
        hiDialogModalTestId(tInfo.dialogEl) === 'customize-sidebar-modal'
      );
    }
    return false;
  }

  function verifiedMenuSlot(element, info) {
    const menu = info.menuEl;
    if (!menu || info.inShortcutNode || !menu.isConnected) return null;
    const menuId = menu.getAttribute('id');
    const labelledBy = menu.getAttribute('aria-labelledby');
    if (!menuId || !labelledBy || /\s/.test(menuId) || /\s/.test(labelledBy)) return null;

    let allowed = false;
    const cached = menuCache.get(menu);
    if (cached && cached.rev === tooltipRev && cached.menuId === menuId && cached.labelledBy === labelledBy) {
      allowed = cached.allowed;
    } else {
      const doc = element.ownerDocument;
      if (doc?.querySelectorAll) {
        const sameId = doc.querySelectorAll(`[id="${escapeAttrSelector(menuId)}"]`);
        const triggers = doc.querySelectorAll(`[id="${escapeAttrSelector(labelledBy)}"]`);
        const controllers = doc.querySelectorAll(`[aria-controls~="${escapeAttrSelector(menuId)}"]`);
        const trigger =
          sameId.length === 1 &&
          sameId[0] === menu &&
          triggers.length === 1 &&
          controllers.length === 1 &&
          triggers[0] === controllers[0]
            ? triggers[0]
            : null;
        allowed = Boolean(trigger && trigger.isConnected && isMenuTriggerAuthorized(trigger));
        menuCache.set(menu, { rev: tooltipRev, allowed, trigger: allowed ? trigger : null, menuId, labelledBy });
      }
    }
    if (!allowed) return null;
    if (
      testId(element) === 'composer-connectors-submenu' ||
      testId(element.parentElement) === 'composer-connectors-submenu'
    ) {
      return connectorsOnMenuSlot;
    }
    return menuSlot;
  }

  function hiDialogModalTestId(dialog) {
    const modalTid = testId(dialog?.children?.[1]?.firstElementChild);
    return modalTid && HI_MODAL_TESTIDS.has(modalTid) ? modalTid : null;
  }

  function hiModalSlot(element, info, textNode = null) {
    const dialog = info.dialogEl;
    if (dialog && !info.hiModal && hiDialogModalTestId(dialog)) {
      if (element.tagName === 'H2' && element.parentElement === dialog.firstElementChild) {
        return modalTitleSlot;
      }
      return null;
    }

    const modal = info.hiModal;
    if (!modal) return null;
    const modalTid = testId(modal);

    if (
      modalTid === 'delete-mcp-modal' ||
      modalTid === 'delete-sidecar-modal' ||
      modalTid === 'plugin-source-caution-modal'
    ) {
      return element === modal.firstElementChild ? modalBodySlot : null;
    }

    if (modalTid === 'delete-skill-modal') {
      return element === modal.firstElementChild ? deleteSkillBodySlot : null;
    }

    if (modalTid === 'plugin-install-conflict-modal') {
      if (element === modal.firstElementChild) return modalBodySlot;
      if (info.conflictCard && element === info.conflictCard.firstElementChild) return conflictCardLabelSlot;
      return null;
    }

    if (modalTid === 'declared-permissions-modal') {
      if (element === modal.firstElementChild) {
        if (!textNode) return permIntroSlot;
        if (textNode.parentElement !== element) return null;
        const nodes = element.childNodes;
        const isForm =
          modal.getAttribute('data-step') === 'form' ||
          (!modal.hasAttribute('data-step') && nodes.length <= 2);
        if (isForm) {
          return textNode === nodes[1] ? permIntroSlot : null;
        }
        if (textNode === nodes[1] || textNode === nodes[4] || textNode === nodes[6]) {
          return null;
        }
        if (
          textNode === nodes[0] ||
          textNode === nodes[2] ||
          textNode === nodes[3] ||
          textNode === nodes[5] ||
          textNode === nodes[7] ||
          textNode === nodes[8]
        ) {
          return permIntroSlot;
        }
        return null;
      }
      if (element.parentElement === modal && element.tagName === 'DIV' && element !== modal.lastElementChild) {
        return permDetailSlot;
      }
      if (
        element.parentElement?.parentElement === modal &&
        element.classList.contains('select-none') &&
        element.classList.contains('text-muted-foreground')
      ) {
        return permDetailSlot;
      }
      if (
        element.parentElement?.parentElement?.parentElement === modal &&
        (element.tagName === 'LABEL' || element.classList.contains('text-muted-foreground')) &&
        !element.classList.contains('font-mono') &&
        !element.closest('[data-testid="declared-permissions-arg"]')
      ) {
        return permDetailSlot;
      }
      if (
        element.tagName === 'SPAN' &&
        element.classList.contains('italic') &&
        element.closest('[data-testid="declared-permissions-arg"]')
      ) {
        return permDetailSlot;
      }
      if (element.parentElement === modal.lastElementChild && element.tagName === 'SPAN') {
        return permDetailSlot;
      }
      const btn = element.closest('button');
      if (btn && modal.lastElementChild?.contains(btn) && !testId(btn)) {
        return modalActionSlot;
      }
      return null;
    }

    if (modalTid === 'customize-sidebar-modal') {
      if (element.tagName === 'H3') return customizeSectionHeadingSlot;
      if (element.tagName === 'SPAN' && element.classList.contains('flex')) {
        const row = up(element, 4);
        const ctrlTid = testId(row?.children?.[1]?.firstElementChild);
        if (ctrlTid && CUSTOMIZE_SIDEBAR_FIXED_TESTIDS.has(ctrlTid)) return strictDictionarySlot;
      }
      return null;
    }

    return null;
  }

  function hiModalAttrFormatter(element, name, info) {
    const dialog = info.dialogEl;
    if (
      dialog &&
      hiDialogModalTestId(dialog) &&
      name === 'aria-label' &&
      element.tagName === 'BUTTON' &&
      element.parentElement === dialog.firstElementChild
    ) {
      return formats.artifactAction;
    }
    return null;
  }

  function swarmTitleElement(element) {
    const tag = element.tagName;
    if ((tag !== 'SPAN' && tag !== 'DIV') || !element.hasAttribute('class')) return false;
    const parent = element.parentElement;
    return tag === 'SPAN'
      ? testId(parent) === 'plugins-submenu-item' && parent.getAttribute('data-sidecar-id') === swarmSidecarId &&
        element.classList.contains('truncate')
      : parent?.tagName === 'BUTTON' && parent.getAttribute('data-tab-id') === swarmTabId &&
        element.classList.contains('whitespace-nowrap');
  }

  function textSlot(element, textNode = null) {
    const info = inspectAncestors(element);
    if (info.hardProtected) return null;
    if (artifactHeaderButton(element, info)) return artifactSlot;
    if (info.artifactView || editable(element)) return null;

    const step = statusButton(element);
    if (step) return statusSlot;
    const header = fileHeader(element, info);
    if (header) {
      const review = element.closest('button[data-testid="changed-files-card-review"]');
      if (review?.parentElement === header) return fileActionSlot;
      return element === header.firstElementChild?.firstElementChild ? summarySlot : null;
    }
    if (element.matches('span[data-screenshot-volatile][data-tooltip-id]')) {
      const bar = feedbackToolbar(info);
      if (bar && up(element, 2) === bar) return timeSlot;
    }
    const permission = permissionSlot(element, info);
    if (permission) return permission;
    if (composerPlaceholder(element, info)) return placeholderSlot;
    if (composerControl(element, info)) return composerSlot;
    if (homeGreeting(element, info)) return homeGreetingSlot;
    const searchStatus = searchStatusSlot(element, info, textNode);
    if (searchStatus) return searchStatus;
    if (!info.inChatBody && !info.inArtifactSidebar && !info.inShortcutNode && swarmTitleElement(element)) return swarmTitleSlot;
    if (info.inChat) return null;

    const overview = overviewSlot(element, info);
    if (overview) return overview;
    if (info.menuEl) {
      if (APP_MENU_TESTIDS.has(testId(info.menuEl)) && !info.inShortcutNode) return appMenuSlot;
      return sidebarMenuItem(element, info) ? sidebarMenuSlot : verifiedMenuSlot(element, info);
    }
    if (info.tooltipEl) return verifiedTooltipSlot(element, info);

    if (info.artifactHeader || info.inArtifactSidebar) return null;
    if (testId(element) === 'settings-search-empty') {
      return queryMessageSlot(element, textNode, 3, settingsEmptySlot);
    }
    const auth = authorizationSlot(element);
    if (auth) return auth;
    if (pluginSectionHeader(element)) return fixedLabelSlot;
    const hiModal = hiModalSlot(element, info, textNode);
    if (hiModal) return hiModal;
    const confirmation = confirmSlot(element, info);
    if (confirmation) return confirmation;
    if (!shellOwner(element, info)) return null;
    return element.matches('[data-screenshot-volatile]') ? timeSlot : shellSlot;
  }

  function attrFormatter(element, name) {
    const info = inspectAncestors(element);
    if (info.hardProtected) return null;
    if (artifactHeaderButton(element, info) && name !== 'placeholder') return formats.artifactAction;
    if (info.artifactView) return null;
    if ((name === 'title' || name === 'aria-label') && !info.inChatBody && !info.inArtifactSidebar &&
        ((element.tagName === 'BUTTON' && element.getAttribute('data-tab-id') === swarmTabId) ||
          swarmTitleElement(element))) return swarmTitle;
    if (info.menuEl || info.tooltipEl) {
      if (name !== 'aria-label' && name !== 'title') return null;
      if (!info.inChat && !info.inArtifactSidebar && APP_MENU_TESTIDS.has(testId(info.menuEl))) return appMenuLabel;
      return sidebarMenuItem(element, info) === element ? sidebarLabel : null;
    }

    if ((name === 'placeholder' || name === 'aria-label') &&
        element.matches(chatSearchInput) && inChatSearch(element, info)) return strictDictionaryFormat;
    if (name !== 'placeholder' && chatSearchButton(element, info)) return strictDictionaryFormat;
    if (name === 'aria-label' && element.tagName === 'UL' &&
        element.parentElement?.matches(chatSearchResults) &&
        !info.inChatBody && !info.inArtifactSidebar && element.closest(chatSearch)) return formats.dictionaryLabel;
    const inputLabel = fixedInputFormatter(element, name, info);
    if (inputLabel) return inputLabel;

    if (name === 'placeholder') {
      if (!element.matches(input)) return null;
      if (inComposer(info)) return shellAttr;
      return !info.inChat && !info.inArtifactSidebar && shellOwner(element, info) ? shellAttr : null;
    }
    if (editable(element)) return null;
    if (feedbackButton(element, info)) return formats.feedback;
    if (statusButton(element) === element) return formats.status;
    if (composerControl(element, info) && element.matches('button, [role="combobox"], [role="switch"]')) return formats.composer;
    if (info.inChat) return null;
    const overview = overviewSlot(element, info);
    if (overview) return strictDictionaryFormat;
    if (info.inArtifactSidebar) return null;
    const hiModalAttr = hiModalAttrFormatter(element, name, info);
    if (hiModalAttr) return hiModalAttr;
    return shellOwner(element, info) ? shellAttr : null;
  }

  return {
    textSlot,
    attrFormatter,
    isProtected,
    shouldPrune,
    shellOwner,
    overviewSlot,
    bumpTooltipRev,
    invalidatePortal,
    getPortalOwner,
    setPortalBlocker,
    statusButton,
    statusCandidate,
    ownsStatusHeader,
    isProtectedRoot: (element) =>
      isHardProtectedNode(element) || element?.getAttribute?.('data-testid') === 'artifact-view',
  };
})();
