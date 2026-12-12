# Translation and UI Localization Assets (Tasks D-02 to D-06)

- **Module:** Deepshika (`@deepshikapalepu20`)
- **Phase:** Tasks D-02 (`W3–4`), D-03 (`W5–8`), D-04 (`W9–10`, PR #27 merged `54c6457`), D-05 (`W11–14`, PR #40 merged `998f025`), & D-06 (`W15–16` final regression, post-`T-04` sync & verification)
- **Status:** English (`en`), Hindi (`hi`), and Telugu (`te`, తెలుగు) core UI dictionaries (`183` keys), inline screen strings (`128` entries), glossary v1 (`90` terms), and synced paired fixtures (`PAIR-001`–`PAIR-007`) verified and frozen under [`frozen_language_manifest.json`](frozen_language_manifest.json) (`d06-final-language-freeze-v1`); held-out `Sa-03` 30-case bilingual prompts (`0/60`), external walkthrough sessions (`0/6–8`), and open backend/API integration PRs (`PR #30`, `PR #37`) remain open blockers.
- **Verification Scripts:**
  - UI Strings Parity (EN/HI/TE): [scripts/verify_strings.py](../../scripts/verify_strings.py)
  - Trilingual Citation Parity & Schema Compliance: [scripts/verify_citation_parity.py](../../scripts/verify_citation_parity.py)
  - Frontend Trilingual & Accessibility Check: [scripts/verify_frontend_a11y.mjs](../../scripts/verify_frontend_a11y.mjs)
  - Freeze, Labels & Fidelity Verification: [scripts/verify_d05_freeze.py](../../scripts/verify_d05_freeze.py), [scripts/test_d05_guards.py](../../scripts/test_d05_guards.py) & [scripts/test_d05_fixes.mjs](../../scripts/test_d05_fixes.mjs)
  - D-06 Trilingual End-to-End Regression Suite: [scripts/verify_d06_regression.py](../../scripts/verify_d06_regression.py) & [scripts/test_d06_e2e.mjs](../../scripts/test_d06_e2e.mjs)
  - Controlled Glossary (v0 & v1): [scripts/verify_glossary.py](../../scripts/verify_glossary.py)

---

## 1. Directory Overview

This directory contains the authoritative user interface (UI) localization dictionaries, trilingual paired answer/referral fixtures, and translation safety resources for IP-SAKTI Sahayak:
- [`ui_strings_en.json`](ui_strings_en.json): Canonical English UI dictionary (183 keys).
- [`ui_strings_hi.json`](ui_strings_hi.json): Verified Hindi UI dictionary with 100% key parity and strict statutory preservation rules (183 keys).
- [`ui_strings_te.json`](ui_strings_te.json): Telugu UI dictionary (`te`) with 100% key parity across 183 keys and strict preservation of all 24 monitored statutory tokens (team-reviewed in D-04 PR #27; Issue #36 updated in D-05; `T-04` locators & treatise count synced in D-06).
- [`paired_answer_fixtures.json`](paired_answer_fixtures.json): 7 trilingual (`en`, `hi`, `te`) `AnswerResult` scenario sets covering all four contract statuses (`answered`, `abstained`, `referral`, `clarify`) across supported classification routes (`classical_generic`, `ayurveda_aahara`, `phytopharmaceutical`, `patent_proprietary`, `cosmetic`, `novel_non_classical`, `unknown`), paired intake prompts (`paired_intake_prompts`), and Draft 2020-12 `ReferralPacket` objects (`PAIR-006`, `PAIR-007`), synced against merged `T-04`–`T-06` `passages.csv` (`40` passages, `21` sources, `t06-handover-v1.1`; `RCA-023` `PAIR-003` -> `PASS-022` & `RCA-024` `PAIR-004` -> `PASS-019` resolved).
- [`frozen_language_manifest.json`](frozen_language_manifest.json): Canonical UTF-8 LF SHA-256 final regression freeze manifest (`d06-final-language-freeze-v1`).
- [`multilingual_fidelity_scores.json`](multilingual_fidelity_scores.json) & [`walkthrough_ledger_template.csv`](walkthrough_ledger_template.csv): Transparent fidelity denominator record (team-verified subset vs. pending `Sa-03` 30-case held-out set) and anonymized consenting-user walkthrough template (`0` fabricated sessions).

---

## 2. Namespace Hierarchy

Both translation files share an identical recursive JSON structure organized across eight functional domains:

| Namespace | Functional Scope | Key Components |
|---|---|---|
| `brand` | System identity & branding | Title, subtitle, version tag, bounded scope badge |
| `nav` | Main application navigation | Home, intake, cited answer, knowledge sources, referral dossier, language selector, jurisdiction toggle |
| `disclaimer` | Legal non-advice disclaimers | Header short disclaimer, footer full statutory disclaimer, provisional classification warning |
| `jurisdiction` | Sovereign jurisdiction filtering | Domestic Indian statutory regime vs non-binding International overview (WIPO GRATK) |
| `intake` | Guided formulation questionnaire | Progress indicators, formulation metadata fields, 8 elimination questions (`Q-USE`, `Q-INGR`, `Q-FORM`, `Q-ROUTE`, `Q-FOOD-TEXT`, `Q-FOOD-CLAIM`, `Q-FOOD-SYN`, `Q-COSM-CLAIM`), options, helper text, and missing-fact clarification prompts |
| `routes` | Provisional routing outputs | 7 classification routes: Classical ASU Drug, Patent or Proprietary ASU Drug, Novel Formulation, Phytopharmaceutical Drug, Ayurveda Aahara, Ayurvedic Cosmetic, and Unknown/Ambiguous |
| `answer` | Cited answer presentation | Response status badges (`clarify`, `answered`, `abstained`, `referral`), verified findings card, evidence support levels, assumptions, limitations, cited provisions |
| `source_drawer` | Accessible source drawer / modal | Source Document Title, Provision Locator, Source ID, Passage ID, Legal Jurisdiction, Corpus Version, official portal link, source-backed passage paraphrase, corpus review status (`approved`, `pending`, `stale`, `rejected`) |
| `safety` | Uncertainty & safe abstention | Safe abstention banner, out-of-scope notice, missing mandatory facts prompt, unverified translation safety fallback |
| `referral` | Specialist consultation dossier | Dossier title, download button (JSON), unresolved statutory issues list, official facilitation contact points (IP India, AYUSH SLA, NBA, FSSAI, TKDL) |
| `accessibility` | Screen-reader & WCAG 2.1 AA | Skip to main content link, modal open/close ARIA announcements, language/jurisdiction change announcements, dynamic `aria-live` status messages |

---

## 3. Statutory Terminology & Preservation Rules

Localization in IP-SAKTI Sahayak is constrained by the [Controlled Glossary v1](../glossary/controlled_glossary_v1.csv) (`90` terms; expanded from [v0](../glossary/controlled_glossary_v0.csv)) and five statutory preservation rules:

1. **`ID_IMMUTABLE`**:
   - Technical and database identifiers (`Q-USE`, `PASS-xxx`, `REAL-xxx`, `GLOSS-xxx`, `SYNTH-xxx`) must remain in ASCII Latin script identically across English, Hindi, and regional language views.
2. **`NUMBER_IMMUTABLE`**:
   - Statutory section, rule, sub-rule, and regulation designators must retain their exact statutory alphanumeric notation (e.g. `Section 3(p)`, `Section 3(h)`, `Section 3(a)`, `Rule 2(eb)`, `Regulation 2(b)`, `Regulation 8`, `Regulation 3(4)`). Translating subsection letters into Devanagari numerals or letters is strictly prohibited.
3. **`NAME_IMMUTABLE`**:
   - Statutorily defined nomenclature where English names are designated by legal notification must preserve Latin script alongside vernacular equivalents (e.g. `आयुर्वेद आहार (Ayurveda Aahara)`, `पादप-औषध (Phytopharmaceutical Drug)`).
4. **`ACRONYM_IMMUTABLE`**:
   - Institutional and treaty acronyms must retain their Latin representation (e.g. `WIPO (डब्ल्यूआईपीओ)`, `AYUSH`, `FSSAI`, `NBA`, `TKDL`).
5. **`PRESERVE_NEGATION`**:
   - Negative statutory exclusions (e.g. non-patentability under Section 3(p), prohibition of human disease treatment/cure claims under FSSAI Regulation 8) must preserve unambiguous legal negation in localized strings.

---

## 4. Integration with Frontend (Vanilla ES Modules `i18n.js`, `strings.js`, `multilingual.js`)

The 5 standalone HTML screens load translations from `frontend/js/strings.js` (`en` | `hi` | `te` via `?lang=` URL state), `frontend/js/i18n.js` (`data/translations/ui_strings_{en,hi,te}.json`), and `frontend/js/multilingual.js`:
```javascript
import { getStrings, getLanguageFromUrl } from "./strings.js";

const lang = getLanguageFromUrl(); // 'en' | 'hi' | 'te'
const t = getStrings(lang);
```

---

## 5. Automated Verification

Run string parity and preservation checks:
```bash
python scripts/verify_strings.py
```
Checks:
- Valid JSON parsing for all locale files.
- 100% key parity across all 183 keys (recursive tree comparison).
- Non-empty values for all terminal string keys.
- Rigorous per-string preservation of 24 monitored statutory and institutional tokens (`Section 3(a)`, `Section 3(h)`, `Section 3(p)`, `Section 3(e)`, `Section 3(aaa)`, `Rule 2(eb)`, `Regulation 2(b)`, `Regulation 8`, `Regulation 3(4)`, `Ayurveda Aahara`, `Phytopharmaceutical Drug`, `WIPO`, `AYUSH`, `FSSAI`, `NBA`, `TKDL`, and 8 `Q-` question IDs) across 49 instances.
- *Scope note:* Automated checks verify template key and token preservation. Referential integrity of database citation IDs (`PASS-xxx`, `REAL-xxx`) is validated by corpus and benchmark suites (`validate_t02.py`, `validate_sa01.py`). Semantic legal nuance remains subject to independent human review.

---

## 6. Trilingual Answer Contract, Referral State & Citation Parity (Tasks D-03 & D-04)

In accordance with `contracts/v1/sahayak.schema.json`, multilingual answer outputs and referral packets in English (`en`), Hindi (`hi`), and Telugu (`te`) are strictly paired:
1. **100% Citation Parity:**
   - Every cited passage (`passage_id`), source document (`source_id`), and locator is identical across English, Hindi, and Telugu outputs.
   - Claim-level `evidence_ids` and `ReferralPacket.evidence_ids` correspond 1:1 across all three languages.
2. **Statutory Token Preservation:**
   - Section numbers (`Section 3(p)`, `Section 3(e)`, `Section 3(aaa)`), rule numbers (`Rule 2(eb)`, `Rule 158-B(I)`), regulation numbers (`Regulation 2(b)`, `Regulation 8`), and institutional acronyms (`AYUSH`, `FSSAI`, `NBA`, `TKDL`, `WIPO`) remain in Latin alphanumeric script.
3. **Safe Unreviewed Dynamic Translation & Missing-Reviewer Uncertainty State:**
   - Unsupported languages fall back to verified English with an explicit uncertainty warning (`role="alert"`).
   - When dynamic translation is requested for unreviewed statutory provisions, the system injects a standardized localized warning banner:
     - English: `"Translation of this statutory provision is unreviewed; please refer to the original English text and official sources."`
     - Hindi: `"इस प्रावधान का अनुवाद समीक्षाधीन है। कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।"`
     - Telugu: `"ఈ చట్టపరమైన నిబంధన యొక్క అనువాదం సమీక్షలో ఉంది; దయచేసి మూల ఆంగ్ల పాఠ్యాన్ని మరియు అధికారిక వనరులను చూడండి."`

Run the trilingual citation parity, prompt, and referral verification suite:
```bash
python scripts/verify_citation_parity.py
```
