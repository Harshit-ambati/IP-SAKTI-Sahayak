import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import assert from "node:assert/strict";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");
const answerHtmlPath = path.join(repoRoot, "frontend/screens/answer.html");

class MockClassList {
  constructor(el) {
    this.el = el;
  }
  _set() {
    return new Set((this.el.className || "").split(/\s+/).filter(Boolean));
  }
  _save(set) {
    this.el.className = [...set].join(" ");
  }
  add(...names) {
    const s = this._set();
    names.forEach((n) => s.add(n));
    this._save(s);
  }
  remove(...names) {
    const s = this._set();
    names.forEach((n) => s.delete(n));
    this._save(s);
  }
  toggle(name, force) {
    const s = this._set();
    const shouldAdd = force === undefined ? !s.has(name) : Boolean(force);
    if (shouldAdd) s.add(name);
    else s.delete(name);
    this._save(s);
  }
}

function createMockElement(tagName, id = "") {
  const el = {
    tagName: String(tagName || "div").toUpperCase(),
    id,
    className: "",
    hidden: false,
    disabled: false,
    value: "",
    href: "",
    title: "",
    textContent: "",
    _innerHTML: "",
    attributes: {},
    children: [],
    listeners: {},
    setAttribute(k, v) {
      this.attributes[k] = String(v);
      if (k === "hidden") this.hidden = true;
    },
    getAttribute(k) {
      return this.attributes[k];
    },
    removeAttribute(k) {
      delete this.attributes[k];
      if (k === "hidden") this.hidden = false;
    },
    appendChild(child) {
      this.children.push(child);
      return child;
    },
    addEventListener(type, fn) {
      this.listeners[type] = this.listeners[type] || [];
      this.listeners[type].push(fn);
    },
    click() {
      if (typeof this.onclick === "function") this.onclick({ currentTarget: this });
      for (const fn of this.listeners.click || []) fn({ currentTarget: this });
    },
  };
  Object.defineProperty(el, "innerHTML", {
    get() {
      return this._innerHTML;
    },
    set(val) {
      this._innerHTML = String(val ?? "");
      if (this._innerHTML === "") this.children = [];
    },
  });
  el.classList = new MockClassList(el);
  return el;
}

function collectNodeText(node) {
  if (!node) return "";
  return [
    node.textContent || "",
    node._innerHTML || "",
    ...(node.children || []).map(collectNodeText),
  ].join(" ");
}

function createDomHarness(answerHtml, uiLang, mockResponse) {
  const elementsById = {};
  const tagByIdRe = /<([a-zA-Z0-9-]+)\b[^>]*\bid="([^"]+)"([^>]*)>/g;
  let match;
  while ((match = tagByIdRe.exec(answerHtml)) !== null) {
    const [, tag, id, attrs] = match;
    const el = createMockElement(tag, id);
    if (/\bhidden\b/.test(attrs)) el.hidden = true;
    elementsById[id] = el;
  }

  const navMatch = answerHtml.match(/<nav\s+class="site-nav"[^>]*>([\s\S]*?)<\/nav>/);
  const navLinks = [];
  if (navMatch) {
    const linkRe = /<a\b([^>]*)>([\s\S]*?)<\/a>/g;
    let mLink;
    while ((mLink = linkRe.exec(navMatch[1])) !== null) {
      const attrs = mLink[1];
      const text = mLink[2].trim();
      const hrefM = attrs.match(/\bhref="([^"]+)"/);
      const i18nM = attrs.match(/\bdata-i18n="([^"]+)"/);
      const aEl = createMockElement("a");
      if (hrefM) {
        aEl.href = hrefM[1];
        aEl.setAttribute("href", hrefM[1]);
      }
      if (i18nM) aEl.setAttribute("data-i18n", i18nM[1]);
      aEl.textContent = text;
      navLinks.push(aEl);
    }
  }

  const documentElement = createMockElement("html");
  const documentMock = {
    documentElement,
    getElementById(id) {
      if (!elementsById[id]) {
        elementsById[id] = createMockElement("div", id);
      }
      return elementsById[id];
    },
    querySelectorAll(selector) {
      if (selector === ".site-nav a") return navLinks;
      return [];
    },
    createElement(tag) {
      return createMockElement(tag);
    },
  };

  const sessionMap = new Map();
  sessionMap.set(
    "sakti_answer_ctx",
    JSON.stringify({
      query: "Test formulation classification query",
      jurisdiction: mockResponse.jurisdiction || "India",
      language: uiLang,
      intakePayload: {
        formulation_title: "Test Churna",
        ingredients: ["Herb A"],
        jurisdiction: mockResponse.jurisdiction || "India",
        language: uiLang,
      },
    })
  );

  const storageMock = {
    getItem(k) {
      return sessionMap.has(k) ? sessionMap.get(k) : null;
    },
    setItem(k, v) {
      sessionMap.set(k, String(v));
    },
    removeItem(k) {
      sessionMap.delete(k);
    },
  };

  const windowListeners = {};
  const windowMock = {
    location: {
      href: `http://127.0.0.1:3000/screens/answer.html?lang=${encodeURIComponent(uiLang)}`,
      search: `?lang=${encodeURIComponent(uiLang)}`,
    },
    history: {
      replaceState(_state, _title, nextUrl) {
        if (nextUrl) windowMock.location.href = String(nextUrl);
      },
    },
    addEventListener(type, fn) {
      windowListeners[type] = windowListeners[type] || [];
      windowListeners[type].push(fn);
    },
    dispatchEvent() {},
  };

  const fetchMock = async () => ({
    ok: true,
    status: 200,
    async json() {
      return structuredClone(mockResponse);
    },
    async text() {
      return JSON.stringify(mockResponse);
    },
  });

  return { elementsById, navLinks, documentMock, windowMock, storageMock, fetchMock, sessionMap };
}

async function runAnswerScreenScenario({ uiLang, response, afterLoad = null }) {
  const answerHtml = fs.readFileSync(answerHtmlPath, "utf8");
  const scriptMatch = answerHtml.match(/<script type="module">([\s\S]*?)<\/script>/);
  assert.ok(scriptMatch, "Could not locate <script type=\"module\"> in answer.html");

  const jsDirUrl = pathToFileURL(path.join(repoRoot, "frontend/js")).href + "/";
  const rewrittenScript = scriptMatch[1].replace(
    /from\s+["']\.\.\/js\/([^"']+)["']/g,
    (_m, file) => `from "${jsDirUrl}${file}"`
  );

  const harness = createDomHarness(answerHtml, uiLang, response);
  const prev = {
    document: globalThis.document,
    window: globalThis.window,
    sessionStorage: globalThis.sessionStorage,
    fetch: globalThis.fetch,
    CustomEvent: globalThis.CustomEvent,
  };

  globalThis.document = harness.documentMock;
  globalThis.window = harness.windowMock;
  globalThis.sessionStorage = harness.storageMock;
  globalThis.fetch = harness.fetchMock;
  globalThis.CustomEvent = class CustomEvent {
    constructor(type, init = {}) {
      this.type = type;
      this.detail = init.detail;
    }
  };

  const tmpFile = path.join(
    os.tmpdir(),
    `answer-screen-test-${process.pid}-${Date.now()}-${Math.random().toString(16).slice(2)}.mjs`
  );
  fs.writeFileSync(tmpFile, rewrittenScript, "utf8");

  try {
    await import(pathToFileURL(tmpFile).href);
    if (afterLoad) {
      await afterLoad(harness);
    }
    return harness;
  } finally {
    fs.rmSync(tmpFile, { force: true });
    globalThis.document = prev.document;
    globalThis.window = prev.window;
    globalThis.sessionStorage = prev.sessionStorage;
    globalThis.fetch = prev.fetch;
    globalThis.CustomEvent = prev.CustomEvent;
  }
}

console.log("=== Task D-04 Direct answer.html Fallback & Suppression Verification ===");

// 1. Unsupported language ('fr') with UI in 'en' and NO English fallback: both summary & claims suppressed
{
  const unreviewedSummary = "Resume juridique non examine en francais.";
  const unreviewedClaim = "Revendication juridique non examinee en francais.";
  const { elementsById, sessionMap } = await runAnswerScreenScenario({
    uiLang: "en",
    response: {
      status: "answered",
      jurisdiction: "India",
      language: "fr",
      provisional_class: "classical_generic",
      answer_text: unreviewedSummary,
      claims: [{ claim_id: "C1", claim_text: unreviewedClaim, evidence_ids: ["PASS-002"] }],
      limitations: ["Test limitation"],
      corpus_version: "1.0.0",
      model_version: "1.0.0",
    },
  });

  assert.equal(sessionMap.has("sakti_answer_ctx"), false, "sakti_answer_ctx must be cleared immediately");
  assert.equal(elementsById["unreviewed-translation-banner"].hidden, false, "Uncertainty banner must be visible for unsupported 'fr'");
  assert.ok(elementsById["unreviewed-translation-text"].textContent.includes("'fr'"));
  assert.equal(elementsById["answer-text-card"].getAttribute("data-fallback-mode"), "suppressed");
  assert.equal(elementsById["claims-container"].getAttribute("data-fallback-mode"), "suppressed");
  assert.ok(!collectNodeText(elementsById["answer-text"]).includes(unreviewedSummary), "Unreviewed 'fr' answer_text leaked into #answer-text");
  assert.ok(!collectNodeText(elementsById["claims-container"]).includes(unreviewedClaim), "Unreviewed 'fr' claim leaked into #claims-container");
  console.log("[PASS] Scenario 1: Unsupported 'fr' response suppresses both answer_text and claims when English fallback is absent");
}

// 2. Unsupported language ('fr') WITH verified English fallback: both summary & claims render original English content
{
  const unreviewedSummary = "Resume juridique non examine en francais.";
  const unreviewedClaim = "Revendication juridique non examinee en francais.";
  const englishSummary = "Verified original English summary for fallback.";
  const englishClaim = "Verified original English claim under Section 3(a).";
  const { elementsById } = await runAnswerScreenScenario({
    uiLang: "te",
    response: {
      status: "answered",
      jurisdiction: "India",
      language: "fr",
      provisional_class: "classical_generic",
      answer_text: unreviewedSummary,
      claims: [{ claim_id: "C1", claim_text: unreviewedClaim, evidence_ids: ["PASS-009"] }],
      limitations: ["Test limitation"],
      english_fallback: {
        language: "en",
        answer_text: englishSummary,
        claims: [{ claim_id: "C1", claim_text: englishClaim, evidence_ids: ["PASS-009"] }],
      },
      corpus_version: "1.0.0",
      model_version: "1.0.0",
    },
  });

  assert.equal(elementsById["unreviewed-translation-banner"].hidden, false);
  assert.equal(elementsById["answer-text-card"].getAttribute("data-fallback-mode"), "english");
  assert.equal(elementsById["claims-container"].getAttribute("data-fallback-mode"), "english");
  assert.equal(elementsById["answer-text"].getAttribute("lang"), "en");
  assert.ok(collectNodeText(elementsById["answer-text"]).includes(englishSummary));
  assert.ok(!collectNodeText(elementsById["answer-text"]).includes(unreviewedSummary));
  assert.ok(collectNodeText(elementsById["claims-container"]).includes(englishClaim));
  assert.ok(!collectNodeText(elementsById["claims-container"]).includes(unreviewedClaim));
  console.log("[PASS] Scenario 2: Unsupported 'fr' response displays English summary & claims when english_fallback is available");
}

// 3. Unreviewed Telugu ('te') dynamic translation WITHOUT English fallback: suppresses both summary & claims
{
  const unreviewedTeSummary = "సమీక్షించని తెలుగు సారాంశం లీక్ కాకూడదు.";
  const unreviewedTeClaim = "సమీక్షించని తెలుగు వాక్యం లీక్ కాకూడదు.";
  const { elementsById } = await runAnswerScreenScenario({
    uiLang: "te",
    response: {
      status: "answered",
      jurisdiction: "India",
      language: "te",
      provisional_class: "patent_proprietary",
      unreviewed_dynamic_translation: true,
      answer_text: unreviewedTeSummary,
      claims: [{ claim_id: "C2", claim_text: unreviewedTeClaim, evidence_ids: ["PASS-013"] }],
      limitations: ["Test limitation"],
      corpus_version: "1.0.0",
      model_version: "1.0.0",
    },
  });

  assert.equal(elementsById["unreviewed-translation-banner"].hidden, false);
  assert.equal(elementsById["answer-text-card"].getAttribute("data-fallback-mode"), "suppressed");
  assert.equal(elementsById["claims-container"].getAttribute("data-fallback-mode"), "suppressed");
  assert.ok(!collectNodeText(elementsById["answer-text"]).includes(unreviewedTeSummary));
  assert.ok(!collectNodeText(elementsById["claims-container"]).includes(unreviewedTeClaim));
  console.log("[PASS] Scenario 3: Unreviewed 'te' dynamic response suppresses both answer_text and claims without English fallback");
}

// 4. Clarify/Abstain status with unsupported 'fr' answer_text suppresses unreviewed #abstain-desc
{
  const unreviewedClarify = "Demande de clarification non examinee en francais.";
  const { elementsById } = await runAnswerScreenScenario({
    uiLang: "en",
    response: {
      status: "clarify",
      jurisdiction: "India",
      language: "fr",
      answer_text: unreviewedClarify,
      claims: [],
      limitations: ["Missing classical treatise"],
      corpus_version: "1.0.0",
      model_version: "1.0.0",
    },
  });

  assert.equal(elementsById["screen-abstain"].hidden, false);
  assert.equal(elementsById["unreviewed-translation-banner"].hidden, false);
  assert.ok(!collectNodeText(elementsById["abstain-desc"]).includes(unreviewedClarify), "Unreviewed clarify text leaked into #abstain-desc");
  console.log("[PASS] Scenario 4: Clarify/Abstain state suppresses unreviewed #abstain-desc under unsupported language");
}

// 5. Normal reviewed Telugu ('te') response renders summary and claims without fallback banner
{
  const reviewedTeSummary = "సమీక్షించబడిన తెలుగు సారాంశం.";
  const reviewedTeClaim = "సమీక్షించబడిన తెలుగు వాక్యం.";
  const { elementsById } = await runAnswerScreenScenario({
    uiLang: "te",
    response: {
      status: "answered",
      jurisdiction: "India",
      language: "te",
      provisional_class: "classical_generic",
      unreviewed_dynamic_translation: false,
      answer_text: reviewedTeSummary,
      claims: [{ claim_id: "C3", claim_text: reviewedTeClaim, evidence_ids: ["PASS-002"] }],
      limitations: ["Cited corpus passages carry review_status pending."],
      corpus_version: "1.0.0",
      model_version: "1.0.0",
    },
  });

  assert.equal(elementsById["unreviewed-translation-banner"].hidden, true);
  assert.ok(collectNodeText(elementsById["answer-text"]).includes(reviewedTeSummary));
  assert.ok(collectNodeText(elementsById["claims-container"]).includes(reviewedTeClaim));
  console.log("[PASS] Scenario 5: Reviewed Telugu response renders summary & claims normally with fallback banner hidden");
}

// 6. Referral button & .site-nav links preserve ?lang=hi and ?lang=te (including switch from en -> te)
{
  for (const targetLang of ["hi", "te"]) {
    const { navLinks, windowMock, sessionMap } = await runAnswerScreenScenario({
      uiLang: "en",
      response: {
        status: "answered",
        jurisdiction: "India",
        language: "en",
        provisional_class: "classical_generic",
        answer_text: "Reviewed English summary.",
        claims: [{ claim_id: "C4", claim_text: "Verified claim.", evidence_ids: ["PASS-002"] }],
        limitations: ["Cited corpus passages carry review_status pending."],
        corpus_version: "1.0.0",
        model_version: "1.0.0",
      },
      async afterLoad({ elementsById }) {
        const langSelect = elementsById["lang-select"];
        langSelect.value = targetLang;
        for (const fn of langSelect.listeners.change || []) {
          await fn({ target: langSelect, currentTarget: langSelect });
        }
        elementsById["referral-btn"].click();
      },
    });

    const srcLink = navLinks.find((a) => String(a.href).includes("sources.html"));
    const refLink = navLinks.find((a) => String(a.href).includes("referral.html"));
    assert.ok(srcLink && srcLink.href.endsWith(`sources.html?lang=${targetLang}`), `Expected sources.html?lang=${targetLang}, got ${srcLink?.href}`);
    assert.ok(refLink && refLink.href.endsWith(`referral.html?lang=${targetLang}`), `Expected referral.html?lang=${targetLang}, got ${refLink?.href}`);
    assert.ok(
      windowMock.location.href.endsWith(`referral.html?lang=${targetLang}`),
      `Clicking #referral-btn must navigate to referral.html?lang=${targetLang}, got ${windowMock.location.href}`
    );
    const savedRefCtx = JSON.parse(sessionMap.get("sakti_referral_ctx") || "{}");
    assert.equal(savedRefCtx?.intakePayload?.language, targetLang, "sakti_referral_ctx must carry switched language");
  }
  console.log("[PASS] Scenario 6: Answer referral button and nav links preserve ?lang=hi and ?lang=te");
}

console.log("SUCCESS: All direct answer.html fallback & suppression tests passed.");
