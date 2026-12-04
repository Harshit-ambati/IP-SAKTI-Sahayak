# Task D-05 Specification: Usability Repairs, Resource Freeze & Multilingual Fidelity Assessment

- **Task ID:** D-05 (`W11–W14`: Resolve usability issues, freeze language resources, and score multilingual fidelity)
- **Module Owner:** Deepshika (`@deepshikapalepu20`)
- **Coordinating Owners:** Sabeena (`@syed-sabeena-sultana-27`, usability walkthrough & benchmark), Thulasi (`@Nagathulasi01`, domain terminology), Harshit (`@Harshit-ambati`, evidence mapping & freeze verification)
- **Prior Phase Gate Evidence (Verified on GitHub):**
  - **Prior Phase:** `D-04`
  - **Merged PR URL:** [https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/27](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/27)
  - **Merge Commit on `main`:** `54c6457b9b6939687e9959f4e6819f560ef3f878` (merged `2026-12-03T15:40:39Z`)
- **Branch:** `deepshika/d-05-phase-5`
- **Requested Reviewers:** Thulasi (`@Nagathulasi01`, terminology), Sabeena (`@syed-sabeena-sultana-27`, usability), Harshit (`@Harshit-ambati`, evidence mapping & technical check)

---

## 1. Scope & Summary of Completed Independent Work

This phase resolves observed confusing terms, missing/misleading UI labels, and citation-display failures surfaced during `D-04` peer reviews ([PR #27](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/27)) and GitHub defect tracking ([Issue #36](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/36)), freezes the release-candidate language assets under deterministic UTF-8 LF checksums, documents the consenting-user walkthrough protocol with Sabeena, and records multilingual fidelity scores with explicit denominators and reviewer qualifications.

Where cross-module dependencies are still open on GitHub (30-case `Sa-03` multilingual prompt expansion, `T-04` [PR #33](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/33), `A-04` [PR #30](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/30), `Su-02 #34` [PR #37](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/37), and live `6–8` external participant walkthrough runs under `Sa-05`), D-05 completes all independent fixes, freeze artifacts, and baseline scoring honestly without inventing unexecuted human scores or closed integrations.

---

## 2. Before vs. After Fixes (Confusing Terms, Missing Labels & Citation-Display Failures)

| Defect / Finding Source | Before (Observed on `main` `54c6457`) | After (Fixed in D-05) | Files Changed |
|---|---|---|---|
| **Issue #36:** Referral download button advertised PDF despite exporting JSON & `.txt` | `ui_strings_{en,hi,te}.json` (`referral.download_btn`) and `i18n.js` (`FALLBACK_DICTIONARIES`) set `#btn-download-json` to `(JSON/PDF)`; `#btn-download-txt` in Hindi/English lacked explicit `"Text"` wording. | Updated `referral.download_btn` in `ui_strings_{en,hi,te}.json`, `i18n.js`, and `referral.html` to explicit `(JSON)` labels and updated `#btn-download-txt` across `en`/`hi`/`te` to explicit `"Download Text Summary (.txt)"` / `"टेक्स्ट सारांश डाउनलोड करें (.txt)"` / `"టెక్స్ట్ సారాంశాన్ని డౌన్‌లోడ్ చేయండి (.txt)"`. Zero `PDF` references remain. | `data/translations/ui_strings_{en,hi,te}.json`, `frontend/js/i18n.js`, `frontend/screens/referral.html` |
| **PR #27 Review (`@Nagathulasi01`):** Optional Telugu phrasing polish notes (`PAIR-004`, `PAIR-005`, `PAIR-007`) | `PAIR-004` (`te`) Claim 3 used `"చట్టానికి భిన్నంగా"` (`"contrary to"` nuance); `PAIR-005` (`te`) `limitations[0]` added `"వ్యాధి"` (`disease`); `PAIR-007` (`te`) `limitations[1]` repeated `"ఎప్పుడూ ... ఎన్నటికీ"`. | Refined to `"చట్టానికి అదనంగా"` (`PAIR-004`), `"చికిత్సా క్లెయిమ్‌లతో"` (`PAIR-005`), and `"స్వయంచాలకంగా ... ఎన్నటికీ మార్చబడదు"` (`PAIR-007`) while keeping 135/135 parity and all Latin-script tokens intact. | `data/translations/paired_answer_fixtures.json` |
| **Clarity & Stale Disclosure Audit (`ui_strings_en.json`, `strings.js`, `home.html`)** | `q_food_claim.help_text` & `q_food_syn.help_text` contained duplicated `(Ayurveda Aahara)`; `safety.unverified_translation_title` read `"Unverified Translation Fallback Banner"`; `home_corpus_note` & `home_status_lang_review_note` still reported `"T-03 in review: 12 official-source..."` and `"Telugu strings pending independent peer sign-off"`. | Removed duplicate `(Ayurveda Aahara)` strings, renamed title to `"Unreviewed Translation Notice"`, standardized `brand.version_tag` to `"v1.0.0-rc-d05"` across all 3 dictionaries, and updated corpus/language status notes on `home.html` and `strings.js` to reflect merged `T-01–T-03` (`20` sources / `37` staged / `3` H-02 SQLite) and merged `D-04` team reviews accurately. | `data/translations/ui_strings_{en,hi,te}.json`, `frontend/js/strings.js`, `frontend/screens/home.html` |
| **Citation-Display Failure 1 (`source-drawer.js`, `answer.html`):** Unavailable/cross-jurisdiction drawer unlocalized & stale | `openUnavailableSourceDrawer` left all 8 modal labels in raw English (or stale language from prior drawer), left `#drawer-copy-btn` enabled for `"UNAVAILABLE"`, kept stale `#drawer-copy-status`, and `answer.html` passed a hardcoded English reason even in `hi`/`te`. | Added shared `applyDrawerLabels(overlay, lang)` for both normal & unavailable drawers, cleared copy status & disabled `#drawer-copy-btn` on unavailable records, bound drawer copy status to active drawer language (`overlay.dataset.drawerLang`), and localized cross-jurisdiction/missing citation reason across `en`/`hi`/`te` in `answer.html`. | `frontend/js/source-drawer.js`, `frontend/screens/answer.html` |
| **Citation-Display Failure 2 (`sources.html`, `multilingual.js`, `source-drawer.js`):** Raw status tokens & partial-record `"undefined"` gaps | `sources.html` displayed raw internal codes (`synthetic-fixture`, `reviewed_t02_pending_activation`, `pending`); `createEvidenceCard` & `normalizeEvidenceForCard` risked `"undefined"` badges on partial API objects or raw T-02/T-03 status keys. | Added localized `formatStatusBadge` in `sources.html`, `"—"` field fallbacks in `answer.html`/`sources.html`/`source-drawer.js`/`multilingual.js`, and mapped `reviewed_t0*_pending_activation` / superseded statuses cleanly in `createEvidenceCard`. | `frontend/screens/sources.html`, `frontend/screens/answer.html`, `frontend/js/multilingual.js`, `frontend/js/source-drawer.js` |

---

## 3. Consenting-User Walkthrough Protocol & Recorded Status (With Sabeena)

- **Ledger Template:** [`data/translations/walkthrough_ledger_template.csv`](../../../data/translations/walkthrough_ledger_template.csv) (0 pre-populated participant rows; anonymized schema capturing consent confirmation, participant non-expert background, language tested, task completion, `1–5` comprehension score, confusing terms, and citation-display defects).
- **Participant Qualification Boundary:** Walkthrough participants assess **navigation clarity, task completion, and plain-language comprehension only**. Participants are **never** presented as legal experts, and walkthrough results never substitute for legal review. No PII or sensitive formulation recipes are stored (`sessionStorage` handoffs remain cleared on load/pagehide).
- **Observed Status vs. Pending Sessions:**
  - **Team Internal Walkthroughs & Defect Reports Executed (`3` recorded inputs):**
    1. Sabeena (`@syed-sabeena-sultana-27`, PR #27 usability walkthrough across all 5 core screens + `PAIR-007` across `en`/`hi`/`te`, verifying 100% automated parity/a11y checks at `1908971`).
    2. Harshit (`@Harshit-ambati`, Issue #36 referral JSON/text label mismatch discovery on `main` `1a9a26d`).
    3. Suresh & Harshit (`@suresh4330`, `@Harshit-ambati`, Issue #34 live `/api/v1/answer` Hindi fallback & Latin-script query boundary report).
  - **External Consenting Student / User Walkthroughs (`0 / 6–8` completed):** Not yet executed (`task_completion_rate: null`, `average_comprehension_score_1_to_5: null`); scheduled with Sabeena under `Sa-05` (`W11–14`) once open integration PRs (`A-04` PR #30, `Su-02 #34` PR #37, `T-04` PR #33) converge on `main`.

---

## 4. Multilingual Fidelity Scoring & Reviewer Qualifications

Recorded machine-readably in [`data/translations/multilingual_fidelity_scores.json`](../../../data/translations/multilingual_fidelity_scores.json):

### 4.1 Frozen Baseline Language Subset (Verified & Scored)
- **Denominators Covered:**
  - Paired Scenarios: **`7`** (`PAIR-001`–`PAIR-007` x 3 languages = `21` responses, `14` non-EN variants)
  - Claims Reviewed per Non-EN Language: **`20` `hi` claims + `20` `te` claims = `40` total**
  - UI Dictionaries: **`183` keys/language (`366` localized EN->HI/TE entries)** + **`98/98` per-key statutory token checks** (`49` instances x 2)
  - Controlled Glossary v1: **`90` terms** across 4 domains
  - Frontend Inline Strings (`strings.js`): **`128` top-level entries** across `en`, `hi`, `te`
- **Observed Results:**
  - Citation-ID Parity (`verify_citation_parity.py`): **`135 / 135` (`100%`)**
  - UI Key & Token Parity (`verify_strings.py`): **`183 / 183` keys (`100%`)**, **`98 / 98` token checks (`100%`)**
  - Unresolved Critical Semantic Reversals in Team-Reviewed Subset: **`0 / 40` claims (`0%`)**, after resolving Thulasi’s `3/3` optional Telugu phrasing observations in `PAIR-004`, `PAIR-005`, and `PAIR-007`.
- **Reviewer Qualifications (Honest Disclosure):**
  - `@Nagathulasi01` (Thulasi), `@Harshit-ambati` (Harshit), `@syed-sabeena-sultana-27` (Sabeena), and `@deepshikapalepu20` (Deepshika) are **capstone student teammates**, **not** external licensed IP/patent attorneys, AYUSH regulators, or certified legal translators (`external_legal_expert_count: 0`, `legal_certification_claimed: false`).

### 4.2 Held-Out 30-Case Benchmark Subset (`MASTER_PLAN.md` §6 Target — Pending Blockers)
- **Status:** `pending_external_dependencies` (`0 / 60` non-EN variants scored; numeric `1–5` average meaning score = `null`).
- **Blockers Preventing Premature Scoring:**
  1. `Sa-03` 30-case multilingual prompt expansion (`10` dev + `20` holdout rendered in `hi` & `te`) is not yet on `main`.
  2. `T-04` [PR #33](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/33) corpus expansion & post-`H-02` activation are still open/pending.
  3. Live UI-to-API integration ([PR #30](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/30)) and live Hindi fallback contract ([PR #37](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/37)) are still open.

---

## 5. Release-Candidate Freeze & Unresolved Translation Risks

- **Frozen Asset Manifest:** [`data/translations/frozen_language_manifest.json`](../../../data/translations/frozen_language_manifest.json) (`d05-rc-language-freeze-v1`, canonical UTF-8 LF SHA-256 digests across `controlled_glossary_v1.csv`, `ui_strings_{en,hi,te}.json`, `paired_answer_fixtures.json`, and `frontend/js/strings.js`).
- **Unresolved Translation & Integration Risks:**
  1. **Downstream T-04 Locator Sync (`PR #33`):** Once T-04 merges, `PASS-019` (`Paragraph 4.1` -> `Paragraph 14 (Guiding Principles 2 3 & 6) & Paragraph 15`), `PASS-022` (`Schedule Y` -> `Schedule Y Appendix I B`), and `PASS-023` (`54` -> `items 1-54 plus 54A-54D`) must be synchronized in `paired_answer_fixtures.json` and `ui_strings_*.json` with a manifest bump and peer re-review.
  2. **Live Backend Hindi/Telugu Retrieval Gap (`Issue #34` / `PR #37`):** Live FTS5 search currently matches ASCII/Latin tokens; Hindi/Telugu dynamic retrieval relies on English fallback disclosures and Latin-script locators.
  3. **No External Legal Expert Sign-Off:** Bilingual reviews reflect internal student domain checks only.
