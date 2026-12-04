import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

function createMockElement(tagName = "div", id = "") {
  const listeners = {};
  const attrs = {};
  const el = {
    tagName: tagName.toUpperCase(),
    id,
    className: "",
    textContent: "",
    value: "",
    href: "",
    hidden: false,
    disabled: false,
    inert: false,
    dataset: {},
    style: {},
    children: [],
    setAttribute(k, v) {
      attrs[k] = String(v);
    },
    getAttribute(k) {
      return Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null;
    },
    removeAttribute(k) {
      delete attrs[k];
    },
    hasAttribute(k) {
      return Object.prototype.hasOwnProperty.call(attrs, k);
    },
    addEventListener(type, fn) {
      (listeners[type] = listeners[type] || []).push(fn);
    },
    dispatchEvent(evt) {
      for (const fn of listeners[evt.type] || []) fn(evt);
    },
    focus() {},
    appendChild(child) {
      this.children.push(child);
      return child;
    },
    querySelector(sel) {
      return findOne(this, sel);
    },
    querySelectorAll(sel) {
      return findAll(this, sel);
    },
  };
  return el;
}

function matchSelector(el, sel) {
  if (sel.startsWith("#")) return el.id === sel.slice(1);
  if (sel.startsWith(".")) return (el.className || "").split(/\s+/).includes(sel.slice(1));
  return el.tagName.toLowerCase() === sel.toLowerCase();
}

function findAll(root, sel) {
  const out = [];
  if (matchSelector(root, sel)) out.push(root);
  for (const ch of root.children || []) out.push(...findAll(ch, sel));
  return out;
}

function findOne(root, sel) {
  return findAll(root, sel)[0] || null;
}

function buildSourceDrawerDom() {
  const overlay = createMockElement("div", "source-modal");
  overlay.hidden = true;
  const panel = createMockElement("div");
  panel.className = "source-drawer-panel";
  const ids = [
    "drawer-source-id",
    "source-dialog-title",
    "drawer-close-btn",
    "drawer-gate-notice",
    "drawer-lbl-locator",
    "drawer-locator",
    "drawer-lbl-passage",
    "drawer-passage-id",
    "drawer-lbl-jurisdiction",
    "drawer-jurisdiction",
    "drawer-lbl-corpus",
    "drawer-corpus-version",
    "drawer-lbl-status",
    "drawer-review-status",
    "drawer-lbl-excerpt",
    "drawer-excerpt",
    "drawer-copy-btn",
    "drawer-portal-link",
    "drawer-copy-status",
  ];
  for (const id of ids) {
    const tag = id === "drawer-portal-link" ? "a" : id.includes("btn") ? "button" : "span";
    panel.appendChild(createMockElement(tag, id));
  }
  overlay.appendChild(panel);
  return overlay;
}

console.log("=== Task D-05 Usability, Label & Citation-Display Verification ===");

// 1. Issue #36: Referral download labels must advertise JSON and .txt (never PDF)
const origFetch = globalThis.fetch;
const origDoc = globalThis.document;
const origWindow = globalThis.window;

const overlay = buildSourceDrawerDom();
const domById = { "source-modal": overlay };

globalThis.document = {
  documentElement: { lang: "en" },
  activeElement: null,
  body: { appendChild() {} },
  createElement(tag) {
    return createMockElement(tag);
  },
  getElementById(id) {
    return domById[id] || findOne(overlay, `#${id}`) || null;
  },
  querySelectorAll() {
    return [];
  },
  addEventListener() {},
};
globalThis.window = {
  location: { href: "http://127.0.0.1:3000/frontend/screens/referral.html?lang=en", search: "?lang=en" },
  history: { replaceState() {} },
};

try {
  globalThis.fetch = async (url) => {
    const m = url.match(/ui_strings_(en|hi|te)\.json/);
    if (!m) return { ok: false, status: 404 };
    const fp = path.join(repoRoot, "data/translations", `ui_strings_${m[1]}.json`);
    return { ok: true, json: async () => JSON.parse(fs.readFileSync(fp, "utf8")) };
  };

  const i18nMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/i18n.js")).href);
  const drawerMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/source-drawer.js")).href);
  const multiMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/multilingual.js")).href);

  for (const lang of ["en", "hi", "te"]) {
    const dict = await i18nMod.loadStrings(lang);
    const label = i18nMod.t(dict, "referral.download_btn");
    assert.ok(!/pdf/i.test(label), `${lang}: referral.download_btn must not mention PDF (${label})`);
    assert.ok(/json/i.test(label), `${lang}: referral.download_btn must mention JSON (${label})`);
  }
  console.log("[PASS] Issue #36: i18n dictionaries label JSON referral export cleanly across EN/HI/TE without PDF");

  // 2. Unavailable citation drawer must localize all field labels and disable copy
  drawerMod.openSourceDrawer(
    { passage_id: "PASS-002", source_id: "REAL-001", locator: "Section 3(p)", review_status: "pending", text: "Hi text" },
    "hi",
    null,
    { mockMode: true }
  );
  assert.equal(overlay.querySelector("#drawer-copy-btn").disabled, false);

  drawerMod.openUnavailableSourceDrawer("PASS-999", "", "te", null);
  assert.equal(overlay.querySelector("#drawer-lbl-locator").textContent, "నిబంధన స్థానం (Provision Locator)");
  assert.equal(overlay.querySelector("#drawer-lbl-status").textContent, "సమీక్ష స్థితి (Review Status)");
  assert.equal(overlay.querySelector("#drawer-copy-btn").disabled, true);
  assert.equal(overlay.querySelector("#drawer-copy-status").textContent, "");
  assert.equal(overlay.querySelector("#drawer-portal-link").getAttribute("aria-disabled"), "true");

  drawerMod.openUnavailableSourceDrawer("PASS-999", "", "hi", null);
  assert.equal(overlay.querySelector("#drawer-lbl-locator").textContent, "प्रावधान स्थान (Locator)");
  assert.equal(overlay.querySelector("#drawer-lbl-excerpt").textContent, "उद्धृत अंश");
  console.log("[PASS] Source drawer localizes unavailable-citation labels in TE/HI and disables stale copy");

  // 3. Partial SourceRecord / pending-activation status handling in drawer & evidence card
  drawerMod.openSourceDrawer(
    { source_id: "MOCK-SRC-001", topic: "synthetic_topic_a", title: "Sample Source", official_url: "https://example.invalid/x" },
    "en",
    null,
    { mockMode: true }
  );
  assert.equal(overlay.querySelector("#drawer-passage-id").textContent, "—");
  assert.equal(overlay.querySelector("#drawer-jurisdiction").textContent, "Topic: synthetic_topic_a");
  assert.equal(overlay.querySelector("#drawer-portal-link").getAttribute("aria-disabled"), "true");

  const card = multiMod.createEvidenceCard({ review_status: "reviewed_t02_pending_activation" }, "te");
  const statusSpan = findOne(card, ".evidence-status-badge");
  assert.equal(card.getAttribute("data-passage-id"), "—");
  assert.equal(statusSpan.textContent, "ప్రదర్శన మాత్రమే - యాక్టివేషన్ పెండింగ్ (Pending)");
  console.log("[PASS] Source drawer & evidence card safely render partial SourceRecord and T-02 pending status");

  console.log("SUCCESS: All D-05 label, citation-display, and drawer localization checks passed.");
} finally {
  globalThis.fetch = origFetch;
  globalThis.document = origDoc;
  globalThis.window = origWindow;
}
