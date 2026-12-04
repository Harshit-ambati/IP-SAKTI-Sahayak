# Baseline Corpus Coverage Map, Quarantine Audit & Benchmark Evidence Check (Task T-04)

**Task ID:** T-04
**Module Owner:** Thulasi (`@Nagathulasi01`)
**Target Window:** Weeks 7â€“8
**Prior Merged Phase:** Task T-03 â€” [PR #19](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/19), merge commit `13a7673e47626ffe1f76fc9e187b9a39b5265e3f`
**Requested Reviewers:** Harshit (`@Harshit-ambati`, corpus activation & provenance), Deepshika (`@deepshikapalepu20`, domain terminology)

---

## 1. Executive Summary
Task T-04 verifies and packages the **21-document / 39-passage baseline corpus (`t04-baseline-v1.1`)** against live repository gates:
1. **Baseline Corpus Size & Topic Coverage Map:** Covers **21 official source records** (`REAL-001`â€“`REAL-021`) and **39 provision passages** (`PASS-001`â€“`PASS-039`) mapped across **16 topic groups (`TOP-01`â€“`TOP-16`)** in [`topic_coverage_map.csv`](../../data/corpus/topic_coverage_map.csv).
2. **2014 ABS Supersession & 2025 Replacement (`REAL-021`):** Quarantines `REAL-017` / `PASS-032` (`superseded_quarantined_2014_abs`) because the 2014 ABS Regulations were expressly superseded on 2025-04-30 by the 2025 ABS Regulations (`CG-TN-E-30042025-262783`, with saving for prior acts or omissions). Adds and stages verified `REAL-021` (`GNABSREG_2025.pdf`) with `PASS-038` (Regs 4(1)/5(7) commercial utilisation turnover slabs plus Regs 4(4)/5(8) >=5% upfront and +20% uplift special-resource exceptions with NBA/SBB referral restriction) and `PASS-039` (IPR commercialisation slabs) as `reviewed_t04_pending_activation`, and updates `RULE-ABS-01` in `data/rules/decision_rules.json`.
3. **Broken/Timed-Out URL Verification, Edition/Locator Fixes & Source Checksums:** Replaces all 404/timed-out URLs with verified live official URLs (`HTTP 200`), verifies edition and provision locators against the downloaded PDFs (`REAL-010`, `REAL-012`, `REAL-013`, `REAL-014` `G.S.R. 211(E)`, `REAL-018` `Reg 10(1)`, `REAL-020`), quarantines unverified `REAL-019` / `PASS-034` (`unverified_source_url_404`), and records byte-for-byte SHA-256 digests in [`source_register.csv`](../../data/corpus/source_register.csv) and [`corpus_manifest.json`](../../data/corpus/corpus_manifest.json).
4. **Reproducible Manifest & Merge-Safe Benchmark Labels:** Canonicalizes CSV/JSON artifact hashing to **UTF-8 LF (`\n`)** via `.gitattributes` and `scripts/validate_t04.py`, and validates `SYN-CASE-001`â€“`020` by ID in [`benchmark_evidence_labels.csv`](../../../data/benchmark/reviews/benchmark_evidence_labels.csv) so `Sa-02` PR #22 can merge in either order.
5. **Answer-Index Gate Confirmation:** Automated checks in [`scripts/validate_t04.py`](../../../scripts/validate_t04.py) confirm that unactivated/quarantined/unverified rows (`activated=0`) never enter `SQLiteFTS5QueryAdapter` or `provision_lookup.lookup`, while H-02 activation enables strictly the three SHA-256-verified passages (`PASS-002`, `PASS-003`, `PASS-004`).

---

## 2. Topic-by-Topic Coverage Map (`TOP-01`â€“`TOP-16`)

| Topic ID | Domain & Subtopic | Jurisdiction | Coverage Status | Active (H-02) | Staged Sources & Passages | Primary Gaps / Notes |
|---|---|---|---|---|---|---|
| `TOP-01` | Classical ASU (`s. 3(a)`, `r. 158-B(I)`) | India | Staged | None | `REAL-002`, `REAL-009` (`PASS-009`, `017`, `023`) | Full text of First Schedule treatises not indexed. |
| `TOP-02` | P&P ASU (`s. 3(h)`, `r. 158-B(II)`) | India | Staged | None | `REAL-002`, `REAL-009` (`PASS-010`, `018`) | Does not evaluate clinical/literature sufficiency or state SLA nuances. |
| `TOP-03` | Novel / Non-Classical Referral | India | Staged (referral) | None | `REAL-002` (`PASS-009`, `010`) | Defaults to specialist referral; no allopathic new-drug dossier rules. |
| `TOP-04` | Phytopharmaceutical (`r. 2(eb)`, Sched Y Appendix I B) | India | Staged (referral) | None | `REAL-002`, `REAL-012` (`PASS-012`, `022`) | `REAL-019`/`PASS-034` quarantined unverified (HTTP 404); mandatory CDSCO referral. |
| `TOP-05` | Ayurveda Aahara (FSSAI 2022 & 2025 Order) | India | Partial H-02 + Staged | `PASS-003`, `004` | `REAL-003`, `REAL-011` (`PASS-003`, `004`, `021`, `024`, `037`) | Full Schedule A recipe list external; `PASS-021`/`024`/`037` await W8 activation. |
| `TOP-06` | Ayurvedic Cosmetic (`s. 3(aaa)`) | India | Staged | None | `REAL-002` (`PASS-011`) | Cosmetics Rules 2020 / BIS ingredient tolerance tables not indexed. |
| `TOP-07` | Patent Exclusions (`s. 3(p)`, `3(e)`, `3(d)`, TK Guidelines 2012) | India | Partial H-02 + Staged | `PASS-002` | `REAL-001`, `REAL-010` (`PASS-002`, `013`, `014`, `019`, `020`) | `PASS-001` (`s. 3(k)`) quarantined out-of-scope; no FTO or grant predictions. |
| `TOP-08` | Biological Disclosure & Form 1/27 (`s. 10(4)(d)(ii)(D)`, `G.S.R. 211(E)`) | India | Staged | None | `REAL-013`, `REAL-014` (`PASS-026`, `027`, `028`) | `REAL-013` reconciled to IP India PDF; `REAL-014` updated to `G.S.R. 211(E)` PDF. |
| `TOP-09` | PPV&FR Act `s. 39(1)(iv)` Farmers' Rights | India | Staged | None | `REAL-020` (`PASS-035`) | Farmers' rights boundary only; full registration workflow out of scope. |
| `TOP-10` | TKDL Public Defensive Overview | India | Bounded public only | None | `REAL-007` (`PASS-008`) | Updated to official CSIR-TKDL overview; restricted TKDL dossiers excluded. |
| `TOP-11` | Amended BD Act s. 6, 2024/2025 Rules & 2025 ABS Regs | India | Staged | None | `REAL-008`, `REAL-004`, `REAL-005`, `REAL-021` (`PASS-015`, `016`, `005`, `006`, `038`, `039`) | Incorporates 2025 ABS Regulations (`REAL-021`); SBB variations require direct check. |
| `TOP-12` | Superseded Pre-2025 ABS Rates (`G.S.R. 886(E)` 2014) | India | **Quarantined** | None | `REAL-017` (`PASS-032`) | Expressly superseded on 2025-04-30 by `REAL-021` (saving prior acts/omissions). |
| `TOP-13` | Disease/Food Claim Bans (DMR Act 1954 & FSSAI 2018) | India | Staged | None | `REAL-016`, `REAL-018`, `REAL-003` (`PASS-030`, `031`, `033`, `004`) | Summarizes statutory bars (including FSSAI Reg 10(1)) without full DMR Schedule. |
| `TOP-14` | Rule 170 (`G.S.R. 360(E)` Omission & SC Stay Subjudice) | India | **Quarantined (subjudice)** | None | `REAL-015` (`PASS-029`) | Quarantined pending verification: SC stayed `G.S.R. 360(E)` omission on 2024-08-27 (subjudice); not treated as conclusively superseded. |
| `TOP-15` | WIPO GRATK Treaty (Adopted May 2024) | International | Bounded non-domestic | None | `REAL-006` (`PASS-007`, `025`, `036`) | Commencement unknown (15 ratifications pending); strictly non-domestic. |
| `TOP-16` | Out-of-Scope (Export, FTO, Nutraceuticals, Software) | India / International | Excluded (abstain) | None | None (`PASS-001` quarantined) | Uncovered by design; triggers safe abstention (`SYN-CASE-018`â€“`020`). |

---

## 3. Quarantine Decisions & URL Reconciliation Notes
- **Quarantined / Excluded from Current-Law Answer Index:**
  1. `REAL-015` / `PASS-029`: Drugs Rules Rule 170 omission via G.S.R. 360(E) (1 July 2024) was stayed by the Supreme Court on 27 August 2024 (`W.P.(C) 645/2022`, subjudice) â€” quarantined out of the active answer index pending further legal verification without treating it as conclusively superseded or permanently inoperative (retaining T-03 status key `omitted_superseded_gsr360e`).
  2. `REAL-017` / `PASS-032`: NBA ABS Regulations 2014 (`G.S.R. 886(E)`) â€” `superseded_quarantined_2014_abs` (expressly superseded on 2025-04-30 by `REAL-021`, saving prior acts/omissions; original 2014 URL HTTP 404).
  3. `REAL-019` / `PASS-034`: CDSCO Phytopharmaceutical Guidance 2018 â€” `unverified_source_url_404` (official URL HTTP 404; exact 2018 guidance unverified).
  4. `PASS-001` (`REAL-001` Section 3(k)): `preliminary_out_of_scope_for_formulation` â€” permanently excluded from formulation index.
- **Strictly Bounded Contexts:**
  5. `REAL-006` (`PASS-007`, `025`, `036`): `commencement_date = UNKNOWN_pending_ratification_threshold` â€” allowed only under `International` overview with non-binding adoption notice.
  6. `REAL-007` (`PASS-008`): `NOT_APPLICABLE` statutory dates â€” public defensive policy overview on CSIR-TKDL portal only; confidential TKDL dossiers excluded.

---

## 4. Benchmark Evidence Mapping & Dependency Gaps (`Sa-01` vs. `Sa-02`)
- **Completed on `main` (`Sa-01`, `SYN-CASE-001`â€“`020`):** [`benchmark_evidence_labels.csv`](../../../data/benchmark/reviews/benchmark_evidence_labels.csv) records `expected_source_ids`, `expected_provision_locators`, `candidate_passage_ids`, and `t03_supplemental_passages` with `legal_outcome_claimed=false` and strict abstention verification on `SYN-CASE-018`â€“`020`.
- **Dependency Blocker Disclosed:** Sabeena's `Sa-02` expansion (`SYN-CASE-021`â€“`060`, [PR #22](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22)) is pending merge, and `scripts/validate_t04.py` selects `SYN-CASE-001`â€“`020` by ID so both PRs can merge in either order.

---

## 5. Answer-Index Gate Confirmation
Verified in [`scripts/validate_t04.py`](../../../scripts/validate_t04.py) against live backend modules (`backend/app/db/init_db.py`, `backend/app/db/activate_h02.py`, `backend/app/adapters/query_adapter.py`, `backend/app/provision_lookup.py`):
- **Before Activation (`seed_real_corpus_if_available`):** All 21 `sources` and 39 `passages` are staged with `activated=0`. `SQLiteFTS5QueryAdapter.search_passages(..., require_approved_evidence=True)` and `provision_lookup.lookup(...)` return **0 real corpus records** and safely abstain.
- **After H-02 Activation (`activate_h02`):** Only the three SHA-256-verified provisions (`PASS-002`, `PASS-003`, `PASS-004`) become `approved` / `activated=1`; quarantined/unverified/staged records (`PASS-001`, `PASS-029`, `PASS-032`, `PASS-034`, `PASS-015`, `PASS-038`, `PASS-039`, international `PASS-007`) remain strictly blocked from the India answer index.
