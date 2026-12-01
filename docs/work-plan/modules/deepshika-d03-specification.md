# Multilingual Answer Contract, Hindi Display Integration, and Citation Parity Specification (Task D-03)

- **Task ID:** D-03
- **Module Owner:** Deepshika (`@deepshikapalepu20`) — Multilingual experience, terminology, translation quality, and accessibility
- **Target Recipient:** Akshay (`@akshay`) — Frontend screens, multilingual rendering, citation interactions (Tasks A-02 and A-03)
- **Target Window:** Weeks 5–8
- **Phase Gate Status:** **CLEARED / SATISFIED**
  - Preceding Phase Task D-02 ([PR #10](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/10)) **MERGED into `main`** at commit `e7e5b8c7bba23f9fd6a6bf9d734a275e3166b3fc` (`2026-11-28T20:02:06Z`).
  - Prior Phase Task D-01 ([PR #2](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/2)) **MERGED into `main`** at commit `95504a35e80f60acd773bcf51f8d50a2a5e8ec41`.
  - Phase Task Issue: [Issue #17](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/17).
  - Draft Pull Request: [PR #18](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/18).
  - Scoped Working Branch: `deepshika/d-03-phase-3`.
- **Reviewers:**
  - Thulasi (`@Nagathulasi01`) — Domain terminology, statutory classification, and legal vocabulary.
  - Sabeena (`@syed-sabeena-sultana-27`) — Usability, task flow, comprehension, and error handling.
  - Harshit (`@Harshit-ambati`) — Evidence-contract mapping, schema parity, and shared contract alignment.

---

## 1. Executive Summary & Deliverables

Task D-03 delivers the core multilingual answer infrastructure, Hindi display integration, controlled glossary expansion, and automated semantic audit suite for IP-SAKTI Sahayak, fulfilling Master Plan Weeks 5–8 milestones:

1. **Controlled Glossary v1 Expansion (`data/glossary/controlled_glossary_v1.csv`)**:
   - Expanded from 30 terms (v0) to **90 rigorously defined terms** (target 80–120) across all four core domains: `product_category` (30 terms), `evidence_citation` (25 terms), `uncertainty_abstention` (20 terms), and `jurisdiction` (15 terms).
   - Validated by [`scripts/verify_glossary.py`](../../../scripts/verify_glossary.py).
2. **Paired Bilingual Answer Contract Fixtures (`data/translations/paired_answer_fixtures.json`)**:
   - 6 comprehensive paired English and Hindi `AnswerResult` fixtures across supported classification routes (`classical_generic`, `ayurveda_aahara`, `phytopharmaceutical`, `patent_proprietary`, `cosmetic`, `novel_non_classical`) and statuses (`answered`, `abstained`, `referral`).
   - Validated directly against official JSON Schema `contracts/v1/sahayak.schema.json` using `jsonschema.Draft202012Validator`. Zero invented fields.
3. **100% Citation Parity & Invariant Anchor Guarantee**:
   - Every cited passage (`passage_id`), source document (`source_id`), locator, and official URL remains **100% identical in ASCII Latin notation** across English and Hindi views.
   - Claim-level `evidence_ids` arrays correspond 1:1 between paired responses.
4. **Strict Jurisdiction Isolation**:
   - International overview fixture (`PAIR-006`) strictly cites international-only evidence (`PASS-007` and `PASS-025` from `REAL-006`), eliminating any cross-jurisdiction leakage of domestic Indian legislation into international overview answers.
5. **Corpus Activation Status Transparency**:
   - Accurately reflects `review_status: "pending"` (reviewed_t02_pending_activation) across all unactivated corpus passages.
   - Avoids mislabeling unactivated excerpts as "verified"; displays `Pending Formal Activation` / `औपचारिक सक्रियण लंबित (Pending)` badges and discloses pending activation in limitations.
6. **Statutory Preservation & Dual-Script Standards**:
   - All section numbers (`Section 3(p)`, `Section 3(e)`, `Section 3(aaa)`), rule numbers (`Rule 2(eb)`, `Rule 158-B(I)`), regulation numbers (`Regulation 2(b)`, `Regulation 8`), and institutional acronyms (`AYUSH`, `FSSAI`, `NBA`, `TKDL`, `WIPO`) remain visible and immutable in Latin script.
7. **Safe Dynamic Translation Fallback Mechanism**:
   - Whenever an unreviewed statutory provision or dynamic translation occurs, the system fails safely by injecting a standardized localized warning banner:
     - **Hindi:** `"इस प्रावधान का अनुवाद समीक्षाधीन है। कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।"`
     - **English:** `"Translation of this statutory provision is unreviewed; please refer to the original English text and official sources."`
8. **Automated Verification & Semantic Audit Suite (`scripts/verify_citation_parity.py`)**:
   - Evaluates **96 individual checks** across formal JSON Schema validation (Draft 2020-12, failing closed if `jsonschema` is unavailable), 100% citation parity, claim-to-evidence referential integrity, dual-language jurisdiction isolation, pending status transparency, immutable tokens, negation preservation (`PRESERVE_NEGATION`), duties (`"must"`, `"shall"`, `"अनिवार्य"`), exceptions (`"excluding"`, `"को छोड़कर"`), and safe fallback injection. **Observed result: 96/96 checks passed (100%)**.
9. **Frontend Display Handoff for Akshay (`frontend/js/multilingual.js` & `scripts/multilingual_renderer.py`)**:
   - Ready-to-integrate JavaScript ES module and reference renderer providing language switching, review status badges, accessible citation pill generation, evidence drawer integration, and fallback banner rendering.

---

## 2. Controlled Glossary v1 Architecture

The Controlled Glossary v1 ([`data/glossary/controlled_glossary_v1.csv`](../../../data/glossary/controlled_glossary_v1.csv)) establishes canonical bilingual terminology across statutory authorities (IP India, Ministry of Ayush, CDSCO, FSSAI, National Biodiversity Authority, TKDL, WIPO).

### Domain Distribution (90 Terms Total)

| Domain | Count | Statutory Scope & Representative Entities |
|---|---|---|
| `product_category` | 30 | Classical ASU Drug, Patent/Proprietary Medicine, Ayurveda Aahara, Phytopharmaceutical Drug, Cosmetic boundary, Traditional Knowledge exclusion (Section 3(p)), Mere Admixture (Section 3(e)), Known Substance Efficacy (Section 3(d)). |
| `evidence_citation` | 25 | Statutory Provision, Locator, Passage ID, Source ID, Issuing Authority, Official Gazette, Citation Parity, Primary Source, Statutory Schedule, Rule Amendment. |
| `uncertainty_abstention` | 20 | Safe Abstention, Clarification Required, Unreviewed Dynamic Translation Fallback, Out of Scope, Regulatory Referral, Synergistic Efficacy Threshold, Borderline Product. |
| `jurisdiction` | 15 | India Jurisdiction, International Overview, Territorial Scope, WIPO Treaty Party, Domestic Enactment, National Treatment, Sovereign Right over Genetic Resources, Extraterritorial Jurisdiction, Prior Informed Consent (PIC), Mutually Agreed Terms (MAT). |

### Preservation Rules Taxonomy

Each glossary entry is tagged with one of seven mandatory preservation rules:

1. **`STRICT_STATUTORY_EQUIVALENT` (55 terms)**: Canonical vernacular term vetted against official Hindi gazettes and legislative publications. Must be used consistently without ad-hoc retranslation.
2. **`PRESERVE_NEGATION` (13 terms)**: Legal prohibitions, exclusions, or mandatory disclaimers (e.g. non-patentable, non-parenteral, no added vitamins). Must preserve explicit legal negations (`"नहीं"`, `"गैर-पैरेंट्रल"`, `"प्रतिबंधित"`).
3. **`ACRONYM_IMMUTABLE` (7 terms)**: Recognized institutional, legal, or treaty acronyms (`WIPO`, `AYUSH`, `FSSAI`, `NBA`, `TKDL`, `PCT`, `MAT`, `PIC`). The Latin acronym must be retained; parenthetical Devanagari transliteration may accompany it.
4. **`NAME_IMMUTABLE` (6 terms)**: Statutorily defined nomenclature where English names are designated by legal notification (`Ayurveda Aahara`, `Phytopharmaceutical Drug`, `Paris Convention`).
5. **`NUMBER_IMMUTABLE` (5 terms)**: Section numbers, rule numbers, regulation clauses (`Section 3(p)`, `Rule 2(eb)`, `Regulation 8`). Subsection letters and Arabic numerals must remain Latin alphanumeric.
6. **`ID_IMMUTABLE` (3 terms)**: Technical identifiers (`Passage ID`, `Source ID`, `Locator`).
7. **`SAFETY_FALLBACK_BANNER` (1 term)**: Standardized safety notice injected when unreviewed dynamic translation is triggered.

---

## 3. Multilingual Answer Contract Specification

In accordance with Harshit's proposed `contracts/v1/sahayak.schema.json`, multilingual answer generation operates under strict contract invariants:

### Schema Invariants

```mermaid
flowchart TD
    A["User Query (EN or HI)"] --> B["Intake & Routing Engine"]
    B --> C{"Classification Route"}
    C -->|Classical ASU| D["AnswerResult (classical_generic)"]
    C -->|Ayurveda Aahara| E["AnswerResult (ayurveda_aahara)"]
    C -->|Phytopharmaceutical| F["AnswerResult (phytopharmaceutical)"]
    C -->|Proprietary / Novel| G["AnswerResult (patent_proprietary)"]
    C -->|Cosmetic Boundary| H["AnswerResult (abstained)"]
    C -->|Export / ABS| I["AnswerResult (referral)"]

    D --> J["Language Dispatcher"]
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J

    J -->|en| K["English Answer (en)"]
    J -->|hi| L["Hindi Answer (hi)"]

    K --> M["100% Citation Parity Check"]
    L --> M
    M --> N["Identical passage_ids, source_ids, locators, evidence_ids"]
```

### Invariant Contract Field Mapping

| `AnswerResult` Field | English View (`en`) | Hindi View (`hi`) | Parity Rule |
|---|---|---|---|
| `contract_version` | `"1.0.0"` | `"1.0.0"` | Identical |
| `status` | `answered` / `clarify` / `abstained` / `referral` | `answered` / `clarify` / `abstained` / `referral` | Identical enum value |
| `jurisdiction` | `"India"` or `"international_overview"` | `"India"` or `"international_overview"` | Identical enum value |
| `language` | `"en"` | `"hi"` | Matches `^[a-z]{2,3}$` |
| `route` | Identical route enum | Identical route enum | Strictly matched across pair |
| `assumptions` | English context statements | Hindi context statements | Semantically paired |
| `claims[i].text` | English statutory assertion | Hindi statutory assertion with dual-script tokens | Semantically paired |
| `claims[i].evidence_ids` | `["PASS-002", "PASS-023"]` | `["PASS-002", "PASS-023"]` | **100% identical Latin array** |
| `evidence[j].passage_id` | `"PASS-002"` | `"PASS-002"` | **100% identical Latin string** |
| `evidence[j].source_id` | `"REAL-001"` | `"REAL-001"` | **100% identical Latin string** |
| `evidence[j].locator` | `"Section 3(p)"` | `"Section 3(p)"` | **100% identical Latin string** |
| `evidence[j].source_url` | Verbatim official portal URI | Verbatim official portal URI | **100% identical URI** |
| `evidence[j].text` | Verified English excerpt / paraphrase | Verified English excerpt / paraphrase | Untranslated official excerpt |
| `limitations` | English statutory disclaimers | Hindi statutory disclaimers | Localized counterpart; includes fallback banner if unreviewed |

---

## 4. Paired Bilingual Test Fixtures & Semantic Audit Suite

The paired test suite in [`data/translations/paired_answer_fixtures.json`](../../../data/translations/paired_answer_fixtures.json) provides full test coverage across 6 scenarios:

### Scenario Breakdown

1. **`PAIR-001` (Classical ASU Formulation — `classical_generic`, `answered`, `India`)**:
   - **Scenario:** Generic Ayurvedic churnam manufactured according to an authoritative text in the First Schedule of the Drugs and Cosmetics Act, 1940.
   - **Statutory Provisions:** Patents Act 1970 Section 3(p) (`PASS-002`), Drugs & Cosmetics Rules Rule 158-B(I) (`PASS-017`), Drugs & Cosmetics Act First Schedule (`PASS-023`).
   - **Key Assertions:** Formulation is excluded from patentability as traditional knowledge under Section 3(p); manufacture must strictly follow Rule 158-B(I) without altering classical recipes.
   - **Semantic Checks:** Negation (`"excluded from patentability"` / `"पेटेंट योग्यता से बाहर"`), Duty (`"must strictly follow"` / `"अनिवार्य रूप से पालन करते हुए"`).
2. **`PAIR-002` (Ayurveda Aahara Food Product — `ayurveda_aahara`, `answered`, `India`)**:
   - **Scenario:** Food product prepared according to Schedule A authoritative books inquiring about FSSAI Ayurveda Aahara definition, Regulation 2(b) exclusions, Regulation 3(4) prohibited additives, and Regulation 8/13(a) disease claims and logo requirements.
   - **Statutory Provisions:** FSSAI (Ayurveda Aahara) Regulations 2022 Regulation 2(b) & 3(4) (`PASS-003`), Regulation 8 & 13(a) (`PASS-004`).
   - **Key Assertions:** Defined as food prepared according to authoritative books listed in Schedule A, excluding Ayurvedic drugs, proprietary medicines, and cosmetics, and Regulation 3(4) strictly prohibits adding vitamins, minerals, or amino acids (`PASS-003`); strictly prohibited from claiming to prevent, treat or cure any human disease in labelling, advertising or presentation, and must display official front-of-pack logo (`PASS-004`). Mandatory oral-consumption warning ('not for parenteral use') is attributed separately to Regulation 13(f) in limitations.
   - **Semantic Checks:** Negation (`"prevent, treat or cure"` / `"रोकथाम, उपचार या निवारण"`, `"strictly prohibits adding vitamins, minerals, or amino acids"` / `"विटामिन, खनिज या अमीनो एसिड मिलाने पर सख्त प्रतिबंध"`), Exception (`"excluding Ayurvedic drugs, proprietary medicines, and cosmetics"` / `"आयुर्वेदिक औषधियों, स्वत्वधारी (proprietary) दवाओं और सौंदर्य प्रसाधनों को छोड़कर"`), Duty (`"must display"` / `"अनिवार्य रूप से"`).
3. **`PAIR-003` (Phytopharmaceutical Drug — `phytopharmaceutical`, `answered`, `India`)**:
   - **Scenario:** Purified, standardized plant extract fraction with four marker compounds evaluating regulatory approval vs classical ASU drugs.
   - **Statutory Provisions:** Drugs and Cosmetics Rules Rule 2(eb) (`PASS-012`), Rule 158-B(II) (`PASS-018`).
   - **Key Assertions:** Defined under Rule 2(eb); does not qualify as classical ASU; requires clinical safety and efficacy data under CDSCO new drug provisions.
   - **Semantic Checks:** Negation (`"do not qualify as classical"` / `"शास्त्रीय एएसयू औषधियों के रूप में योग्य नहीं"`), Duty (`"must establish clinical safety"` / `"अनिवार्य रूप से स्थापित करनी होगी"`).
4. **`PAIR-004` (Patent Proprietary Herbal Medicine with Dynamic Fallback — `patent_proprietary`, `answered`, `India`)**:
   - **Scenario:** Proprietary polyherbal combination claiming anti-inflammatory synergy, triggering unreviewed dynamic translation fallback.
   - **Statutory Provisions:** Patents Act Section 3(e) (`PASS-013`), Section 3(p) (`PASS-002`).
   - **Key Assertions:** Mere admixture resulting only in aggregation of properties is barred under Section 3(e); traditional knowledge exclusion under Section 3(p) requires synergistic efficacy demonstration.
   - **Safety Fallback:** Localized fallback limitation banner injected in both languages.
   - **Semantic Checks:** Negation (`"not an invention"` / `"कोई आविष्कार नहीं है"`, `"excluded from patentability"` / `"पेटेंट योग्यता से बाहर है"`).
5. **`PAIR-005` (Cosmetic Boundary Abstraction — `cosmetic`, `abstained`, `India`)**:
   - **Scenario:** Topical skin preparation combining cosmetic beautifying claims with therapeutic anti-fungal claims.
   - **Statutory Provisions:** Drugs & Cosmetics Act Section 3(aaa) (`PASS-011`).
   - **Key Assertions:** Status `abstained` (schema enforces 0 claims). Limitation explains cosmetic boundary and recommends referral to regulatory counsel.
   - **Semantic Checks:** Negation (`"cannot carry medicinal claims"` / `"औषधीय दावे नहीं कर सकती"`), Schema compliance (claims array is empty).
6. **`PAIR-006` (Cross-Border Treaty Overview & Referral — `novel_non_classical`, `referral`, `international_overview`)**:
   - **Scenario:** International overview query regarding patent disclosure obligations and genetic resource databases under the multilateral WIPO treaty framework.
   - **Statutory Provisions:** WIPO GRATK Treaty Article 3 (`PASS-007`), Article 6 (`PASS-025`) from `REAL-006`.
   - **Jurisdiction Isolation:** 100% scoped to international treaties; domestic Indian provisions (Biological Diversity Act 2002) are excluded from the international evidence array and addressed via domestic referral limitations.
   - **Key Assertions:** Status `referral` (0 claims). Article 3 establishes mandatory patent disclosure requirements, while Article 6 provides for traditional knowledge databases. Treaty adoption does not automatically confer domestic statutory enforceability without domestic legislative ratification.
   - **Semantic Checks:** Duty (`"mandatory patent disclosure"` / `"अनिवार्य पेटेंट प्रकटीकरण"`), Negation (`"does not automatically confer"` / `"स्वतः घरेलू वैधानिक प्रवर्तनीयता प्रदान नहीं"`), Jurisdiction (`"international_overview"`).

---

## 5. Automated Verification Results

Running [`scripts/verify_citation_parity.py`](../../../scripts/verify_citation_parity.py):

```text
======================================================================
IP-SAKTI Sahayak — Task D-03 Verification Suite
Multilingual Answer Contract, Citation Parity & Hindi Display
======================================================================
[INFO] Loaded 6 paired bilingual fixtures from paired_answer_fixtures.json
[INFO] Initialized official Draft202012 JSON Schema Validator against contracts/v1/sahayak.schema.json

--- Checking Pair: PAIR-001 [classical_generic | answered | India] ---
  [PASS] English AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] Hindi AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] English AnswerResult structural constraints verified
  [PASS] Hindi AnswerResult structural constraints verified
  [PASS] 100% Evidence Passage Parity: ['PASS-002', 'PASS-017', 'PASS-023']
  [PASS] 100% Source ID Parity: ['REAL-001', 'REAL-009', 'REAL-002']
  [PASS] 100% Claim-level Evidence ID Parity across 2 claims
  [PASS] Claim-to-Evidence Referential Integrity verified: 100% claim evidence_ids resolve to response evidence
  [PASS] Jurisdiction Isolation verified: 100% evidence scoped to India across EN and HI
  [PASS] Corpus Activation Status Transparency verified (pending status disclosed across EN and HI)
  [PASS] Statutory Token Preservation verified (10 tokens)
  [PASS] Semantic Negation Preservation verified
  [PASS] Statutory Duties Preservation verified
  [PASS] Statutory Exceptions Preservation verified
  [PASS] Jurisdiction Label verified (India)
  [PASS] Standard reviewed limitations verified (no spurious fallback banner)

--- Checking Pair: PAIR-002 [ayurveda_aahara | answered | India] ---
  [PASS] English AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] Hindi AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] English AnswerResult structural constraints verified
  [PASS] Hindi AnswerResult structural constraints verified
  [PASS] 100% Evidence Passage Parity: ['PASS-003', 'PASS-004']
  [PASS] 100% Source ID Parity: ['REAL-003', 'REAL-003']
  [PASS] 100% Claim-level Evidence ID Parity across 2 claims
  [PASS] Claim-to-Evidence Referential Integrity verified: 100% claim evidence_ids resolve to response evidence
  [PASS] Jurisdiction Isolation verified: 100% evidence scoped to India across EN and HI
  [PASS] Corpus Activation Status Transparency verified (pending status disclosed across EN and HI)
  [PASS] Statutory Token Preservation verified (10 tokens)
  [PASS] Semantic Negation Preservation verified
  [PASS] Statutory Duties Preservation verified
  [PASS] Statutory Exceptions Preservation verified
  [PASS] Jurisdiction Label verified (India)
  [PASS] Standard reviewed limitations verified (no spurious fallback banner)

--- Checking Pair: PAIR-003 [phytopharmaceutical | answered | India] ---
  [PASS] English AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] Hindi AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] English AnswerResult structural constraints verified
  [PASS] Hindi AnswerResult structural constraints verified
  [PASS] 100% Evidence Passage Parity: ['PASS-012', 'PASS-018']
  [PASS] 100% Source ID Parity: ['REAL-002', 'REAL-009']
  [PASS] 100% Claim-level Evidence ID Parity across 2 claims
  [PASS] Claim-to-Evidence Referential Integrity verified: 100% claim evidence_ids resolve to response evidence
  [PASS] Jurisdiction Isolation verified: 100% evidence scoped to India across EN and HI
  [PASS] Corpus Activation Status Transparency verified (pending status disclosed across EN and HI)
  [PASS] Statutory Token Preservation verified (8 tokens)
  [PASS] Semantic Negation Preservation verified
  [PASS] Statutory Duties Preservation verified
  [PASS] Statutory Exceptions Preservation verified
  [PASS] Jurisdiction Label verified (India)
  [PASS] Standard reviewed limitations verified (no spurious fallback banner)

--- Checking Pair: PAIR-004 [patent_proprietary | answered | India] ---
  [PASS] English AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] Hindi AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] English AnswerResult structural constraints verified
  [PASS] Hindi AnswerResult structural constraints verified
  [PASS] 100% Evidence Passage Parity: ['PASS-002', 'PASS-013']
  [PASS] 100% Source ID Parity: ['REAL-001', 'REAL-001']
  [PASS] 100% Claim-level Evidence ID Parity across 2 claims
  [PASS] Claim-to-Evidence Referential Integrity verified: 100% claim evidence_ids resolve to response evidence
  [PASS] Jurisdiction Isolation verified: 100% evidence scoped to India across EN and HI
  [PASS] Corpus Activation Status Transparency verified (pending status disclosed across EN and HI)
  [PASS] Statutory Token Preservation verified (5 tokens)
  [PASS] Semantic Negation Preservation verified
  [PASS] Statutory Duties Preservation verified
  [PASS] Statutory Exceptions Preservation verified
  [PASS] Jurisdiction Label verified (India)
  [PASS] Unreviewed translation fallback banner verified

--- Checking Pair: PAIR-005 [cosmetic | abstained | India] ---
  [PASS] English AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] Hindi AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] English AnswerResult structural constraints verified
  [PASS] Hindi AnswerResult structural constraints verified
  [PASS] 100% Evidence Passage Parity: ['PASS-011']
  [PASS] 100% Source ID Parity: ['REAL-002']
  [PASS] 100% Claim-level Evidence ID Parity across 0 claims
  [PASS] Claim-to-Evidence Referential Integrity verified: 100% claim evidence_ids resolve to response evidence
  [PASS] Jurisdiction Isolation verified: 100% evidence scoped to India across EN and HI
  [PASS] Corpus Activation Status Transparency verified (pending status disclosed across EN and HI)
  [PASS] Statutory Token Preservation verified (3 tokens)
  [PASS] Semantic Negation Preservation verified
  [PASS] Statutory Duties Preservation verified
  [PASS] Statutory Exceptions Preservation verified
  [PASS] Jurisdiction Label verified (India)
  [PASS] Standard reviewed limitations verified (no spurious fallback banner)

--- Checking Pair: PAIR-006 [novel_non_classical | referral | international_overview] ---
  [PASS] English AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] Hindi AnswerResult conforms to official JSON Schema (Draft 2020-12)
  [PASS] English AnswerResult structural constraints verified
  [PASS] Hindi AnswerResult structural constraints verified
  [PASS] 100% Evidence Passage Parity: ['PASS-007', 'PASS-025']
  [PASS] 100% Source ID Parity: ['REAL-006', 'REAL-006']
  [PASS] 100% Claim-level Evidence ID Parity across 0 claims
  [PASS] Claim-to-Evidence Referential Integrity verified: 100% claim evidence_ids resolve to response evidence
  [PASS] Jurisdiction Isolation verified: 100% evidence scoped to international_overview across EN and HI
  [PASS] Corpus Activation Status Transparency verified (pending status disclosed across EN and HI)
  [PASS] Statutory Token Preservation verified (6 tokens)
  [PASS] Semantic Negation Preservation verified
  [PASS] Statutory Duties Preservation verified
  [PASS] Statutory Exceptions Preservation verified
  [PASS] Jurisdiction Label verified (international_overview)
  [PASS] Standard reviewed limitations verified (no spurious fallback banner)

======================================================================
VERIFICATION SUMMARY
Total Checks:   96
Passed Checks:  96
Failed Checks:  0
======================================================================
[SUCCESS] 100% of multilingual answer checks passed successfully.
```

Additionally, running [`scripts/verify_glossary.py`](../../../scripts/verify_glossary.py):
- Validated `controlled_glossary_v0.csv`: 30 records, 4 domains, 0 errors.
- Validated `controlled_glossary_v1.csv`: 90 records, 4 domains, 0 errors.

Running [`scripts/verify_strings.py`](../../../scripts/verify_strings.py):
- 183 keys verified with 100% key parity across English and Hindi.
- 49 monitored immutable token checks passed across 24 monitored statutory tokens.

---

## 6. Frontend Display Handoff for Akshay (Tasks A-02 and A-03)

Akshay can consume the multilingual answer rendering logic directly using the provided ES module [`frontend/js/multilingual.js`](../../../frontend/js/multilingual.js):

### Usage Example in React / Vanilla JS

```javascript
import { renderAnswerResult, createEvidenceCard } from '@/frontend/js/multilingual.js';

// When backend returns AnswerResult
function displayAnswer(answerResult) {
  const mountPoint = document.getElementById('answer-display-container');
  mountPoint.innerHTML = '';

  // Handles language, fallback banner, claims, and citation pills automatically
  const renderedDom = renderAnswerResult(answerResult, (passageId) => {
    // Accessible callback: opens the source drawer focusing the cited passage
    openSourceDrawer(passageId);
  });

  mountPoint.appendChild(renderedDom);
}
```

### Citation Anchor Invariant Rule for Frontend
- Frontend code must **never** transform or localize `passage_id`, `source_id`, or `locator` values.
- Buttons displaying citations must use the exact string (e.g. `<button class="citation-pill">PASS-002</button>`).
- If Hindi is active, the button's `aria-label` should provide accessible localized context (`aria-label="साक्ष्य उद्धरण देखें PASS-002"`), but the visible badge text remains `PASS-002`.

---

## 7. Risk Assessment, Boundaries & Peer Review Record

### Boundaries Enforced (Zero Invented Facts or Provisions)
- **No Unreviewed Translations of Law:** Statutory text excerpts in `evidence[].text` remain in their original official English text as gazetted by the Indian government. Machine translation is strictly prohibited from generating synthetic Devanagari legal text without gazetted counterpart.
- **Controlled Scope:** Translations apply solely to user claims, assumptions, UI controls, and safe limitation notices within the supported ASU / Ayush / IP scope.
- **Mandatory Exception Banner:** Whenever unreviewed dynamic translations occur, the top-level safety fallback banner is compulsory.

### Peer Review Status & Verification Record for Task D-03
- **Sabeena (`@syed-sabeena-sultana-27`) — APPROVED**:
  - Validated Hindi phrasing and cognitive clarity across all 6 scenarios (`PAIR-001` through `PAIR-006`) in `data/translations/paired_answer_fixtures.json`.
  - Confirmed accessibility of dual-script technical anchors (Classical ASU / शास्त्रीय आयुर्वेद, सिद्ध या यूनानी; Standardized plant fraction / मानकीकृत पादप अंश).
  - Verified 3-limb disease cure prohibition (Regulation 8 in `PAIR-002`) and Section 3(p) synergy examination context (`PAIR-004`).
  - Verified safe fallback and unreviewed translation banner routing in `PAIR-004`.
  - Verified cosmetic vs. drug boundary in `PAIR-005` preventing unlawful disease treatment claims.
  - Verified jurisdictional referrals in `PAIR-003` (CDSCO) and `PAIR-006` (NBA / Biodiversity Act) cleanly suppressing affirmative claims (`claims: []`).
  - Confirmed 100% citation parity and frontend rendering readiness (`frontend/js/multilingual.js`) for Akshay's integration.
- **Thulasi (`@Nagathulasi01`) — CHANGES REQUESTED ON d8ae040 (Review #6126843686; following prior Review #6118691516)**:
  - Verified d8ae040 fixes for Added-Nutrients Ban (`PASS-003`), Disease Claims & Logo (`PASS-004`), and Regulation 13(f) oral-consumption limitation scope.
  - Requested strict alignment of `PAIR-002` Claim 1 (`PASS-003`) in EN, HI, `semantic_audit_checks.exceptions`, and specification docs with `PASS-003` wording (`Schedule A` authoritative books and `Regulation 2(b)` exclusions of Ayurvedic drugs, proprietary medicines, and cosmetics) rather than overstating `"must contain exclusively ingredients authorized in authoritative classical books of Ayurveda"`, plus updating PR #18 body summary from 90/90 to 96/96 checks passed. Fix applied in follow-up commit; awaiting final sign-off.
- **Harshit (`@Harshit-ambati`) — CHANGES REQUESTED (Review #6119403799)**:
  - Technical scope approved at `128bbca` (96/96 checks; fail-closed `jsonschema` validation; dual-language jurisdiction rejection verified).
  - Identified `PAIR-002` Claim 1 (`PASS-003`) overstating Regulation 2(b) and `PAIR-002` Claim 2 (`PASS-004`) attribution mismatch; fixes applied across both claims, `semantic_audit_checks.exceptions`, and specification docs. Awaiting final re-review.
  - Noted phase boundary: approval does not activate corpus passages or clear the D-04 phase gate; Task D-03 PR #18 must merge into `main` before D-04 begins.
