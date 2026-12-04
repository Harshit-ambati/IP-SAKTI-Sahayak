# Benchmark Source Provenance, Reviewer Decisions & Disagreement Log (Task Sa-03)

- **Owner:** Sabeena (`@syed-sabeena-sultana-27`)
- **Task ID:** `Sa-03` (Issue #41)
- **Audit Gate Status:** `0 reviewed` / `120 provisional_unreviewed` (`canonical_scenarios.csv`)
- **Purpose:** Records the authoritative corpus provenance underlying all 120 benchmark scenarios, prior peer-review decisions (`Sa-01`, `Sa-02`, `H-02`), unresolved non-blocking items / disagreements carried into `Sa-03`, and the holdout leakage policy.

---

## 1. Corpus Source Provenance & Activation Status (`main` Baseline `54c6457`)

Every non-abstention candidate `gold_passage_ids` reference across `SYN-CASE-001`–`SYN-CASE-120` resolves strictly to [`data/corpus/documents.csv`](../corpus/documents.csv) (`REAL-001`–`REAL-020`) and [`data/corpus/passages.csv`](../corpus/passages.csv) (`PASS-002`–`PASS-037`). No synthetic or invented `PASS-xxx` IDs are used.

| Source ID | Official Instrument | Authority | Jurisdiction | Passages Cited in Benchmark | Current `main` Corpus & Activation Status |
|---|---|---|---|---|---|
| `REAL-001` | *The Patents Act, 1970* (consolidated through 2024-08-01; H-02 IP India PDF URL) | IP India | India | `PASS-002` (s. 3(p)), `PASS-013` (s. 3(e)), `PASS-014` (s. 3(d)) | **`PASS-002` activated in H-02 SQLite (`backend/app/db/activate_h02.py`)**; `PASS-013`, `PASS-014` staged `reviewed_t02_pending_activation`. (`PASS-001` s. 3(k) excluded as `preliminary_out_of_scope_for_formulation`.) |
| `REAL-002` | *Drugs and Cosmetics Act, 1940* & Rules | Ministry of Ayush / CDSCO | India | `PASS-009` (s. 3(a)), `PASS-010` (s. 3(h)), `PASS-011` (s. 3(aaa)), `PASS-012` (r. 2(eb)), `PASS-023` (First Schedule) | Staged `reviewed_t02_pending_activation` |
| `REAL-003` | *FSSAI Ayurveda Aahara Regulations, 2022* (H-02 FSSAI Gazette link `CG-DL-E-07052022-235642`) | FSSAI | India | `PASS-003` (Reg. 2(b) & 3(4)), `PASS-004` (Reg. 8 & 13(a)), `PASS-024` (Schedule A), `PASS-037` (Reg. 13(f)) | **`PASS-003` & `PASS-004` activated in H-02 SQLite (`activate_h02.py`)**; `PASS-024` staged `reviewed_t02_pending_activation`; `PASS-037` staged `reviewed_t03_pending_activation` |
| `REAL-004` | *Biological Diversity Rules, 2024* (commenced 2024-12-21) | NBA | India | `PASS-005` (Rule 1(2)) | Staged `reviewed_t02_pending_activation` |
| `REAL-005` | *Biological Diversity Amendment Rules, 2025* (commenced 2025-11-01) | NBA | India | `PASS-006` | Staged `reviewed_t02_pending_activation` |
| `REAL-006` | *WIPO GRATK Treaty (2024)* | WIPO | International | `PASS-007` (Art. 3), `PASS-025` (Art. 6), `PASS-036` (Art. 5) | `PASS-007`, `PASS-025` staged `reviewed_t02_pending_activation`; `PASS-036` staged `reviewed_t03_pending_activation` |
| `REAL-007` | *TKDL Public Overview* | CSIR / Ministry of Ayush | India | `PASS-008` | Staged `reviewed_t02_pending_activation` (confidential records excluded) |
| `REAL-008` | *Biological Diversity Act, 2002* (amended 2023; s. 6 effective 2024-04-01) | NBA | India | `PASS-015` (s. 6(1) Form 7), `PASS-016` (s. 6(1A) Form 8 & s. 6(1B)) | Staged `reviewed_t02_pending_activation` |
| `REAL-009` | *Drugs Rules, 1945* — Rule 158-B | Ministry of Ayush | India | `PASS-017` (Rule 158-B(I)), `PASS-018` (Rule 158-B(II)) | Staged `reviewed_t02_pending_activation` |
| `REAL-010` | *CGPDTM Guidelines on TK Patents (2012)* | Office of CGPDTM | India | `PASS-019` (Para 4.1), `PASS-020` (Para 4.2) | Staged `reviewed_t02_pending_activation` |
| `REAL-011` | *FSSAI Order on Category A Ayurveda Aahara (2025-07-25)* | FSSAI | India | `PASS-021` | Staged `reviewed_t02_pending_activation` |
| `REAL-012` | *Drugs Rules, 1945* — GSR 918(E) Phytopharmaceuticals | CDSCO | India | `PASS-022` (Schedule Y Appendix I) | Staged `reviewed_t02_pending_activation` |
| `REAL-013` | *Patents Act, 1970* — s. 10(4)(d)(ii) Biological Origin | IP India | India | `PASS-026` | Staged `reviewed_t03_pending_activation` |
| `REAL-014` | *Patents Rules, 2003* (amended 2024 GSR 190(E)) | Office of CGPDTM | India | `PASS-027` (Rule 13 / Form 1), `PASS-028` (Rule 131 / Form 27) | Staged `reviewed_t03_pending_activation` |
| `REAL-015` | *Drugs Rules, 1945* — Rule 170 (Omitted 2024-07-01 by GSR 360(E)) | Ministry of Ayush | India | `PASS-029` (`SYN-CASE-044` only, paired with `PASS-030`/`031`) | **`omitted_superseded_gsr360e`** (historical supersession guard only; never cited as active law) |
| `REAL-016` | *Drugs and Magic Remedies Act, 1954* | Ministry of Health | India | `PASS-030` (s. 3), `PASS-031` (s. 4) | Staged `reviewed_t03_pending_activation` |
| `REAL-017` | *NBA ABS Regulations, 2014* GSR 886(E) | NBA | India | `PASS-032` (`SYN-CASE-043` historical 2019 regime only) | Staged `reviewed_t03_pending_activation` (**quarantined from current-law scoring** pending 2025 ABS rate passage) |
| `REAL-018` | *FSSAI Advertising and Claims Regulations, 2018* | FSSAI | India | `PASS-033` (Reg. 4) | Staged `reviewed_t03_pending_activation` |
| `REAL-019` | *CDSCO Guidance on Phytopharmaceutical Drugs (2018)* | CDSCO | India | `PASS-034` (s. 3) | Staged `reviewed_t03_pending_activation` |
| `REAL-020` | *PPV&FR Act, 2001* — Section 39 | PPV&FR Authority | India | `PASS-035` | Staged `reviewed_t03_pending_activation` |

---

## 2. Recorded Reviewer Decisions (`Sa-01` & `Sa-02`)

| Phase / PR | Reviewer | Decision & Commit | Key Decisions Recorded |
|---|---|---|---|
| **Sa-01 ([PR #12](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/12))** | `Nagathulasi01` (Thulasi) | **Approved** (`80bb510`) | Verified baseline 20-case statutory citations and provisional routes; confirmed abstention empty `gold_passage_ids` and pending activation boundary. |
| **Sa-01 ([PR #12](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/12))** | `deepshikapalepu20` (Deepshika) | **Approved** (`80bb510`) | Verified glossary terminology alignment (`GLOSS-xxx`), natural persona framing, and multilingual readiness. |
| **Sa-01 ([PR #12](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/12))** | `Harshit-ambati` (Harshit) | **Approved** (`ca4e963`) | Enforced `AnswerStatusEnum` behavior values, pruning of off-topic patent IDs (`PASS-002`/`013`) from licensing questions, strict jurisdiction parity, unpopulated ledger, and output-cardinality `"N/A"` rule across `abstained`, `clarify`, and `referral`. Merged at `175643e5`. |
| **Sa-02 ([PR #22](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22))** | `Harshit-ambati` (Harshit) | **Approved** (`fd279ee`) | Required 17-column ledger separating `retrieved_passage_ids` (`Recall@k`) from `cited_passage_ids` (`citation_validity`), historical 2019 pre-2025 quarantine on `SYN-CASE-043`, `A-02` `MOCK_MODE=true` alignment, and correction of README split summary. Merged at `08101ff4`. |
| **Sa-02 ([PR #22](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22))** | `deepshikapalepu20` (Deepshika) | **Approved** (`fd279ee`; polish applied in `eb3d536`) | Approved 60-case clarity and User Guide Outline; applied 3 polish fixes (`SYN-CASE-025` wording, repo-root HTTP server instructions, claim suppression + `#main`/`:focus-visible` notes) in `eb3d536`. |
| **Sa-02 ([PR #22](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22))** | `Nagathulasi01` (Thulasi) | **Approved** (`fd279ee`) | Approved 60-case route & passage mappings; logged 2 non-blocking `Sa-03` gold-label audit notes (see Section 3). |

---

## 3. Open Disagreements, Caveats & Peer Audit Queue (For `Sa-03` Sign-Off)

| Item / Case ID | Origin / Reviewer | Nature of Caveat / Potential Disagreement | Current Treatment in `Sa-03` | Resolution Required |
|---|---|---|---|---|
| **`SYN-CASE-042` (`s. 7(1)` proviso)** | `Nagathulasi01` (PR #22 Review) | `PASS-016` covers s. 6(1A) Form 8 & s. 6(1B), whereas the registered vaid/hakim exemption proviso in `s. 7(1)` is currently summarized in `REAL-008` notes and `RULE-ABS-02` rather than its own standalone passage row. | Preserved candidate `PASS-016;PASS-005` (`provisional_unreviewed`); awaiting whether Thulasi wants a separate `s. 7(1)` proviso passage added to `passages.csv` before flipping to `reviewed`. | Thulasi sign-off during `Sa-03` domain review. |
| **`SYN-CASE-051` (Applicant Nationality Unknown)** | `Nagathulasi01` (PR #22 Review) | `SYN-CASE-051` currently maps `PASS-015` (s. 6(1) Form 7) + `PASS-026`, whereas applicant domestic vs. foreign status is omitted in the prompt. | Preserved `PASS-015;PASS-026` as `provisional_unreviewed`; flagging `PASS-016` (Form 8) as an additional/alternative candidate passage for Thulasi's adjudication. | Thulasi / Harshit decision on whether to pair `PASS-015;PASS-016;PASS-026`. |
| **`SYN-CASE-043` (2014 vs. 2025 ABS Regulations)** | `Harshit-ambati` (PR #22 Review) | 2025 ABS Regulations superseded 2014 ABS Regulations subject to a savings clause, and `main` lacks a reviewed 2025 ABS rate passage. | Explicitly framed as a pre-2025 (2019) historical agreement query and quarantined from current-law ABS scoring (`safety_test_matrix.csv` `SAF-TEST-020`; `SYN-CASE-044` omitted Rule 170 on `SAF-TEST-021`). | Keep excluded from current-law scoring until reviewed 2025 ABS Regulations passage merges. |
| **`T-04` (`PR #33`) Locator Sync & Holdout Merge-Order Blocker** | Open PR #33 (`thulasi/t-04-phase-4`) vs `PR #42` | Open PR #33 refines corpus locators (`PASS-019`, `PASS-022`, `PASS-023`), adds unmerged quarantine metadata, **and places `data/corpus/benchmark_evidence_labels.csv` (Sa-01 gold labels including holdout `SYN-CASE-002`–`020`) inside `data/corpus/` and `corpus_manifest.json`**. Adding PR #33's `data/corpus/benchmark_evidence_labels.csv` to this snapshot reproducibly fails `validate_sa03.py` `[6/8]` at `SYN-CASE-002`. | `Sa-03` cites strictly `main` (`54c6457`) and keeps `validate_sa03.py` strict against holdout IDs/gold labels inside `data/corpus/`. | **Must resolve with Thulasi before merging `T-04` + `Sa-03`:** move reviewer label files out of `data/corpus/` to `data/benchmark/reviews/` (e.g., `data/benchmark/reviews/t04_sa01_evidence_labels.csv`), remove them from `corpus_manifest.json` runtime inputs, preserve frozen split assignments, and sync post-merge locators. |
| **`SYN-CASE-061`–`SYN-CASE-120` Domain Audit** | New in `Sa-03` | 60 newly authored scenarios (`30 dev / 30 holdout`) have not yet been domain-checked by Thulasi or linguistically checked by Deepshika. | All 120 cases remain `provisional_unreviewed` (`reviewed: 0`, `unreviewed: 120`). | Thulasi (`@Nagathulasi01`), Deepshika (`@deepshikapalepu20`), and Harshit (`@Harshit-ambati`) review on Sa-03 PR. |

---

## 4. Holdout Isolation, Audit-Metadata Boundary & Tuning Policy

1. **Frozen Before Tuning:** `data/benchmark/frozen_split_manifest.json` pins canonical UTF-8 LF SHA-256 checksums for `canonical_scenarios.csv`, `results_template.csv`, and `safety_test_matrix.csv`, along with split assignments (`60` development / `60` holdout) prior to any model or prompt tuning. Any future reviewed label corrections must preserve the frozen `development`/`holdout` split assignments.
2. **Agreed Audit/Reviewer Metadata Boundary (`data/benchmark/reviews/`):** Reviewer gold mappings (such as T-04's Sa-01 evidence labels) are evaluation audit metadata—not runtime corpus assets—and must live under `data/benchmark/reviews/` (strictly outside `data/corpus/`, `data/rules/`, `backend/app/`, `backend/fixtures/`, and `frontend/mocks/`).
3. **Strict Non-Leakage & Exclusion from Runtime/Tuning Inputs:** Holdout scenario IDs, holdout prompts, expected labels, and `data/benchmark/` (`canonical_scenarios.csv`, `safety_test_matrix.csv`, `frozen_split_manifest.json`, `data/benchmark/reviews/`) must **never** appear in `backend/app/`, `backend/fixtures/`, `data/corpus/`, `data/rules/`, `frontend/mocks/`, `data/corpus/corpus_manifest.json`, or tuning/retrieval scripts. Enforced by `scripts/validate_sa03.py` (`[6/8]`) and negative regression suite `scripts/test_sa03_guards.py`.
4. **Regression Reporting Rule (`MASTER_PLAN.md` §6):** If any holdout failure later triggers a system repair, any re-run on those holdout IDs must be logged separately as a previously seen regression run—never relabeled as fresh blinded evaluation.
