import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import assert from "node:assert/strict";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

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
    options: [],
    setAttribute(k, v) {
      this.attributes[k] = String(v);
      if (k === "hidden") this.hidden = true;
      if (k === "href") this.href = String(v);
    },
    getAttribute(k) {
      if (k === "href" && !this.attributes.href && this.href) return this.href;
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
    querySelector(selector) {
      return this.querySelectorAll(selector)[0] || null;
    },
    querySelectorAll(selector) {
      if (selector === 'option[value="ALL"]') {
        return this.options.filter((opt) => opt.value === "ALL");
      }
      if (selector === "button") {
        return this.children.filter((ch) => ch.tagName === "BUTTON");
      }
      return [];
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
      if (this._innerHTML === "") {
        this.children = [];
      } else if (/<button\b/i.test(this._innerHTML)) {
        const btn = createMockElement("button");
        this.children = [btn];
      }
    },
  });
  el.classList = new MockClassList(el);
  return el;
}

function parseAnchorElements(html) {
  const anchors = [];
  const aRe = /<a\b([^>]*)>([\s\S]*?)<\/a>/g;
  let m;
  while ((m = aRe.exec(html)) !== null) {
    const attrs = m[1];
    const idM = attrs.match(/\bid="([^"]+)"/);
    const hrefM = attrs.match(/\bhref="([^"]+)"/);
    const i18nM = attrs.match(/\bdata-i18n="([^"]+)"/);
    const preserveM = attrs.match(/\bdata-preserve-lang="([^"]+)"/);
    const clsM = attrs.match(/\bclass="([^"]+)"/);
    const el = createMockElement("a", idM ? idM[1] : "");
    if (hrefM) {
      el.href = hrefM[1];
      el.attributes.href = hrefM[1];
    }
    if (i18nM) el.attributes["data-i18n"] = i18nM[1];
    if (preserveM) el.attributes["data-preserve-lang"] = preserveM[1];
    if (clsM) el.className = clsM[1];
    el.textContent = m[2].trim();
    anchors.push(el);
  }
  return anchors;
}

function createScreenHarness(screenName, relativeUrl, initialSession = {}, apiAnswerOverride = null) {
  const htmlPath = path.join(repoRoot, "frontend/screens", screenName);
  const html = fs.readFileSync(htmlPath, "utf8");
  const elementsById = {};
  const i18nElements = [];
  const placeholderElements = [];

  const tagRe = /<([a-zA-Z0-9-]+)\b([^>]*)>/g;
  let match;
  while ((match = tagRe.exec(html)) !== null) {
    const [, tag, attrs] = match;
    const idM = attrs.match(/\bid="([^"]+)"/);
    const i18nM = attrs.match(/\bdata-i18n="([^"]+)"/);
    const phM = attrs.match(/\bdata-i18n-placeholder="([^"]+)"/);
    const hrefM = attrs.match(/\bhref="([^"]+)"/);
    const preserveM = attrs.match(/\bdata-preserve-lang="([^"]+)"/);

    if (!idM && !i18nM && !phM) continue;
    const el = idM && elementsById[idM[1]] ? elementsById[idM[1]] : createMockElement(tag, idM ? idM[1] : "");
    if (/\bhidden\b/.test(attrs)) el.hidden = true;
    if (i18nM) {
      el.attributes["data-i18n"] = i18nM[1];
      i18nElements.push(el);
    }
    if (phM) {
      el.attributes["data-i18n-placeholder"] = phM[1];
      placeholderElements.push(el);
    }
    if (hrefM) {
      el.href = hrefM[1];
      el.attributes.href = hrefM[1];
    }
    if (preserveM) el.attributes["data-preserve-lang"] = preserveM[1];
    if (idM) elementsById[idM[1]] = el;
  }

  if (elementsById["jur-filter"]) {
    const allOpt = createMockElement("option");
    allOpt.value = "ALL";
    allOpt.textContent = "All";
    elementsById["jur-filter"].value = "ALL";
    elementsById["jur-filter"].options.push(allOpt);
  }

  const navMatch = html.match(/<nav\s+class="site-nav"[^>]*>([\s\S]*?)<\/nav>/);
  const navLinks = navMatch ? parseAnchorElements(navMatch[1]) : [];
  for (const nl of navLinks) {
    if (nl.attributes["data-i18n"] && !i18nElements.includes(nl)) {
      i18nElements.push(nl);
    }
  }
  const preserveLinks = Object.values(elementsById).filter(
    (el) => el.attributes["data-preserve-lang"] === "true"
  );

  const documentElement = createMockElement("html");
  documentElement.lang = "en";

  const documentMock = {
    documentElement,
    listeners: {},
    addEventListener(type, fn) {
      this.listeners[type] = this.listeners[type] || [];
      this.listeners[type].push(fn);
    },
    getElementById(id) {
      if (!elementsById[id]) elementsById[id] = createMockElement("div", id);
      return elementsById[id];
    },
    querySelectorAll(selector) {
      if (selector === ".site-nav a") return navLinks;
      if (selector === '.site-nav a[href], a[data-preserve-lang="true"][href]') {
        return [...navLinks, ...preserveLinks];
      }
      if (selector === "[data-i18n]") return i18nElements;
      if (selector === "[data-i18n-placeholder]") return placeholderElements;
      return [];
    },
    createElement(tag) {
      return createMockElement(tag);
    },
  };

  const sessionMap = new Map(Object.entries(initialSession));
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

  // These are fixture-only screen tests. A-04 defaults to the live API;
  // select fixture mode explicitly instead of relying on the adapter default.
  sessionMap.set("sakti_mock_mode", "1");
  const parsedUrl = new URL(relativeUrl, "http://127.0.0.1:8000/frontend/screens/");
  const windowMock = {
    location: {
      href: parsedUrl.toString(),
      search: parsedUrl.search,
    },
    history: {
      replaceState(_s, _t, nextUrl) {
        if (!nextUrl) return;
        const nextParsed = new URL(String(nextUrl), windowMock.location.href);
        windowMock.location.href = nextParsed.toString();
        windowMock.location.search = nextParsed.search;
      },
    },
    addEventListener() {},
    dispatchEvent() {},
  };

  const fetchMock = async (reqUrl) => {
    const cleanUrl = String(reqUrl).split("?")[0];
    if (apiAnswerOverride && (cleanUrl.includes("/api/v1/answer") || cleanUrl.includes("mocks/answer"))) {
      return {
        ok: true,
        status: 200,
        async json() {
          return structuredClone(apiAnswerOverride);
        },
        async text() {
          return JSON.stringify(apiAnswerOverride);
        },
      };
    }
    const relFromFrontend = cleanUrl.startsWith("../")
      ? path.resolve(repoRoot, "frontend/screens", cleanUrl)
      : path.resolve(repoRoot, cleanUrl.replace(/^\/+/, ""));
    if (fs.existsSync(relFromFrontend)) {
      const text = fs.readFileSync(relFromFrontend, "utf8");
      return {
        ok: true,
        status: 200,
        async json() {
          return JSON.parse(text);
        },
        async text() {
          return text;
        },
      };
    }
    return {
      ok: false,
      status: 404,
      async json() {
        return {};
      },
      async text() {
        return "";
      },
    };
  };

  return { html, elementsById, navLinks, preserveLinks, documentMock, windowMock, storageMock, fetchMock, sessionMap };
}

async function runScreen(screenName, relativeUrl, initialSession = {}, afterLoad = null, apiAnswerOverride = null) {
  const harness = createScreenHarness(screenName, relativeUrl, initialSession, apiAnswerOverride);
  const scriptMatch = harness.html.match(/<script type="module">([\s\S]*?)<\/script>/);
  assert.ok(scriptMatch, `Missing <script type="module"> in ${screenName}`);

  const jsDirUrl = pathToFileURL(path.join(repoRoot, "frontend/js")).href + "/";
  const rewritten = scriptMatch[1].replace(
    /from\s+["']\.\.\/js\/([^"']+)["']/g,
    (_m, file) => `from "${jsDirUrl}${file}?bust=${Date.now()}-${Math.random().toString(16).slice(2)}"`
  );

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
    `roundtrip-${screenName}-${process.pid}-${Date.now()}-${Math.random().toString(16).slice(2)}.mjs`
  );
  fs.writeFileSync(tmpFile, rewritten, "utf8");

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

console.log("=== Task D-04 Language Persistence Round-Trip & Referral Regression Tests ===");

for (const lang of ["hi", "te"]) {
  // 1. Clean-session Answer -> Sources -> Answer round trip via .site-nav links
  const answerCtx = JSON.stringify({
    query: "Verify classical ashwagandha tablet guidance",
    jurisdiction: "India",
    language: lang,
    intakePayload: {
      formulation_title: "Classical Ashwagandha Tablet",
      ingredients: ["Withania somnifera"],
      jurisdiction: "India",
      language: lang,
    },
  });

  const ansHarness = await runScreen("answer.html", `/frontend/screens/answer.html?lang=${lang}`, {
    sakti_answer_ctx: answerCtx,
  });
  const toSourcesHref = ansHarness.navLinks.find((a) => a.href.includes("sources.html"))?.href;
  assert.equal(toSourcesHref, `/frontend/screens/sources.html?lang=${lang}`, `Answer nav link to sources must carry ?lang=${lang}`);

  // Clean session: empty sessionStorage (no sakti_lang stored)
  const srcHarness = await runScreen("sources.html", toSourcesHref, {});
  assert.equal(srcHarness.documentMock.documentElement.lang, lang, `sources.html must honor ?lang=${lang} in clean session`);
  assert.equal(srcHarness.elementsById["lang-select"].value, lang, `sources.html #lang-select must select ${lang}`);
  assert.ok(
    srcHarness.elementsById["synthetic-banner"].textContent.includes("SYNTHETIC SAMPLE DATA"),
    `sources.html #synthetic-banner must retain explicit synthetic-data warning in ${lang}`
  );
  assert.ok(
    !srcHarness.elementsById["synthetic-banner"].textContent.includes("Informational guidance only"),
    `sources.html #synthetic-banner must not be replaced by generic disclaimer in ${lang}`
  );
  assert.equal(
    new URL(srcHarness.windowMock.location.href).searchParams.get("lang"),
    lang,
    `sources.html URL must retain ?lang=${lang}`
  );
  assert.equal(
    srcHarness.elementsById["regional-review-notice"].hidden,
    lang !== "te",
    `sources.html regional review notice visibility mismatch for ${lang}`
  );
  const backToAnswerFromSources = srcHarness.navLinks.find((a) => a.href.includes("answer.html"))?.href;
  assert.equal(
    backToAnswerFromSources,
    `/frontend/screens/answer.html?lang=${lang}`,
    `sources.html round-trip nav link to answer.html must carry ?lang=${lang}`
  );

  // Return from Sources -> Answer in a clean session (only URL ?lang=, no sakti_answer_ctx / no sakti_lang)
  const ansReturnHarness = await runScreen("answer.html", backToAnswerFromSources, {});
  assert.equal(ansReturnHarness.documentMock.documentElement.lang, lang, `Round-trip back to answer.html must keep ${lang}`);
  assert.equal(ansReturnHarness.elementsById["lang-select"].value, lang);
  assert.equal(
    ansReturnHarness.navLinks.find((a) => a.href.includes("referral.html"))?.href,
    `/frontend/screens/referral.html?lang=${lang}`
  );
  console.log(`[PASS] Clean-session Answer -> Sources -> Answer round trip preserves ?lang=${lang}`);

  // 2. Clean-session Referral URL load (no sessionStorage / no sakti_referral_ctx)
  const cleanRefHarness = await runScreen("referral.html", `/frontend/screens/referral.html?lang=${lang}`, {});
  assert.equal(cleanRefHarness.documentMock.documentElement.lang, lang, `referral.html must honor ?lang=${lang} in clean session`);
  assert.equal(cleanRefHarness.elementsById["lang-select"].value, lang, `referral.html #lang-select must select ${lang}`);
  assert.ok(
    cleanRefHarness.elementsById["synthetic-banner"].textContent.includes("SYNTHETIC SAMPLE DATA"),
    `referral.html #synthetic-banner must retain explicit synthetic-data warning in ${lang}`
  );
  assert.ok(
    !cleanRefHarness.elementsById["synthetic-banner"].textContent.includes("Informational guidance only"),
    `referral.html #synthetic-banner must not be replaced by generic disclaimer in ${lang}`
  );
  assert.equal(
    cleanRefHarness.elementsById["regional-review-notice"].hidden,
    lang !== "te",
    `referral.html regional review notice visibility mismatch for ${lang}`
  );
  assert.equal(
    cleanRefHarness.navLinks.find((a) => a.href.includes("answer.html"))?.href,
    `/frontend/screens/answer.html?lang=${lang}`
  );
  for (const linkEl of cleanRefHarness.preserveLinks) {
    assert.ok(
      linkEl.href.endsWith(`intake.html?lang=${lang}`),
      `referral.html CTA link (${linkEl.id}) must preserve ?lang=${lang}, got ${linkEl.href}`
    );
  }
  console.log(`[PASS] Clean-session direct referral.html?lang=${lang} honors and preserves URL language`);

  // 3. Answer -> Referral button click (switching from en -> lang first) -> referral.html -> Answer round trip
  const switchAnswer = await runScreen(
    "answer.html",
    "/frontend/screens/answer.html?lang=en",
    {
      sakti_answer_ctx: JSON.stringify({
        query: "Verify proprietary formulation guidance",
        jurisdiction: "India",
        language: "en",
        intakePayload: {
          formulation_title: "Proprietary Herbal Tablet",
          ingredients: ["Herb A"],
          jurisdiction: "India",
          language: "en",
        },
      }),
    },
    async ({ elementsById }) => {
      const ansSelect = elementsById["lang-select"];
      ansSelect.value = lang;
      for (const fn of ansSelect.listeners.change || []) {
        await fn({ target: ansSelect, currentTarget: ansSelect });
      }
      elementsById["referral-btn"].click();
    }
  );
  assert.equal(
    switchAnswer.windowMock.location.href,
    `/frontend/screens/referral.html?lang=${lang}`,
    `Referral button must navigate to referral.html?lang=${lang}`
  );
  const handedOffRefCtx = switchAnswer.sessionMap.get("sakti_referral_ctx");
  assert.ok(handedOffRefCtx, "Referral button must write sakti_referral_ctx");
  assert.equal(JSON.parse(handedOffRefCtx).intakePayload.language, lang);

  // Navigate to referral.html with that URL and handoff context (without sakti_lang in sessionStorage)
  const refFromBtnHarness = await runScreen("referral.html", switchAnswer.windowMock.location.href, {
    sakti_referral_ctx: handedOffRefCtx,
  });
  assert.equal(refFromBtnHarness.sessionMap.has("sakti_referral_ctx"), false, "referral.html must clear sakti_referral_ctx immediately");
  assert.equal(refFromBtnHarness.documentMock.documentElement.lang, lang);
  assert.equal(refFromBtnHarness.elementsById["screen-referral"].hidden, false, "referral.html must render dossier");
  assert.equal(
    refFromBtnHarness.navLinks.find((a) => a.href.includes("sources.html"))?.href,
    `/frontend/screens/sources.html?lang=${lang}`
  );
  const backToAnswerFromRef = refFromBtnHarness.navLinks.find((a) => a.href.includes("answer.html"))?.href;
  assert.equal(
    backToAnswerFromRef,
    `/frontend/screens/answer.html?lang=${lang}`
  );

  // Follow round-trip link back to answer.html in a clean session
  const roundTripAnsFromRef = await runScreen("answer.html", backToAnswerFromRef, {});
  assert.equal(roundTripAnsFromRef.documentMock.documentElement.lang, lang);
  assert.equal(roundTripAnsFromRef.elementsById["lang-select"].value, lang);
  console.log(`[PASS] Answer -> Referral button -> referral.html -> Answer round trip preserves ?lang=${lang}`);
}

// 4. Verify abstain/clarify screen referral button also preserves ?lang=te, and interactive switches on Sources/Referral update nav links
{
  const clarifyAns = await runScreen(
    "answer.html",
    "/frontend/screens/answer.html?lang=te",
    {
      sakti_answer_ctx: JSON.stringify({
        query: "Insufficient facts clarify case",
        jurisdiction: "India",
        language: "te",
        intakePayload: {
          formulation_title: "Unknown Herbal Product",
          ingredients: ["Herb X"],
          jurisdiction: "India",
          language: "te",
        },
        classifyResult: {
          provisional_route: "unknown_ambiguous",
          missing_facts: ["Intended use unspecified"],
          referral_required: true,
        },
      }),
    },
    async ({ elementsById }) => {
      elementsById["abstain-referral-btn"].click();
    },
    {
      status: "clarify",
      jurisdiction: "India",
      language: "te",
      answer_text: "మరింత సమాచారం అవసరం.",
      claims: [],
      limitations: ["Intended use unspecified"],
      corpus_version: "1.0.0",
      model_version: "1.0.0",
    }
  );
  assert.equal(
    clarifyAns.windowMock.location.href,
    "/frontend/screens/referral.html?lang=te",
    "Abstain referral button must navigate to referral.html?lang=te"
  );

  // Switch language on sources.html from en -> te and verify URL & nav links update
  const srcInteractive = await runScreen(
    "sources.html",
    "/frontend/screens/sources.html",
    {},
    async ({ elementsById }) => {
      const sel = elementsById["lang-select"];
      sel.value = "te";
      for (const fn of sel.listeners.change || []) {
        await fn.call(sel, { target: sel, currentTarget: sel });
      }
    }
  );
  assert.equal(srcInteractive.documentMock.documentElement.lang, "te");
  assert.deepEqual([...srcInteractive.sessionMap.keys()], ["sakti_mock_mode"], "sources.html must not write language state to sessionStorage");
  assert.ok(srcInteractive.elementsById["synthetic-banner"].textContent.includes("సింథటిక్"));
  assert.ok(srcInteractive.elementsById["synthetic-banner"].textContent.includes("SYNTHETIC SAMPLE DATA"));
  assert.equal(new URL(srcInteractive.windowMock.location.href).searchParams.get("lang"), "te");
  assert.equal(
    srcInteractive.navLinks.find((a) => a.href.includes("answer.html"))?.href,
    "/frontend/screens/answer.html?lang=te"
  );

  // Switch language on referral.html from hi -> te and verify URL, nav links, synthetic banner, & preserveLinks update without writing sessionStorage
  const refInteractive = await runScreen(
    "referral.html",
    "/frontend/screens/referral.html?lang=hi",
    {},
    async ({ elementsById }) => {
      const sel = elementsById["lang-select"];
      sel.value = "te";
      for (const fn of sel.listeners.change || []) {
        await fn.call(sel, { target: sel, currentTarget: sel });
      }
    }
  );
  assert.equal(refInteractive.documentMock.documentElement.lang, "te");
  assert.deepEqual([...refInteractive.sessionMap.keys()], ["sakti_mock_mode"], "referral.html must not write language state to sessionStorage");
  assert.ok(refInteractive.elementsById["synthetic-banner"].textContent.includes("సింథటిక్"));
  assert.ok(refInteractive.elementsById["synthetic-banner"].textContent.includes("SYNTHETIC SAMPLE DATA"));
  assert.equal(new URL(refInteractive.windowMock.location.href).searchParams.get("lang"), "te");
  assert.equal(
    refInteractive.navLinks.find((a) => a.href.includes("answer.html"))?.href,
    "/frontend/screens/answer.html?lang=te"
  );
  for (const linkEl of refInteractive.preserveLinks) {
    assert.ok(linkEl.href.endsWith("intake.html?lang=te"), `Switched referral link (${linkEl.id}) must update to ?lang=te`);
  }
  console.log("[PASS] Abstain referral button and interactive language switches on sources.html & referral.html preserve ?lang=te");
}

// Live-mode labels must survive language changes; fixture warnings belong only to fixture mode.
for (const screen of ["home.html", "referral.html"]) {
  const live = await runScreen(screen, `/frontend/screens/${screen}?mock=0&lang=hi`, {}, async ({ elementsById }) => {
    const sel = elementsById["lang-select"];
    sel.value = "en";
    for (const fn of sel.listeners.change || []) await fn.call(sel, { target: sel, currentTarget: sel });
  });
  assert.ok(live.elementsById["synthetic-banner"].textContent.includes("LIVE API MODE"), `${screen} must retain the live-mode notice after a language change`);
}
console.log("[PASS] Live Home and Referral mode banners survive language changes");

console.log("SUCCESS: All language persistence round-trip & referral regression tests passed.");
