import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

function createMockElement(tagName = "div", id = "") {
  const el = {
    tagName: String(tagName).toUpperCase(),
    id,
    className: "",
    hidden: false,
    disabled: false,
    href: "",
    textContent: "",
    dataset: {},
    attributes: {},
    children: [],
    listeners: {},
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
    querySelector(sel) {
      return this.querySelectorAll(sel)[0] || null;
    },
    querySelectorAll(sel) {
      const out = [];
      const visit = (node) => {
        if (!node || typeof node !== "object") return;
        const matchId = sel.startsWith("#") && node.id === sel.slice(1);
        const matchCls =
          sel.startsWith(".") &&
          String(node.className || "").split(/\s+/).includes(sel.slice(1));
        if (matchId || matchCls) out.push(node);
        for (const ch of node.children || []) visit(ch);
      };
      visit(this);
      return out;
    },
    addEventListener(type, fn) {
      this.listeners[type] = this.listeners[type] || [];
      this.listeners[type].push(fn);
    },
    focus() {},
  };
  return el;
}

function buildSourceDrawerDom() {
  const overlay = createMockElement("div", "source-modal");
  overlay.hidden = true;
  const panel = createMockElement("div");
  panel.className = "source-drawer-panel";
  const ids = [
    "source-dialog-title",
    "drawer-close-btn",
    "drawer-source-id",
    "drawer-passage-id",
    "drawer-locator",
    "drawer-jurisdiction",
    "drawer-corpus-version",
    "drawer-review-status",
    "drawer-gate-notice",
    "drawer-excerpt",
    "drawer-copy-btn",
    "drawer-copy-status",
    "drawer-portal-link",
    "drawer-lbl-locator",
    "drawer-lbl-passage",
    "drawer-lbl-jurisdiction",
    "drawer-lbl-corpus",
    "drawer-lbl-status",
    "drawer-lbl-excerpt",
  ];
  for (const id of ids) {
    const tag = id === "drawer-portal-link" ? "a" : id.includes("btn") ? "button" : "span";
    panel.appendChild(createMockElement(tag, id));
  }
  overlay.appendChild(panel);
  return overlay;
}

const origFetch = globalThis.fetch;
const origDoc = globalThis.document;
const origWin = globalThis.window;

const overlay = buildSourceDrawerDom();
globalThis.document = {
  documentElement: { lang: "en" },
  activeElement: null,
  body: { appendChild() {} },
  createElement(tag) {
    return createMockElement(tag);
  },
  getElementById(id) {
    return id === "source-modal" ? overlay : overlay.querySelector(`#${id}`);
  },
  querySelectorAll() {
    return [];
  },
  addEventListener() {},
};
globalThis.window = {
  location: { href: "http://127.0.0.1:3000/frontend/screens/answer.html?lang=en", search: "?lang=en" },
  history: { replaceState() {} },
};
globalThis.fetch = async (url) => {
  const m = String(url).match(/ui_strings_(en|hi|te)\.json/);
  if (!m) return { ok: false, status: 404 };
  const fp = path.join(repoRoot, "data/translations", `ui_strings_${m[1]}.json`);
  return { ok: true, json: async () => JSON.parse(fs.readFileSync(fp, "utf8")) };
};

try {
  const stringsMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/strings.js")).href);
  const validateMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/validate.js")).href);
  const multiMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/multilingual.js")).href);
  const drawerMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/source-drawer.js")).href);
  const i18nMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/i18n.js")).href);

  const fixtures = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "data/translations/paired_answer_fixtures.json"), "utf8")
  );
  const sourcesHtml = fs.readFileSync(path.join(repoRoot, "frontend/screens/sources.html"), "utf8");
  const referralHtml = fs.readFileSync(path.join(repoRoot, "frontend/screens/referral.html"), "utf8");
  const homeHtml = fs.readFileSync(path.join(repoRoot, "frontend/screens/home.html"), "utf8");

  console.log("=== Task D-06 Trilingual End-to-End Regression (EN/HI/TE) ===");

  // 1. Intake validation across EN/HI/TE + updated T-04 home corpus note
  for (const lang of ["en", "hi", "te"]) {
    const t = stringsMod.getStrings(lang);
    assert.ok(!t.home_corpus_note.includes("T-04 in review") && !t.home_corpus_note.includes("समీక్షలో"));
    assert.ok(t.home_corpus_note.includes("21") && (t.home_corpus_note.includes("40") || t.home_corpus_note.includes("39")));

    const invalid = validateMod.validateIntakeForm({
      jurisdiction: "",
      language: lang,
      formulation_title: "A",
      ingredients_raw: "",
      description: "short",
    }, lang);
    assert.equal(invalid.valid, false, `${lang}: empty/short intake must fail`);
    assert.equal(invalid.errors.jurisdiction, t.intake_validation_required);
    assert.equal(invalid.errors.formulation_title, t.intake_validation_title_min);
    assert.equal(invalid.errors.ingredients, t.intake_validation_ingredients);
    assert.equal(invalid.errors.description, t.intake_validation_description_min);
  }
  assert.ok(homeHtml.includes("T-01–T-06 merged") && homeHtml.includes("21 official-source records and 40 passages"));
  console.log("[PASS] Intake validation, language notices & home T-04 corpus note verified across EN/HI/TE");

  // 2. Answer & Uncertainty across all 7 paired scenarios and 3 languages + invariant passage/source IDs
  for (const pair of fixtures) {
    const renderedIds = {};
    for (const lang of ["en", "hi", "te"]) {
      const el = multiMod.renderAnswerResult(pair[lang], null, pair.en);
      assert.equal(el.getAttribute("data-status"), pair.status);
      assert.equal(el.getAttribute("data-route"), pair.route);
      assert.equal(el.getAttribute("data-jurisdiction"), pair.jurisdiction);

      const cards = el.querySelectorAll(".evidence-card");
      renderedIds[lang] = cards.map((c) => `${c.getAttribute("data-passage-id")}:${c.getAttribute("data-source-id")}`);

      if (pair.semantic_audit_checks?.unreviewed_fallback) {
        assert.ok(el.querySelectorAll(".safety-fallback-banner").length >= 1, `${pair.pair_id} ${lang}: missing fallback alert`);
      }
      if (pair.status === "referral" && pair[lang].referral_packet) {
        const refSummary = multiMod.renderReferralSummary(pair[lang].referral_packet);
        assert.equal(refSummary.getAttribute("lang"), lang);
        const refIds = refSummary.querySelectorAll(".evidence-id-badge").map((b) => b.textContent);
        assert.deepEqual(refIds, pair.en.referral_packet.evidence_ids, `${pair.pair_id} ${lang}: referral evidence_ids mismatch`);
      }
    }
    assert.deepEqual(renderedIds.hi, renderedIds.en, `${pair.pair_id}: HI switched evidence IDs!`);
    assert.deepEqual(renderedIds.te, renderedIds.en, `${pair.pair_id}: TE switched evidence IDs!`);
  }

  // Unsupported language fallback stays safe & suppressed without English source
  const frSuppressed = multiMod.renderAnswerResult({
    status: "answered",
    language: "fr",
    jurisdiction: "India",
    claims: [{ text: "Texte non verifie", evidence_ids: ["PASS-002"] }],
    evidence: [],
  });
  assert.ok(frSuppressed.querySelectorAll(".suppressed-claims-notice").length === 1);
  console.log("[PASS] Answer rendering, uncertainty banners, referral blocks & unchanged IDs verified across EN/HI/TE");

  // 3. Source cards & drawer across T-04 statuses (including preliminary_out_of_scope_for_formulation & 404)
  assert.ok(sourcesHtml.includes('s.includes("out_of_scope")'), "sources.html must explicitly map out_of_scope badge");
  for (const lang of ["en", "hi", "te"]) {
    const outCard = multiMod.createEvidenceCard({
      passage_id: "PASS-001",
      source_id: "REAL-001",
      locator: "Section 3(k)",
      review_status: "preliminary_out_of_scope_for_formulation",
    }, lang);
    const outBadge = outCard.querySelector(".evidence-status-badge");
    assert.equal(outBadge.className, "evidence-status-badge status-rejected");
    assert.notEqual(outBadge.textContent, "preliminary_out_of_scope_for_formulation");

    const q404Card = multiMod.createEvidenceCard({
      passage_id: "PASS-034",
      source_id: "REAL-019",
      locator: "Section 3",
      review_status: "unverified_source_url_404",
    }, lang);
    assert.equal(q404Card.querySelector(".evidence-status-badge").className, "evidence-status-badge status-rejected");

    const subjudiceCard = multiMod.createEvidenceCard({
      passage_id: "PASS-029",
      source_id: "REAL-015",
      locator: "Rule 170",
      review_status: "omitted_superseded_gsr360e",
    }, lang);
    assert.equal(subjudiceCard.querySelector(".evidence-status-badge").className, "evidence-status-badge status-stale");

    drawerMod.openSourceDrawer({
      passage_id: "PASS-001",
      source_id: "REAL-001",
      locator: "Section 3(k)",
      review_status: "preliminary_out_of_scope_for_formulation",
      text: "Excluded algorithmic section",
    }, lang, null, { mockMode: true });
    assert.equal(overlay.querySelector("#drawer-review-status").className, "support-badge insufficient");
    assert.equal(overlay.querySelector("#drawer-gate-notice").hidden, false);

    drawerMod.openUnavailableSourceDrawer("PASS-999", "", lang, null);
    assert.equal(overlay.querySelector("#drawer-copy-btn").disabled, true);
  }
  console.log("[PASS] Source cards & drawer handle T-04 out_of_scope, 404, subjudice & unavailable states across EN/HI/TE");

  // 4. Referral screen & JSON/.txt export labels across EN/HI/TE
  for (const lang of ["en", "hi", "te"]) {
    const dict = await i18nMod.loadStrings(lang);
    const dl = i18nMod.t(dict, "referral.download_btn");
    assert.ok(dl.includes("JSON") && !/pdf/i.test(dl));
  }
  assert.ok(!referralHtml.includes("JSON/PDF"));
  assert.ok(referralHtml.includes(".txt") && referralHtml.includes("JSON"));
  console.log("[PASS] Referral packet labels & JSON/.txt exports verified across EN/HI/TE");

  console.log("SUCCESS: All Task D-06 trilingual E2E regression tests passed.");
} finally {
  globalThis.fetch = origFetch;
  globalThis.document = origDoc;
  globalThis.window = origWin;
}
