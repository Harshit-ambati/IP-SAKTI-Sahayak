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

// 3. Core HTML screen checks (home, intake, answer)
for (const screen of ["home.html", "intake.html", "answer.html"]) {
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
console.log("[PASS] Core screens (home.html, intake.html, answer.html) keyboard skip-link, EN/HI/TE selectors, and reviewer notices verified");

// 4. CSS keyboard focus & responsive mobile rules
const css = fs.readFileSync(path.join(repoRoot, "frontend/css/sakti.css"), "utf8");
assert.ok(css.includes("Noto Sans Telugu") && css.includes("Noto Sans Devanagari"), "Missing Indic font fallbacks in sakti.css");
assert.ok(css.includes(":focus-visible"), "Missing :focus-visible keyboard outline in sakti.css");
assert.ok(css.includes(".skip-link:focus"), "Missing .skip-link:focus rule in sakti.css");
assert.ok(css.includes("@media (max-width: 600px)") && css.includes("min-height: 44px"), "Missing mobile responsive 44px touch target rule in sakti.css");
console.log("[PASS] CSS Indic typography, :focus-visible outlines, and responsive mobile rules verified");
console.log("SUCCESS: All D-04 frontend trilingual & accessibility checks passed.");
