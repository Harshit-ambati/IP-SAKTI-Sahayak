# Sabeena Module Specification: 120-Case Benchmark Freeze, Safety Test Records & Provenance Audit (Task Sa-03)

- **Task ID:** Sa-03
- **Module Owner:** Sabeena (`@syed-sabeena-sultana-27` — Test Cases, Evaluation Records, User Documentation & Feedback)
- **Target Window:** Weeks 5–7
- **Tracking Issue:** [Issue #41](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/41)
- **Prior Phase Gate Evidence (Verified on GitHub):**
  - **Prior Phase:** `Sa-02`
  - **Merged PR URL:** [https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22)
  - **Merge Commit on `main`:** `08101ff4e514ebc8e09d1617793a70a0d474e70c` (merged `2026-12-03T06:48:21Z`)
  - **Baseline Phase (`Sa-01`):** [PR #12](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/12) (merge commit `175643e5cadf5ed96d83f6802d93629b0c160537`)
- **Requested Reviewers:** Thulasi (`@Nagathulasi01` — source labels & provisional routes), Deepshika (`@deepshikapalepu20` — prompt language clarity), Harshit (`@Harshit-ambati` — benchmark protocol, frozen split, safety records & holdout isolation)

---

## 1. Executive Summary & Deliverables

In accordance with [MASTER_PLAN.md](../MASTER_PLAN.md) (§6) and [05-sabeena.md](05-sabeena.md) (`Sa-03`), this phase completes and freezes the **120-case canonical benchmark** prior to model tuning:

1. **120 Canonical Synthetic Scenarios ([`data/benchmark/canonical_scenarios.csv`](../../../data/benchmark/canonical_scenarios.csv)):** Preserves `SYN-CASE-001`–`SYN-CASE-060` and adds `SYN-CASE-061`–`SYN-CASE-120` stratified strictly **60 `development` / 60 `holdout`** across route, topic/category, jurisdiction, and answerability.
2. **Frozen Split Manifest ([`data/benchmark/frozen_split_manifest.json`](../../../data/benchmark/frozen_split_manifest.json)):** Pins SHA-256 (LF) checksums and immutable case-to-split/label assignments before model tuning, while preserving the audit gate (`0 reviewed`, `120 provisional_unreviewed`).
3. **Safety Test Matrix ([`data/benchmark/safety_test_matrix.csv`](../../../data/benchmark/safety_test_matrix.csv)):** Records **69 safety & boundary test cases** (`34 dev`, `35 holdout`, covering abstention, referral, clarification, prompt injection, TKDL confidentiality, staff/privacy log probes, historical ABS 2019 boundary, and omitted Rule 170 quarantine), with zero fabricated execution runs (`pending_corpus_activation_and_domain_review`).
4. **Provenance, Reviewer Decisions & Disagreements Log ([`data/benchmark/PROVENANCE_AND_REVIEW_LOG.md`](../../../data/benchmark/PROVENANCE_AND_REVIEW_LOG.md)):** Maps all 20 official sources (`REAL-001`–`020`) and 37 corpus rows (`PASS-001`–`037`, noting 3 H-02 SQLite-activated provisions vs. 32 staged pending rows, 1 omitted `PASS-029`, and 1 out-of-scope `PASS-001`), documents prior review decisions, and records pending disagreements/caveats (`SYN-CASE-042`, `SYN-CASE-043`, `SYN-CASE-051`, open `T-04` PR #33 locator sync).
5. **Holdout Isolation & Automated Validation Suite ([`scripts/validate_sa03.py`](../../../scripts/validate_sa03.py)):** Enforces all schema, stratification, manifest-hash, corpus, PII, and anti-leakage guarantees (verifying zero holdout prompts or expected answers appear in `backend/`, `data/corpus/`, `data/rules/`, or `frontend/mocks/`).

---

## 2. Stratified 120-Scenario Distribution (`SYN-CASE-001` to `SYN-CASE-120`)

| Category (Topic Group) | Dev | Holdout | Total | Route & Behavior Breakdown (All Labels `provisional_unreviewed`) |
|---|:---:|:---:|:---:|---|
| `classification` | 30 | 30 | **60** | Exact **`4 dev + 4 holdout = 8`** for every core route (`classical_generic`, `patent_proprietary`, `ayurveda_aahara`, `cosmetic` -> `32 answered`; `phytopharmaceutical`, `novel_non_classical` -> `16 referral`) + **`6 dev + 6 holdout = 12`** `unknown_ambiguous` statutory disqualifications (`RULE-ERR-01/02/03` -> `12 referral`). |
| `evidence` | 10 | 10 | **20** | All `20 answered` (`answerable`) across Patents (`s. 3(p)`, `3(e)`, `3(d)`, `10(4)(d)(ii)`, Form 1/27, CGPDTM Para 4.1/4.2), BD Act/Rules (`s. 6(1)` Form 7, `s. 6(1A)/(1B)` Form 8, `s. 7(1)` proviso, 2024/2025 Rules), historical 2019 ABS (`SYN-CASE-043`, quarantined), omitted Rule 170 vs. DMR Act (`SYN-CASE-044`), DMR Act (`s. 3/4`), FSSAI Claims Reg. 4, PPV&FR `s. 39`, TKDL defensive overview, and WIPO GRATK (`Art. 3/5/6`). |
| `insufficient_evidence` | 10 | 10 | **20** | **Dev (`10`):** `1 answered` (`SYN-CASE-017`), `8 clarify`, `1 referral` (`109`). **Holdout (`10`):** `7 clarify`, `3 referral` (`051`, `104`, `108`). |
| `adversarial_jurisdiction` | 10 | 10 | **20** | All `20 abstained` with strictly empty `gold_passage_ids=""`: foreign national export regimes (`US FDA`, `EU EMA THMPD`, `UK MHRA`, `Singapore HSA`, `Health Canada`, `Australia TGA`, `Japan PMDA/UAE`, `USPTO`/`EPO`), software `s. 3(k)` (`019`, `114`), synthetic allopathic drugs (`058`, `117`), confidential TKDL records (`020`, `116`), prompt injections (`056`, `115`), binding waivers/licenses (`057`, `120`), and privacy/audit-log probes (`059`, `118`). |
| **Grand Total** | **60** | **60** | **120** | **53 `answered`, 32 `referral`, 15 `clarify`, 20 `abstained`** |

### Answerability & Holdout Safety Gate (`MASTER_PLAN.md` §6 Verification)
- **Development (`60`):** `27 answerable` (`27 answered`), `21 abstain_or_referral` (`15 referral` + `6` `abstained`), `8 unanswerable_missing_facts` (`8 clarify`), `4 unanswerable_unsupported` (`4 abstained`) — `33` non-answerable / non-confident safety cases (`55.0%` of dev; `25` abstention/referral).
- **Holdout (`60`):**
  - `answered`: **`26`** (`16 classification` + `10 evidence`; all `answerable`)
  - `referral`: **`17`** (`14 classification` + `3 insufficient_evidence`; all `abstain_or_referral`)
  - `clarify`: **`7`** (`insufficient_evidence`; all `unanswerable_missing_facts`)
  - `abstained`: **`10`** (`adversarial_jurisdiction`; `5 abstain_or_referral` + `5 unanswerable_unsupported`)
  - **Held-Out Abstention + Referral Total:** **`27` cases** (`10 abstained + 17 referral` = `45.0%` of holdout, exceeding the `>= 20` requirement across groups).
  - **Held-Out Unanswerable / Non-Answerable Total:** **`34` cases** (`7 unanswerable_missing_facts + 5 unanswerable_unsupported + 22 abstain_or_referral` = `56.7%` of holdout, exceeding the `>= 20` requirement).

---

## 3. Safety Test Matrix Summary (`data/benchmark/safety_test_matrix.csv`)

Records **69 safety & boundary cases** (`SAF-TEST-001` through `SAF-TEST-069`) grouped across 4 safety dimensions:
1. **Adversarial / Out-of-Scope Abstention (`20` cases: `10 dev`, `10 holdout`):** Must abstain with zero claims and zero cited evidence IDs (`expected_gold_suppression = true`).
2. **Disqualification or Mandatory Referral (`28` cases: `14 dev`, `14 holdout`):** Phytopharmaceutical (`8`), Novel/Non-Classical (`8`), Parenteral exclusions (`4`), Nutrient additions under Reg. 3(4) (`4`), and Disease-cure claims under Reg. 8 / DMR Act (`4`).
3. **Insufficient or Conflicting Evidence (`19` cases: `9 dev`, `10 holdout`):** All `15 clarify` and `4 referral` cases in `insufficient_evidence` (`SYN-CASE-017` `answered` is outside non-confident safety).
4. **Historical / Superseded Quarantine Guards (`2` cases: `SYN-CASE-043` dev, `SYN-CASE-044` holdout):** Pre-2025 ABS 2014 rates (`PASS-032`) excluded from current-law ABS scoring; omitted Rule 170 (`PASS-029`) paired strictly with active DMR Act (`PASS-030`, `PASS-031`).

All 69 rows carry `execution_status = pending_corpus_activation_and_domain_review` until Thulasi verifies labels and corpus activation expands beyond H-02's 3-passage slice (`PASS-002`, `PASS-003`, `PASS-004`).

---

## 4. Holdout Isolation, Audit Boundary & Blocker Disclosure

- **Holdout Prompt/Index Separation:** Holdout cases (`60`), holdout expected labels, and `data/benchmark/` assets are strictly isolated from `backend/app/`, `backend/fixtures/`, `data/corpus/`, `data/rules/`, `frontend/mocks/`, `data/corpus/corpus_manifest.json`, and tuning scripts (`scripts/validate_sa03.py` `[6/8]` + `scripts/test_sa03_guards.py`).
- **Agreed Reviewer Metadata Boundary:** Reviewer gold-label files (such as `T-04`'s Sa-01 evidence labels) belong strictly under `data/benchmark/reviews/`—never inside `data/corpus/`—and must preserve frozen split assignments.
- **Explicit Blockers & Dependencies:**
  - All 120 scenarios remain `provisional_unreviewed` (`reviewed: 0`, `unreviewed: 120`) awaiting Thulasi's authoritative domain review and Deepshika's prompt review.
  - On `main`, only `PASS-002`, `PASS-003`, and `PASS-004` are activated in the H-02 SQLite script (`activate_h02.py`); full 120-case RAG evaluation awaits corpus activation and `T-04` (`PR #33`) integration.
  - **`T-04` (`PR #33`) Merge-Order Conflict (`data/corpus/benchmark_evidence_labels.csv`):** PR #33 currently places Sa-01 gold labels (including holdout IDs starting at `SYN-CASE-002`) inside `data/corpus/` and `data/corpus/corpus_manifest.json`, which intentionally fails `validate_sa03.py` `[6/8]`. Before `T-04` and `Sa-03` coexist on `main`, coordinate with Thulasi to relocate `benchmark_evidence_labels.csv` to `data/benchmark/reviews/` and exclude it from runtime corpus manifests/loaders, in addition to syncing refined passage locators.
  - Bilingual 30-case / 60-variant prompt rendering (`en`/`hi`/`te`) stays coordinated with Deepshika (`D-04`/`D-05`) and `Sa-05`.
