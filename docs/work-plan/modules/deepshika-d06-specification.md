# Task D-06 Specification: Trilingual Regression & Final Language Assets Verification

- **Task ID:** D-06 (`W15–W16`: Run translation regression and verify final language assets)
- **Module Owner:** Deepshika (`@deepshikapalepu20`)
- **Coordinating Owners:** Thulasi (`@Nagathulasi01`, domain terminology & corpus sync), Sabeena (`@syed-sabeena-sultana-27`, usability & walkthrough coordination), Harshit (`@Harshit-ambati`, evidence mapping & verification gates)
- **Prior Phase Gate Evidence (Verified on GitHub):**
  - **Prior Phase:** `D-05`
  - **Merged PR URL:** [https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/40](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/40)
  - **Merge Commit on `main`:** `998f0251bea700b26c8725f4d3e5a880535189a1` (`mergedAt: 2026-12-07T08:06:25Z`)
- **Branch:** `deepshika/d-06-phase-6`
- **Requested Reviewers:** Thulasi (`@Nagathulasi01`, terminology), Sabeena (`@syed-sabeena-sultana-27`, usability), Harshit (`@Harshit-ambati`, evidence mapping & technical check)

---

## 1. Buffer Scope & Post-`T-04` Regression Synchronization

In line with `docs/work-plan/modules/03-deepshika.md` (`W15–W16`: testing, repairs, packaging, and verification with zero new feature expansion), Task `D-06` executes trilingual (`en`, `hi`, `te`) end-to-end regression across **intake, answer, uncertainty, source cards, and referral**, resolves the non-blocking post-`T-04` ([PR #33](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/33) @ `c7bb99b`) synchronization notes flagged in `D-05` [PR #40](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/40), and verifies the final submission language manifest.

### Post-`T-04` Repairs Applied in `D-06`
1. **Paired Answer Fixtures Synced to Merged `T-04`–`T-06` Corpus (`data/translations/paired_answer_fixtures.json`):**
   - Synchronized all `42` evidence passage objects across `21` language-scenario variants (`7` scenarios x `3` languages) strictly with [`data/corpus/passages.csv`](../../../data/corpus/passages.csv) (`source_title`, `locator`, `source_url`, `paraphrased_content` -> `text`).
   - Replaced legacy broken `ayush.gov.in` / old `indiacode.nic.in` / old `fssai.gov.in` / old `ipindia.gov.in` links in fixture excerpts with verified `T-04`–`T-06` canonical official HTTP-200 URLs (`cdsco.gov.in`, `ipindia.gov.in`, `stg-old.fssai.gov.in`, `wipo.int`, verified by `scripts/check_source_links.py`).
   - Resolved **`RCA-023`** (`PAIR-003` Claim 2): updated `PAIR-003` Claim 2 across `en`, `hi`, `te` and `immutable_tokens` to cite **`PASS-022`** (`REAL-012`, `Drugs Rules 1945 GSR 918(E)`, `Schedule Y Appendix I B`) instead of `PASS-018` (`Rule 158-B(II)` for P&P ASU), preserving phytopharmaceutical clinical/submission duties and non-classical negations.
   - Resolved **`RCA-024`** (`PAIR-004` `PASS-019`): updated `PAIR-004` across `en`, `hi`, `te` and `immutable_tokens` to cite **`Guidelines for Processing of Patent Applications relating to Traditional Knowledge and Biological Material 2012`** and **`Paragraph 14 (Guiding Principles 2 3 & 6) & Paragraph 15`** (replacing `Paragraph 4.1`), while preserving zero semantic reversals across duties, exceptions, negations (`"చట్టానికి అదనంగా"`, `"स्वचालित वैधानिक अपवाद नहीं है"`), and `India` jurisdiction scope.
2. **UI Dictionaries Synced (`data/translations/ui_strings_{en,hi,te}.json`):**
   - Updated `intake.questions.q_ingr.help_text` (`54` -> `items 1-54 plus 54A-54D`) to align with `T-04` `PASS-023` (`First Schedule`) across `en`, `hi`, and `te`.
   - Updated `routes.phytopharmaceutical.statutory_ref` (`Schedule Y` -> `Schedule Y Appendix I B`) across `en`, `hi`, and `te` to match `T-04` `PASS-022`.
   - Updated `brand.version_tag` to `"v1.0.0-d06"` across all 3 dictionaries.
3. **Quarantined & Out-of-Scope Status Badge Repairs (`frontend/screens/sources.html`, `frontend/js/multilingual.js`, `frontend/js/source-drawer.js`):**
   - Mapped `preliminary_out_of_scope_for_formulation` (`PASS-001`) explicitly to a localized **"Out of Scope / Excluded"** (`insufficient` / `rejected`) status badge across `en`/`hi`/`te` instead of falling through to `"Pending Activation"`.
   - Mapped `unverified_source_url_404` (`PASS-034`) and `superseded_quarantined_2014_abs` (`PASS-032`) / `omitted_superseded_gsr360e` (`PASS-029`) consistently in `createEvidenceCard`, `sources.html`, and `openSourceDrawer`.
4. **Home Corpus Status Note Refresh (`frontend/screens/home.html`, `frontend/js/strings.js`):**
   - Updated `home_corpus_note` across `en`/`hi`/`te` from `"T-04 in review: 20 source records and 37 staged passages"` to reflect merged `T-01–T-06` (`21` official-source records, `40` passages including `PASS-040`, `t06-handover-v1.1`, `3` H-02 SQLite-activated with [Issue #35](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/38) manifest refresh merged, quarantined/unverified excluded, `MOCK_MODE=true` in frontend).
5. **Final Language Manifest & Fidelity Ledger (`data/translations/frozen_language_manifest.json`, `data/translations/multilingual_fidelity_scores.json`):**
   - Bumped manifest to `d06-final-language-freeze-v1` (`frozen_for_submission_d06`) anchored to `D-05` merge commit `998f0251bea700b26c8725f4d3e5a880535189a1`, with recomputed canonical UTF-8 LF SHA-256 digests across all 6 frozen assets.

---

## 2. Trilingual Regression Coverage Summary (`en`, `hi`, `te`)

| Flow Area | Verified Behaviour & Invariants Across EN / HI / TE | Verification Scripts |
|---|---|---|
| **Glossary & Statutory Tokens** | `30` terms (`v0`) & `90` terms (`v1`) across 4 domains; `183/183` UI keys non-empty; `98/98` per-key statutory token checks (`Section`, `Rule`, `Regulation`, `Q-*`, `AYUSH`, `FSSAI`, `NBA`, `TKDL`, `WIPO`) | `scripts/verify_glossary.py`, `scripts/verify_strings.py` |
| **Intake Flow** | `validateIntakeForm` localized errors across `en`/`hi`/`te`; `?lang=` URL persistence; `First Schedule` `items 1-54 plus 54A-54D` and `Schedule Y Appendix I B` copy parity | `scripts/test_d06_e2e.mjs`, `scripts/verify_frontend_a11y.mjs` |
| **Answer & Uncertainty** | `135/135` `AnswerResult` & `ReferralPacket` checks across `PAIR-001`–`PAIR-007` (`answered`, `clarify`, `abstained`, `referral`); zero critical legal-duty, exception, negation, or jurisdiction reversal; unsupported language (`fr`) suppresses unreviewed findings unless verified English fallback exists | `scripts/verify_citation_parity.py`, `scripts/test_answer_screen.mjs`, `scripts/test_d06_e2e.mjs` |
| **Source Cards & Drawer** | `100%` unchanged `passage_id` and `source_id` order after switching `en`/`hi`/`te`; `preliminary_out_of_scope_for_formulation`, `unverified_source_url_404`, `omitted_superseded_gsr360e`, and `reviewed_t04_pending_activation` render localized safety badges; unavailable drawer localizes labels and disables copy | `scripts/verify_d06_regression.py`, `scripts/test_d05_fixes.mjs`, `scripts/test_d06_e2e.mjs` |
| **Referral Packet Flow** | `PAIR-006` / `PAIR-007` Draft 2020-12 `ReferralPacket` `evidence_ids` invariant across `en`/`hi`/`te`; explicit `JSON` and `Text (.txt)` download labels (`0` `PDF` references); `?lang=hi` / `?lang=te` round-trips preserved | `scripts/test_language_roundtrip.mjs`, `scripts/verify_citation_parity.py`, `scripts/test_d06_e2e.mjs` |

---

## 3. Accessibility Findings & Screen-Reader Parity

Verified statically and in headless JS DOM simulation across all 5 HTML screens (`home.html`, `intake.html`, `answer.html`, `sources.html`, `referral.html`) via `scripts/verify_frontend_a11y.mjs`, `scripts/check_a01.py`, `scripts/check_a02.py`, and `scripts/check_a03.py`:
- **Pass:** Every screen preserves a localized skip-to-content link, `<html lang>` update, `:focus-visible` outlines, Indic font fallback rules, `role="alert"` / `aria-live="polite"` uncertainty banners, keyboard-focusable citation pills, modal focus return in `source-drawer.js`, and URL-only `?lang=` persistence without prohibited local-storage writes.
- **Limitation:** Browser/AT compatibility checks inspect DOM attributes, CSS rules, and simulated handlers rather than live screen-reader (NVDA/VoiceOver/TalkBack) testing in a real browser.

---

## 4. Delivered Assets Inventory

- **Glossaries:** [`data/glossary/controlled_glossary_v0.csv`](../../../data/glossary/controlled_glossary_v0.csv) (`30` terms), [`data/glossary/controlled_glossary_v1.csv`](../../../data/glossary/controlled_glossary_v1.csv) (`90` terms)
- **Dictionaries & Fixtures:** [`data/translations/ui_strings_en.json`](../../../data/translations/ui_strings_en.json), [`data/translations/ui_strings_hi.json`](../../../data/translations/ui_strings_hi.json), [`data/translations/ui_strings_te.json`](../../../data/translations/ui_strings_te.json) (`183` keys each), [`data/translations/paired_answer_fixtures.json`](../../../data/translations/paired_answer_fixtures.json) (`7` scenario sets x `3` languages)
- **Manifest, Scoring & Walkthrough Protocol:** [`data/translations/frozen_language_manifest.json`](../../../data/translations/frozen_language_manifest.json) (`d06-final-language-freeze-v1`), [`data/translations/multilingual_fidelity_scores.json`](../../../data/translations/multilingual_fidelity_scores.json), [`data/translations/walkthrough_ledger_template.csv`](../../../data/translations/walkthrough_ledger_template.csv), [`data/translations/README.md`](../../../data/translations/README.md)
- **Frontend Trilingual Modules & Screens:** [`frontend/js/strings.js`](../../../frontend/js/strings.js), [`frontend/js/i18n.js`](../../../frontend/js/i18n.js), [`frontend/js/multilingual.js`](../../../frontend/js/multilingual.js), [`frontend/js/source-drawer.js`](../../../frontend/js/source-drawer.js), [`frontend/js/validate.js`](../../../frontend/js/validate.js), [`frontend/screens/home.html`](../../../frontend/screens/home.html), [`frontend/screens/sources.html`](../../../frontend/screens/sources.html), [`frontend/screens/answer.html`](../../../frontend/screens/answer.html), [`frontend/screens/referral.html`](../../../frontend/screens/referral.html)
- **Verification Scripts:** [`scripts/verify_d06_regression.py`](../../../scripts/verify_d06_regression.py), [`scripts/test_d06_e2e.mjs`](../../../scripts/test_d06_e2e.mjs) (alongside `verify_glossary.py`, `verify_strings.py`, `verify_citation_parity.py`, `test_d04_guards.py`, `verify_frontend_a11y.mjs`, `test_answer_screen.mjs`, `test_language_roundtrip.mjs`, `verify_d05_freeze.py`, `test_d05_guards.py`, `test_d05_fixes.mjs`)

---

## 5. Honest Language-Limit Notes & Open Blockers

1. **No External Legal Expert or Certified Translator Sign-Off (`external_legal_expert_count: 0`):** All bilingual checks were conducted by student teammates (`@Nagathulasi01`, `@Harshit-ambati`, `@syed-sabeena-sultana-27`, `@deepshikapalepu20`), not licensed IP attorneys or certified legal translators (`legal_certification_claimed: false`).
2. **Held-Out 30-Case Multilingual Benchmark Pending (`0 / 60` variants scored):** `Sa-03` ([PR #42](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/42) @ `fce7682`) froze `120` **English-only** canonical cases (`language=en`); the `30` Hindi + `30` Telugu scenario variants (`60` pairs) and human `1–5` meaning scores remain unexecuted.
3. **External Consenting Walkthroughs Pending (`0 / 6–8` external sessions completed):** `walkthrough_ledger_template.csv` intentionally remains unpopulated (`0` synthetic participant rows) until `Sa-05` external walkthroughs run against wired API integration.
4. **Live Non-English Backend Retrieval & Frontend `MOCK_MODE` Boundaries:**
   - Open [PR #30](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/30) (`A-04` live API wiring) and open [PR #37](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/37) (`Issue #34` Hindi fallback & non-Latin FTS5 query handling) are not yet merged on `main`; the frontend still defaults to `MOCK_MODE=true`.
   - Live SQLite corpus activation covers `3` passages (`PASS-002`, `PASS-003`, `PASS-004`) while reviewed `T-04` passages await activation; SQLite FTS5 indexing on `main` targets ASCII/English statutory keywords, requiring English fallback notices for dynamic non-English retrieval.
5. **Local Python Test Runner Limitation:** `pytest` is not installed in the local Python environment (`python -m pytest` reported `No module named pytest`), so backend Python unit tests under `backend/tests/` were not executed in this environment.
