# Task Sa-04 Specification: Beta Task Checklist, Defect Tracking, Trilingual Variant Coordination & User Guide v1

- **Task ID:** `Sa-04` (`Weeks 8–10`: Record beta runs, track defects, coordinate `en`/`hi`/`te` benchmark variants with Deepshika, and publish User Guide v1)
- **Module Owner:** Sabeena (`@syed-sabeena-sultana-27`)
- **Tracking Issue:** [#44](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/44)
- **Prior Phase Entry Gate (`Sa-03` Verified Merged on GitHub):**
  - **PR:** [#42](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/42) (`[Sa-03] Freeze 120-case benchmark, safety test matrix, and provenance log`)
  - **Merged:** `2026-12-07T08:06:02Z` into `main` by `@Harshit-ambati`
  - **Merge Commit:** `fce76823d8537e54ad32a324d574758c68dbeeb0`
  - **Approvals on `ba140f0`:** Deepshika (`@deepshikapalepu20`), Harshit (`@Harshit-ambati`), Thulasi (`@Nagathulasi01`)

---

## 1. Beta Task Checklist Summary & Observed Baseline Versions

Reproducible checks executed directly against `main@e93a614` are recorded in [`data/benchmark/beta_task_checklist.csv`](../../../data/benchmark/beta_task_checklist.csv) and [`data/benchmark/beta_defect_log.csv`](../../../data/benchmark/beta_defect_log.csv):

- **Release / Commit Tested:** `main@e93a614` (`frontend/js/strings.js` `v1.0.0-rc-d05`, `backend/app/config.py` `0.2.0-su02`, `contracts/v1/sahayak.schema.json` `v1`)
- **Corpus Manifest Tested:** `t04-baseline-v1.1` (`21` real sources `REAL-001`–`REAL-021`, `39` passages `PASS-001`–`PASS-039`, `16` topic groups `TOP-01`–`TOP-16`; H-02 SQLite pilot enables strictly `PASS-002`, `PASS-003`, and `PASS-004` while `36` real passages remain `activated=0` staged/quarantined/excluded)
- **Model / Integration State:** Live generation/RAG (`H-04`) is not yet wired on `main` (`frontend/js/api.js` runs in `MOCK_MODE = true`); SQLite FTS5 exact-term lookup runs offline in memory via `init_db` + `activate_h02`.

### Observed Beta Outcomes (`14` Checks)
- **Passed (`10`):** Home/Scope static & accessibility checks (`BETA-001`), Intake validation & 183-key parity (`BETA-002`), Jurisdiction isolation & 135/135 contract parity (`BETA-003`), EN/HI/TE `?lang=` round-trip (`BETA-004`), Unreviewed dynamic translation suppression (`BETA-005`), Citation drawer localization & `sources.html` badges (`BETA-006`), JSON/Text referral export without PDF claims (`BETA-007`), SQLite in-memory seeding + H-02 3-passage activation (`BETA-009`), Sa-03 120-case freeze & 11/11 guard suite (`BETA-010`), and Glossary v1 + 6/6 `D-05` freeze verification (`BETA-011`).
- **Partial (`1`):** Privacy & data-deletion boundary (`BETA-008` — transient browser cleanup `sakti_answer_ctx` and zero-knowledge `audit_events` verified; backend CLI deletion/retention scripts remain pending under `Su-04`).
- **Blocked (`3`):** `validate_t04.py` & `backend/tests/*` locally blocked without `fastapi` installed (`BETA-012` / `DEF-SA04-001`, plus CI `test_corpus_refresh.py` collision `DEF-SA04-003` open in PR #43), live API `MOCK_MODE=false` integration (`BETA-013` / `DEF-SA04-002` open in `A-04` PR #30 & `H-04`), and sandboxed headless Chrome PNG creation (`BETA-014` / `DEF-SA04-007`, with final live PNG screenshots owned by Akshay under `A-05`).

---

## 2. Hindi & Telugu Benchmark Variant Coordination (`multilingual_variant_plan.csv`)

Coordinated with Deepshika (`@deepshikapalepu20`) per `MASTER_PLAN.md` §6 without modifying any frozen `split` in `canonical_scenarios.csv` / `frozen_split_manifest.json` or any SHA-256-locked file in `data/translations/frozen_language_manifest.json`:

- **Selected Subset:** **`30` canonical cases (`10 development` + `20 holdout`)**, yielding **`60` planned non-English prompt variants** (`30` Hindi `hi` + `30` Telugu `te`) alongside the 120 English scenarios (`180` total target prompts).
- **Split Preservation (`10 dev / 20 holdout`):**
  - `development (10)`: `5 classification`, `2 evidence`, `1 insufficient_evidence`, `2 adversarial_jurisdiction` (`4 answered`, `3 referral`, `1 clarify`, `2 abstained`; `9 India`, `1 International`).
  - `holdout (20)`: `10 classification`, `3 evidence`, `3 insufficient_evidence`, `4 adversarial_jurisdiction` (`7 answered`, `7 referral`, `2 clarify`, `4 abstained` -> `11` abstained/referral, `13` non-answerable; `16 India`, `4 International`).
- **D-05 Alignment:** `7` rows (`MVAR-001`, `003`, `006`, `008`, `018`, `021`, `024`) map cleanly with matching normalized jurisdiction, expected behavior, and route onto Deepshika's `D-05`-verified fixtures (`PAIR-001`, `002`, `004`, `007`) in `paired_answer_fixtures.json`; the remaining `23` rows set `d05_aligned_pair_id = none` and remain `pending_deepshika_hi_te_render_and_review`, using standardized `controlled_glossary_v1.csv` terms, marking quarantined tokens explicitly (`PASS-001 (excluded)`, `PASS-034 (quarantined)`), and preserving immutable Latin-script statutory anchors.

---

## 3. User Guide v1 (`docs/user-guide.md`)

Publishes a plain-language guide covering all core workflows (`intake`, `jurisdiction`, `citations`, `limitations`, `abstention`, `referral`, `data deletion` / privacy, and `accessibility` / troubleshooting), with all illustrative screen panels clearly labeled **`SYNTHETIC INPUT / MOCK FIXTURE`**.
