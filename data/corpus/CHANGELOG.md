# Corpus Version & Change Log

All corpus versions retain strict separation between `India` and `International` sources and prevent unactivated or quarantined records from entering the live answer index.

---

## `[t04-baseline-v1]` — 2026-12-02 (Task T-04, Branch `thulasi/t-04-phase-4`)
**Baseline Corpus Coverage Map, Quarantine Registry, Benchmark Evidence Labels & Manifest**
- **Published Machine-Readable Artifacts:**
  - Added [`data/corpus/topic_coverage_map.csv`](topic_coverage_map.csv) mapping 16 operational and boundary topics (`TOP-01`–`TOP-16`) across India and International jurisdictions.
  - Added [`data/corpus/quarantine_registry.csv`](quarantine_registry.csv) formally quarantining or bounding superseded (`REAL-015` / `PASS-029`), historical pre-2025 ambiguous (`REAL-017` / `PASS-032`), non-domestic/unratified (`REAL-006`), non-confidential/undated portal (`REAL-007`), out-of-scope (`PASS-001`), and URL-timeout-flagged (`REAL-013` / `PASS-026`) records.
  - Added [`data/corpus/benchmark_evidence_labels.csv`](benchmark_evidence_labels.csv) labeling expected `source_id`s and provision locators for all 20 merged `Sa-01` scenarios (`SYN-CASE-001`–`020`) without inventing legal outcomes or modifying `data/benchmark/canonical_scenarios.csv` (preserving clean merge for `Sa-02` PR #22).
  - Updated [`data/corpus/source_register.csv`](source_register.csv) row `REAL-017` (`activation_status: quarantined_pre2025_ambiguity`) to reflect pre-2025 historical scope pending 2025 NBA ABS verification.
  - Published [`data/corpus/corpus_manifest.json`](corpus_manifest.json) with real SHA-256 checksums for all staged CSV/JSON corpus & rule artifacts, [`data/corpus/RETRIEVAL_INSTRUCTIONS.md`](RETRIEVAL_INSTRUCTIONS.md), [`docs/work-plan/modules/thulasi-t04-baseline-corpus.md`](../../docs/work-plan/modules/thulasi-t04-baseline-corpus.md), and [`scripts/validate_t04.py`](../../scripts/validate_t04.py) confirming only approved/activated rows enter the SQLite answer index.

---

## `[h02-activation-reconciliation]` — 2026-12-01 (Harshit H-02, PR #15, Merge `0fe499e`)
**Verified URLs & Three-Passage Activation Batch (`PASS-002`, `PASS-003`, `PASS-004`)**
- Reconciled `REAL-001` URL to IP India consolidated Patents Act PDF and `REAL-003` URL to `stg-old.fssai.gov.in` Gazette PDF (`CG-DL-E-07052022-235642`).
- Pinned SHA-256 activation digests in `backend/app/db/activate_h02.py` (`APPROVED_DIGESTS`) for `PASS-002`, `PASS-003`, and `PASS-004`; all remaining 34 passages stay staged (`activated=0`).

---

## `[t03-rules-20sources]` — 2026-11-23 / 2026-12-01 (Task T-03, PR #19, Merge `13a7673`)
**Bounded Decision Rules & 20-Source / 37-Passage Expansion**
- Expanded corpus to **20 official sources** (`REAL-001`–`REAL-020`) and **37 passages** (`PASS-001`–`PASS-037`).
- Published 14 bounded decision rules in [`data/rules/decision_rules.json`](../rules/decision_rules.json) verified across 121,500 intake grid combinations (`scripts/validate_t03.py`).
- Reconciled Biological Diversity Act s. 6(1) Form 7, s. 6(1A) Form 8, s. 6(1B), s. 7(1) proviso, BD Rules 2024 & 2025 Amendment Rules; isolated omitted Rule 170 (`REAL-015` / `PASS-029` `omitted_superseded_gsr360e`); indexed FSSAI Regulation 13(f) (`PASS-037`) and PPV&FR s. 39 / WIPO Article 5 (`PASS-035`, `PASS-036`).

---

## `[t02-12sources-25passages]` — 2026-11-21 / 2026-11-23 (Task T-02, PR #8, Merge `e345456`)
**12 Reviewed Sources, 25 Passages & Minimum-Question Intake Protocol**
- Expanded starter inventory to 12 official sources (`REAL-001`–`REAL-012`) and 25 passages (`PASS-001`–`PASS-025`).
- Narrowed `PASS-003` (Reg 3(4) vitamins/minerals/amino acids ban), `PASS-004` (Reg 8 human disease claims & Reg 13(a) logo), `PASS-014` (`for a known substance`), `PASS-015` (`before the grant`), and `PASS-021` (FSSAI 25 July 2025 Category A list & FBO inclusion procedure).

---

## `[t01-baseline-3sources]` — 2026-11-14 / 2026-11-21 (Task T-01, PR #1, Merge `1a7cae4`)
**Initial Verified 3-Instrument Baseline**
- Verified 3 primary instruments (`REAL-001`, `REAL-002`, `REAL-003`) and 6 provisional product routing classes plus `unknown_ambiguous` referral protocol.