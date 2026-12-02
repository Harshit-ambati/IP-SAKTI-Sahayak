# Deepshika Module Specification: Regional Language (Telugu) Core Flow, Paired Evidence Checks & Three-Language Acceptance (Task D-04)

- **Task ID:** D-04
- **Module Owner:** Deepshika Palepu (Multilingual experience, terminology, translation quality, and accessibility)
- **Target Window:** Weeks 9–10
- **Status:** Open for Independent Peer Review (`deepshika/d-04-phase-4`)
- **Preceding Merged Phase:** D-03 — [PR #18](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/18) merged into `main` at commit `cc44e3ec480a1fd4842e0b53144c9fd3061ea0d5`
- **Prior Merged Phases:**
- D-02 — [PR #10](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/10) merged into `main` at commit `e7e5b8c7bba23f9fd6a6bf9d734a275e3166b3fc`
- D-01 — [PR #2](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/2) merged into `main` at commit `95504a35e80f60acd773bcf51f8d50a2a5e8ec41`

---

## 1. Entry Gate & Competent Reviewer Verification

1. **Mandatory Phase Gate Verified:**
   - Checked `origin/main` prior to branch creation: PR #18 (`Task D-03`) is merged into `main` at commit `cc44e3ec480a1fd4842e0b53144c9fd3061ea0d5` (`2026-12-01`).
   - Branch `deepshika/d-04-phase-4` was created cleanly from `origin/main` (`3d0ef99`).
2. **Selected Regional Language & Competent Reviewer Audit:**
   - **Selected Regional Language:** **Telugu (`te`, తెలుగు)**, consistent with the kickoff candidate evaluation in [deepshika-d01-specification.md](deepshika-d01-specification.md) Section 2.2, `regional_term_candidate` entries in [controlled_glossary_v1.csv](../../../data/glossary/controlled_glossary_v1.csv), and `LanguageEnum.TE = "te"` in [schemas.py](../../../backend/app/models/schemas.py).
   - **Team Reviewer Roster for Telugu (`te`):**
     - **Author:** Deepshika Palepu (`@deepshikapalepu20`) — Native/Bilingual Telugu.
     - **Independent Terminology & Statutory Reviewer:** Thulasi (`@Nagathulasi01`) — Native/Bilingual Telugu.
     - **Independent Evidence Mapping & Technical Reviewer:** Harshit Ambati (`@Harshit-ambati`) — Native/Bilingual Telugu.
     - **Usability & Benchmark Flow Reviewer:** Sabeena (`@syed-sabeena-sultana-27`) — UI task flow, clarity, and accessibility check (does not independently certify Telugu legal phrasing).
   - **Reviewer Availability & Uncertainty Gate (Reported Gap):**
     - No external certified legal translator is assumed available.
     - Until Thulasi (`@Nagathulasi01`) and Harshit (`@Harshit-ambati`) complete independent Telugu sign-off on PR D-04, UI screens display an explicit pending-review notice (`regional_review_notice`) when `te` is selected, and any unreviewed dynamic translation or unsupported language (`resolveSupportedLanguage`) falls back to English inside an alert uncertainty banner (`role="alert"`).

---

## 2. Deliverables Delivered in Task D-04

1. **Telugu UI Localization Dictionary ([`data/translations/ui_strings_te.json`](../../../data/translations/ui_strings_te.json)):**
   - **183 keys** matching `ui_strings_en.json` and `ui_strings_hi.json` with 100% recursive key parity.
   - Preserves all **24 monitored statutory tokens** (`Q-USE`, `Q-INGR`, `Q-FORM`, `Q-ROUTE`, `Q-FOOD-TEXT`, `Q-FOOD-CLAIM`, `Q-FOOD-SYN`, `Q-COSM-CLAIM`, `Section 3(a)`, `Section 3(h)`, `Section 3(p)`, `Section 3(e)`, `Section 3(aaa)`, `Rule 2(eb)`, `Regulation 2(b)`, `Regulation 8`, `Regulation 3(4)`, `Ayurveda Aahara`, `Phytopharmaceutical Drug`, `WIPO`, `AYUSH`, `FSSAI`, `NBA`, `TKDL`) across **49 instances** in exact Latin script.
2. **Core Frontend Screens & Trilingual Rendering (`frontend/`):**
   - Enabled English (`en`), Hindi (`hi`), and Telugu (`te`) in [`frontend/screens/home.html`](../../../frontend/screens/home.html), [`frontend/screens/intake.html`](../../../frontend/screens/intake.html), and [`frontend/screens/answer.html`](../../../frontend/screens/answer.html).
   - Updated [`frontend/js/strings.js`](../../../frontend/js/strings.js) (121 top-level UI keys across `en`, `hi`, `te`), [`frontend/js/state.js`](../../../frontend/js/state.js) (URL `?lang=` persistence without persistent browser storage), [`frontend/js/validate.js`](../../../frontend/js/validate.js) (trilingual validation messages), and [`frontend/js/multilingual.js`](../../../frontend/js/multilingual.js) (supporting `answered`, `clarify`, `abstained`, `referral`, `ReferralPacket` summary rendering, and unified `evaluateAnswerFallback` logic that inspects raw response language before English normalization and suppresses unreviewed `answer_text` and `claims` unless an English fallback is supplied).
   - Updated [`scripts/multilingual_renderer.py`](../../../scripts/multilingual_renderer.py) for `en`, `hi`, and `te` HTML rendering, displaying original English claims (`lang="en"`) when supplied on unreviewed fallback and suppressing unreviewed translated claim text otherwise.
3. **Keyboard Accessibility & Responsive Readability ([`frontend/css/sakti.css`](../../../frontend/css/sakti.css)):**
   - Added `<a class="skip-link" href="#main">` across all three core screens and Escape-to-Home return on `home.html` Scope Notice.
   - Added high-contrast `:focus-visible` outlines (`3px solid #2563eb`), Indic script font fallback stack (`"Noto Sans Devanagari", "Noto Sans Telugu"`), dark readable dropdown option styling, and `@media (max-width: 600px)` `44px` minimum touch targets.
4. **Trilingual Paired Prompts, Answer Fixtures & Referral Packets ([`data/translations/paired_answer_fixtures.json`](../../../data/translations/paired_answer_fixtures.json)):**
   - Extended `PAIR-001` through `PAIR-006` with `paired_intake_prompts` (`en`/`hi`/`te`), full `te` `AnswerResult` objects, `te` semantic audit rules (`negations`, `duties`, `exceptions`, `jurisdiction_label`), and `ReferralPacket` on `PAIR-006` (`international_overview`).
   - Added **`PAIR-007` (`unknown` / `clarify` / `India`)** with paired intake prompts, `AnswerResult` (`en`/`hi`/`te`), and `ReferralPacket` (`en`/`hi`/`te`), covering all 4 `AnswerResult.status` values (`answered`, `abstained`, `referral`, `clarify`).
   - `PAIR-003` aligns strictly with `Rule 2(eb)` (`PASS-012`), specifying qualitative and quantitative assessment of a defined minimum of four bioactive or phytochemical compounds (removing the wider `"analytical marker"` phrasing across `en`, `hi`, and `te`).
   - `PAIR-004` removes the unsupported Section 3(p) synergy-exception wording across `en`, `hi`, and `te`, clarifying that `Section 3(p)` provides no express synergy exception and citing the Traditional Knowledge Examination Guidelines (`Paragraph 4.1`, `PASS-019` / `REAL-010`) separately as an examination factor rather than a statutory exception, while preserving `UNREVIEWED_FALLBACK_BANNER_TE` when unreviewed dynamic translation applies.
   - All fixtures explicitly preserve `review_status: "pending"` (`reviewed_t02_pending_activation`) without asserting corpus activation or legal certification.
5. **Upgraded Automated Verification Suites:**
   - [`scripts/verify_strings.py`](../../../scripts/verify_strings.py): Enforces 100% key parity, non-empty leaves, and 98 per-key statutory token checks across `en`, `hi`, and `te`.
   - [`scripts/verify_citation_parity.py`](../../../scripts/verify_citation_parity.py): Enforces **135 checks** across 7 scenario sets (`en`, `hi`, `te`), including Draft 2020-12 JSON Schema validation (`AnswerResult` and `ReferralPacket`), paired intake prompts, 100% citation-ID parity, claim-to-evidence resolution, corpus record resolution against `data/corpus/passages.csv` (`source_id`, `jurisdiction`, and `review_status` parity), per-packet `ReferralPacket` jurisdiction and jurisdiction-scoped evidence resolution, pending corpus disclosure, semantic fidelity, and fail-closed `jsonschema` enforcement.
   - [`scripts/test_d04_guards.py`](../../../scripts/test_d04_guards.py): Verifies 8 negative/regression guard tests (rejecting Telugu `ReferralPacket` jurisdiction swaps, nonexistent or wrong-jurisdiction referral IDs, `pending`-to-`stale` corpus status drift across EN/HI/TE, and unreviewed claim leakage in fallback rendering).
   - [`scripts/verify_frontend_a11y.mjs`](../../../scripts/verify_frontend_a11y.mjs): Verifies `frontend/js/strings.js` trilingual parity (`121` keys), reviewer status gates, unsupported-language uncertainty behavior, `renderAnswerResult` unreviewed claim suppression / English fallback, skip links, enabled language controls, and CSS focus/mobile rules.
   - [`scripts/test_answer_screen.mjs`](../../../scripts/test_answer_screen.mjs): Directly executes [`frontend/screens/answer.html`](../../../frontend/screens/answer.html)'s module script across 5 scenarios (unsupported `'fr'` without/with English fallback, unreviewed `'te'` without English fallback, `clarify` abstention suppression, and reviewed `'te'` rendering), asserting identical fallback gating across `#answer-text`, `#abstain-desc`, and `#claims-container`.

---

## 3. Observed Verification Results

1. **`python -B scripts/verify_citation_parity.py`**:
   - **Observed result:** **135 / 135 checks PASSED (0 failed)** across `PAIR-001` through `PAIR-007` (`en`, `hi`, `te`), `AnswerResult` & `ReferralPacket` Draft 2020-12 schemas, 100% citation-ID parity, corpus `passages.csv` status/jurisdiction alignment, and referral evidence resolution.
2. **`python -B scripts/test_d04_guards.py -v`**:
   - **Observed result:** **PASSED (`Ran 8 tests`, `OK`)** — confirms fail-closed rejection of referral jurisdiction switches, nonexistent/wrong-jurisdiction referral passage IDs, stale corpus status drift, and unreviewed claim rendering during fallback.
3. **`node scripts/test_answer_screen.mjs`**:
   - **Observed result:** **PASSED (`5 / 5` direct `answer.html` screen scenarios)** — confirms unsupported `'fr'` and unreviewed `'te'` fallback consistently suppresses or replaces both `answer_text` (`#answer-text` / `#abstain-desc`) and `claims` (`#claims-container`).
4. **`python -B scripts/verify_strings.py`**:
   - **Observed result:** **PASSED** — 100% recursive key parity across **183 keys** (`ui_strings_en.json`, `ui_strings_hi.json`, `ui_strings_te.json`) and **98 per-key statutory token checks** (`49` instances × `2` target locales across `24` monitored tokens).
5. **`python -B scripts/verify_glossary.py`**:
   - **Observed result:** **PASSED** — `controlled_glossary_v0.csv` (30 terms) and `controlled_glossary_v1.csv` (90 terms across 4 domains).
6. **`node scripts/verify_frontend_a11y.mjs`**:
   - **Observed result:** **PASSED** — `121` top-level `frontend/js/strings.js` entries verified across `en`, `hi`, `te`; reviewer status, unsupported-language uncertainty fallback, and `renderAnswerResult` fallback suppression/English display verified; all 3 HTML screens (`home.html`, `intake.html`, `answer.html`) and `sakti.css` accessibility/responsive rules verified.
7. **`python -B scripts/check_contracts.py` & `python -B scripts/test_contracts.py`**:
   - **Observed result:** **PASSED** (`no_approved_evidence.json` validated; `4` contract tests passed).
8. **`python -B scripts/multilingual_renderer.py`**:
   - **Observed result:** **Exit 0** — renders `PAIR-001` in Telugu and `PAIR-004` in both suppressed-claim and original-English fallback modes.
9. **`git diff --check origin/main...HEAD`**:
   - **Observed result:** **Exit 0** (0 trailing whitespace or merge conflict markers).
10. **Missing / Blocked Dependencies Observed Honestly:**
   - `pytest` (`backend/tests/`): Not installed in local Python 3.11 environment (`No module named pytest`).
   - GitHub CLI (`gh`): Not authenticated locally (`gh auth login` required).
   - Live browser click-through & live FastAPI backend integration (`MOCK_MODE = true` in `frontend/js/api.js`): Frontend remains in `MOCK_MODE = true` pending integration testing in A-04 / D-05.

---

## 4. Requested Peer Reviews for Task D-04

- **Thulasi (`@Nagathulasi01`):** Telugu (`te`) legal terminology accuracy across `ui_strings_te.json` and `PAIR-001`–`PAIR-007` (statutory negations, duties, exceptions, and `Schedule A` / `Section 3` / `Regulation` fidelity).
- **Sabeena (`@syed-sabeena-sultana-27`):** Core-flow usability, keyboard navigation, responsive readability, and abstention/clarification/referral task completion across English, Hindi, and Telugu screens.
- **Harshit (`@Harshit-ambati`):** Evidence mapping, 100% EN/HI/TE citation-ID parity, Draft 2020-12 `AnswerResult` / `ReferralPacket` schema validation, jurisdiction isolation, and unreviewed translation uncertainty fallback behavior.
