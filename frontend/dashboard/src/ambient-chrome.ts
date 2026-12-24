export const KIOSK_STYLE_ID = "smarthome-tv-kiosk-css";

const DOCUMENT_CHROME_CSS = `
  app-header,
  ha-top-app-bar-fixed,
  .header,
  sl-tab-group,
  hui-sections-view::part(header),
  notification-manager,
  ha-toast,
  mwc-snackbar,
  ha-connection-status,
  ha-notification-manager {
    display: none !important;
    height: 0 !important;
    min-height: 0 !important;
    max-height: 0 !important;
    opacity: 0 !important;
    visibility: hidden !important;
    pointer-events: none !important;
  }
  body,
  home-assistant {
    background: oklch(0.11 0.02 260) !important;
  }
`;

const SHADOW_CHROME_CSS = `
  :host {
    --header-height: 0px !important;
    --mdc-top-app-bar-height: 0px !important;
  }
  app-header,
  ha-top-app-bar-fixed,
  .header,
  sl-tab-group,
  hui-sections-view::part(header),
  notification-manager,
  ha-toast,
  mwc-snackbar,
  ha-connection-status,
  ha-notification-manager {
    display: none !important;
    height: 0 !important;
    min-height: 0 !important;
    max-height: 0 !important;
    opacity: 0 !important;
    visibility: hidden !important;
    pointer-events: none !important;
  }
  #view,
  .view-container {
    min-height: 100vh !important;
    height: 100vh !important;
    padding-top: 0 !important;
    margin-top: 0 !important;
  }
  home-assistant,
  home-assistant-main,
  ha-panel-lovelace,
  hui-root {
    background: oklch(0.11 0.02 260) !important;
  }
`;

const SHELL_SELECTORS = [
  "home-assistant",
  "home-assistant-main",
  "ha-panel-lovelace",
  "hui-root",
  "notification-manager",
  "ha-notification-manager",
];

const injectedStyles = new Map<Node, HTMLStyleElement>();
let activeRefCount = 0;

export function isEditMode(search = typeof window !== "undefined" ? window.location?.search ?? "" : ""): boolean {
  if (!search) return false;
  try {
    const params = new URLSearchParams(search);
    if (!params.has("edit")) return false;
    return params.get("edit") !== "0";
  } catch {
    return search.includes("edit=1");
  }
}

function isDocumentNode(node: Node): node is Document {
  return node.nodeType === 9;
}

function isShadowRootNode(node: Node | null | undefined): node is ShadowRoot {
  return Boolean(node && node.nodeType === 11 && "host" in node);
}

export function isInPanelView(el: Element | null): boolean {
  let node: Node | null = el;
  let depth = 0;
  while (node && depth < 16) {
    if (node.nodeType === 1) {
      const tag = (node as Element).tagName.toLowerCase();
      if (tag === "hui-panel-view") return true;
      if (tag === "hui-sections-view" || tag === "hui-masonry-view") return false;
    }
    const root = node.getRootNode?.();
    if (isShadowRootNode(root)) {
      node = root.host;
    } else {
      node = node.parentNode;
    }
    depth += 1;
  }
  return false;
}

function injectStyle(target: Document | ShadowRoot, cssText: string): void {
  try {
    const existing = target.querySelector(`#${KIOSK_STYLE_ID}`);
    if (existing && existing.tagName.toLowerCase() === "style") {
      injectedStyles.set(target, existing as HTMLStyleElement);
      return;
    }
    const isDoc = isDocumentNode(target);
    const doc = isDoc ? target : target.ownerDocument ?? document;
    const style = doc.createElement("style");
    style.id = KIOSK_STYLE_ID;
    style.textContent = cssText;
    const mountPoint = isDoc ? target.head ?? target.documentElement : target;
    if (!mountPoint) return;
    mountPoint.appendChild(style);
    injectedStyles.set(target, style);
  } catch {
    // Ignore cross-origin or detached DOM errors.
  }
}

function walkAndInject(root: Document | ShadowRoot, visited: Set<Node>, depth: number): void {
  if (depth > 8 || visited.has(root)) return;
  visited.add(root);

  if (isDocumentNode(root)) {
    injectStyle(root, DOCUMENT_CHROME_CSS);
  } else {
    injectStyle(root, SHADOW_CHROME_CSS);
  }

  for (const selector of SHELL_SELECTORS) {
    let nodes: NodeListOf<Element>;
    try {
      nodes = root.querySelectorAll(selector);
    } catch {
      continue;
    }
    for (const el of Array.from(nodes)) {
      if (el.shadowRoot) {
        walkAndInject(el.shadowRoot, visited, depth + 1);
      }
    }
  }

  const extraContainers = ["partial-panel-resolver", "ha-drawer", "hui-view"];
  for (const selector of extraContainers) {
    let nodes: NodeListOf<Element>;
    try {
      nodes = root.querySelectorAll(selector);
    } catch {
      continue;
    }
    for (const el of Array.from(nodes)) {
      if (el.shadowRoot) {
        walkAndInject(el.shadowRoot, visited, depth + 1);
      }
    }
  }
}

export function hideHaChrome(doc: Document = document): boolean {
  if (isEditMode(doc.defaultView?.location?.search ?? "")) {
    restoreHaChrome();
    return false;
  }
  const visited = new Set<Node>();
  walkAndInject(doc, visited, 0);
  return true;
}

export function acquireHaChromeHiding(doc: Document = document): () => void {
  if (isEditMode(doc.defaultView?.location?.search ?? "")) {
    return () => {};
  }
  activeRefCount += 1;
  hideHaChrome(doc);

  let retries = 0;
  const maxRetries = 12;
  const retryTimer = window.setInterval(() => {
    retries += 1;
    if (isEditMode(doc.defaultView?.location?.search ?? "")) {
      restoreHaChrome();
      window.clearInterval(retryTimer);
      return;
    }
    hideHaChrome(doc);
    if (retries >= maxRetries) {
      window.clearInterval(retryTimer);
    }
  }, 500);

  let observer: MutationObserver | undefined;
  if (typeof MutationObserver !== "undefined" && doc.body) {
    observer = new MutationObserver(() => {
      if (!isEditMode(doc.defaultView?.location?.search ?? "")) {
        hideHaChrome(doc);
      }
    });
    observer.observe(doc.body, { childList: true, subtree: true });
    window.setTimeout(() => observer?.disconnect(), 10000);
  }

  let released = false;
  return () => {
    if (released) return;
    released = true;
    window.clearInterval(retryTimer);
    observer?.disconnect();
    activeRefCount = Math.max(0, activeRefCount - 1);
    if (activeRefCount === 0) {
      restoreHaChrome();
    }
  };
}

export function restoreHaChrome(): void {
  for (const [, styleEl] of injectedStyles) {
    try {
      styleEl.remove();
    } catch {
      // Ignore already-detached nodes.
    }
  }
  injectedStyles.clear();
  try {
    document.getElementById(KIOSK_STYLE_ID)?.remove();
  } catch {
    // Ignore errors in non-browser contexts.
  }
}
