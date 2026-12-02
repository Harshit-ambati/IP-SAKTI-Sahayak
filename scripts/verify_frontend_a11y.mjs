import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

const stringsMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/strings.js")).href);
const stateMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/state.js")).href);
const multiMod = await import(pathToFileURL(path.join(repoRoot, "frontend/js/multilingual.js")).href);

const STRINGS = stringsMod.default;

console.log("=== Task D-04 Frontend Trilingual & Accessibility Verification ===");

// 1. Key parity across en, hi, te in frontend/js/strings.js
const enKeys = Object.keys(STRINGS.en).sort();
for (const code of ["hi", "te"]) {
  const keys = Object.keys(STRINGS[code]).sort();
  assert.deepEqual(keys, enKeys, `Key mismatch between en and ${code} in frontend/js/strings.js`);
  for (const k of enKeys) {
    const enVal = STRINGS.en[k];
    const locVal = STRINGS[code][k];
    if (typeof enVal === "object" && !Array.isArray(enVal)) {
      assert.deepEqual(
        Object.keys(locVal).sort(),
        Object.keys(enVal).sort(),
        `Nested key mismatch at ${code}.${k}`
      );
    } else if (Array.isArray(enVal)) {
      assert.equal(locVal.length, enVal.length, `Array length mismatch at ${code}.${k}`);
    } else if (k !== "regional_review_notice") {
      assert.ok(String(locVal).trim().length > 0, `Empty string at ${code}.${k}`);
    }
  }
}
console.log(`[PASS] frontend/js/strings.js parity verified (${enKeys.length} top-level entries across en, hi, te)`);

// 2. Reviewer gate & uncertainty checks
assert.equal(stringsMod.getLanguageReviewStatus("te"), "pending_te_reviewer_signoff");
assert.ok(STRINGS.te.regional_review_notice.length > 0, "te must carry explicit pending-review notice");

const resTe = multiMod.resolveSupportedLanguage("te");
assert.equal(resTe.lang, "te");
assert.equal(resTe.unsupportedOriginal, null);

const resUnsupported = multiMod.resolveSupportedLanguage("fr");
assert.equal(resUnsupported.lang, "en");
assert.equal(resUnsupported.unsupportedOriginal, "fr");
assert.equal(stateMod.normalizeLanguage("regional"), "te");
console.log("[PASS] Language reviewer status & unsupported-language uncertainty fallback verified");

// 3. All 5 HTML screen checks (home, intake, answer, sources, referral)
for (const screen of ["home.html", "intake.html", "answer.html", "sources.html", "referral.html"]) {
  const html = fs.readFileSync(path.join(repoRoot, "frontend/screens", screen), "utf8");
  assert.ok(html.includes('class="skip-link" href="#main"'), `${screen}: missing skip-to-content link`);
  assert.ok(html.includes('id="lang-select"'), `${screen}: missing #lang-select`);
  assert.ok(html.includes('<option value="hi">'), `${screen}: missing enabled Hindi option`);
  assert.ok(html.includes('<option value="te">'), `${screen}: missing enabled Telugu option`);
  assert.ok(!/<option value="(hi|te|regional)"[^>]*disabled/.test(html), `${screen}: language option must not be disabled`);
  assert.ok(html.includes('id="regional-review-notice"'), `${screen}: missing Telugu review-status notice container`);
}

// Verify intake radio buttons enable hi and te
const intakeHtml = fs.readFileSync(path.join(repoRoot, "frontend/screens/intake.html"), "utf8");
assert.ok(intakeHtml.includes('name="language" value="hi"') && !intakeHtml.includes('value="hi" disabled'));
assert.ok(intakeHtml.includes('name="language" value="te"') && !intakeHtml.includes('value="te" disabled'));

// Verify zero retained browser storage for language selection
const i18nJs = fs.readFileSync(path.join(repoRoot, "frontend/js/i18n.js"), "utf8");
assert.ok(!i18nJs.includes("sakti_lang"), "i18n.js must not reference sakti_lang");
assert.ok(!/\bsessionStorage\s*\./.test(i18nJs) && !/\blocalStorage\b/.test(i18nJs), "i18n.js must not read/write retained browser storage");
console.log("[PASS] All 5 screens (home, intake, answer, sources, referral) skip-link, EN/HI/TE selectors, reviewer notices, and URL-only language state verified");

// 4. CSS keyboard focus & responsive mobile rules
const css = fs.readFileSync(path.join(repoRoot, "frontend/css/sakti.css"), "utf8");
assert.ok(css.includes("Noto Sans Telugu") && css.includes("Noto Sans Devanagari"), "Missing Indic font fallbacks in sakti.css");
assert.ok(css.includes(":focus-visible"), "Missing :focus-visible keyboard outline in sakti.css");
assert.ok(css.includes(".skip-link:focus"), "Missing .skip-link:focus rule in sakti.css");
assert.ok(css.includes("@media (max-width: 600px)") && css.includes("min-height: 44px"), "Missing mobile responsive 44px touch target rule in sakti.css");
console.log("[PASS] CSS Indic typography, :focus-visible outlines, and responsive mobile rules verified");

// 5. Frontend renderAnswerResult unreviewed translation fallback behavior (suppressed vs original English)
function createMockNode(tagName) {
  return {
    tagName: tagName.toUpperCase(),
    className: "",
    id: "",
    textContent: "",
    attributes: {},
    children: [],
    setAttribute(k, v) { this.attributes[k] = String(v); },
    appendChild(child) { this.children.push(child); return child; },
  };
}
function collectText(node) {
  return [node.textContent || "", ...(node.children || []).map(collectText)].join(" ");
}
function findByClass(node, cls) {
  const out = [];
  if ((node.className || "").split(/\s+/).includes(cls)) out.push(node);
  for (const ch of (node.children || [])) out.push(...findByClass(ch, cls));
  return out;
}

const origDocument = globalThis.document;
globalThis.document = { createElement: (tag) => createMockNode(tag) };
try {
  const fixtures = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "data/translations/paired_answer_fixtures.json"), "utf8")
  );
  const pair004 = fixtures.find((p) => p.pair_id === "PAIR-004");
  const teClaim = pair004.te.claims[0].text;
  const enClaim = pair004.en.claims[0].text;

  const suppressedNode = multiMod.renderAnswerResult(pair004.te);
  const suppressedText = collectText(suppressedNode);
  assert.ok(suppressedText.includes(multiMod.UNREVIEWED_FALLBACK_BANNER_TE), "Missing TE uncertainty banner");
  assert.ok(!suppressedText.includes(teClaim), "Unreviewed TE claim must be suppressed when English original is absent");
  assert.equal(findByClass(suppressedNode, "answer-claims")[0]?.attributes["data-fallback-mode"], "suppressed");

  const englishNode = multiMod.renderAnswerResult(pair004.te, null, pair004.en);
  const englishText = collectText(englishNode);
  assert.ok(englishText.includes(multiMod.UNREVIEWED_FALLBACK_BANNER_TE), "Missing TE uncertainty banner with EN fallback");
  assert.ok(englishText.includes(enClaim), "Original English claim must be displayed when supplied");
  assert.ok(!englishText.includes(teClaim), "Unreviewed TE claim must not be displayed alongside English fallback");
  assert.equal(findByClass(englishNode, "answer-claims")[0]?.attributes["data-fallback-mode"], "english");

  // Verify createEvidenceCard does not emit broken links for example.invalid or missing source_url
  function findByTag(node, tag) {
    const out = [];
    if (node.tagName === tag.toUpperCase()) out.push(node);
    for (const ch of (node.children || [])) out.push(...findByTag(ch, tag));
    return out;
  }
  const syntheticCard = multiMod.createEvidenceCard(
    {
      passage_id: "MOCK-PASS-01",
      source_id: "MOCK-SRC-001",
      locator: "MOCK-LOC-01",
      source_title: "Synthetic Record",
      source_url: "https://example.invalid/mock",
      review_status: "pending",
      text: "Placeholder",
    },
    "te"
  );
  assert.equal(findByTag(syntheticCard, "a").length, 0, "createEvidenceCard must not render clickable link for example.invalid");
  const validCard = multiMod.createEvidenceCard(
    {
      passage_id: "PASS-002",
      source_id: "REAL-001",
      locator: "Section 3(p)",
      source_title: "Patents Act 1970",
      source_url: "https://ipindia.gov.in/example",
      review_status: "pending",
      text: "Summary",
    },
    "te"
  );
  assert.equal(findByTag(validCard, "a").length, 1, "createEvidenceCard must render clickable link for valid official https URL");
  console.log("[PASS] Frontend renderAnswerResult fallback and safe evidence-card URL handling verified");
} finally {
  globalThis.document = origDocument;
}
console.log("SUCCESS: All D-04 frontend trilingual & accessibility checks passed.");
