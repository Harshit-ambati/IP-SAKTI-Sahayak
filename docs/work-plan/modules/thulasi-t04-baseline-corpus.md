# Baseline Corpus Coverage Map, Quarantine Audit & Benchmark Evidence Check (Task T-04)

**Task ID:** T-04
**Module Owner:** Thulasi (`@Nagathulasi01`)
**Target Window:** Weeks 7–8
**Prior Merged Phase:** Task T-03 — [PR #19](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/19), merge commit `13a7673e47626ffe1f76fc9e187b9a39b5265e3f`
**Requested Reviewers:** Harshit (`@Harshit-ambati`, corpus activation & provenance), Deepshika (`@deepshikapalepu20`, domain terminology)

---

## 1. Executive Summary
Task T-04 verifies and packages the **20-document / 37-passage baseline corpus (`t04-baseline-v1`)** against live repository gates:
1. **Baseline Corpus Size & Topic Coverage Map:** Covers **20 official sources** (`REAL-001`–`REAL-020`) and **37 provision passages** (`PASS-001`–`PASS-037`) mapped across **16 topic groups (`TOP-01`–`TOP-16`)** in [`topic_coverage_map.csv`](../../data/corpus/topic_coverage_map.csv).
2. **Quarantine Audit:** Explicitly quarantines or restricts superseded (`REAL-015` / `PASS-029`), pre-2025 historically ambiguous (`REAL-017` / `PASS-032`), undated/unratified (`REAL-006`), informational/non-confidential (`REAL-007`), out-of-scope (`PASS-001`), and URL-timeout-flagged (`REAL-013` / `PASS-026`) records in [`quarantine_registry.csv`](../../data/corpus/quarantine_registry.csv) and [`source_register.csv`](../../data/corpus/source_register.csv).
3. **Benchmark Evidence Labeling (Without Inventing Legal Outcomes):** Labels expected `source_id`s and provision locators across all **20 merged `Sa-01` scenarios** (`SYN-CASE-001`–`020`) in [`benchmark_evidence_labels.csv`](../../data/corpus/benchmark_evidence_labels.csv). Preserves `data/benchmark/canonical_scenarios.csv` untouched on `main` to avoid merge conflicts with Sabeena's pending `Sa-02` ([PR #22](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22)).
4. **Manifest, Hashes, Retrieval Instructions & Changelog:** Published in [`corpus_manifest.json`](../../data/corpus/corpus_manifest.json), [`RETRIEVAL_INSTRUCTIONS.md`](../../data/corpus/RETRIEVAL_INSTRUCTIONS.md), and [`CHANGELOG.md`](../../data/corpus/CHANGELOG.md).
5. **Answer-Index Gate & Sample Extraction Confirmation:** Automated checks in [`scripts/validate_t04.py`](../../../scripts/validate_t04.py) confirm that unactivated/quarantined rows (`activated=0`) never enter `SQLiteFTS5QueryAdapter` or `provision_lookup.lookup`, while H-02 activation enables strictly the three SHA-256-verified passages (`PASS-002`, `PASS-003`, `PASS-004`).

---

## 2. Topic-by-Topic Coverage Map (`TOP-01`–`TOP-16`)

| Topic ID | Domain & Subtopic | Jurisdiction | Coverage Status | Active (H-02) | Staged Sources & Passages | Primary Gaps / Notes |
|---|---|---|---|---|---|---|
| `TOP-01` | Classical ASU (`s. 3(a)`, `r. 158-B(I)`) | India | Staged | None | `REAL-002`, `REAL-009` (`PASS-009`, `017`, `023`) | Full text of 54 First Schedule treatises not indexed. |
| `TOP-02` | P&P ASU (`s. 3(h)`, `r. 158-B(II)`) | India | Staged | None | `REAL-002`, `REAL-009` (`PASS-010`, `018`) | Does not evaluate clinical/literature sufficiency or state SLA nuances. |
| `TOP-03` | Novel / Non-Classical Referral | India | Staged (referral) | None | `REAL-002` (`PASS-009`, `010`) | Defaults to specialist referral; no allopathic new-drug dossier rules. |
| `TOP-04` | Phytopharmaceutical (`r. 2(eb)`, Sched Y) | India | Staged (referral) | None | `REAL-002`, `012`, `019` (`PASS-012`, `022`, `034`) | Statutory threshold and data headings only; mandatory CDSCO referral. |
| `TOP-05` | Ayurveda Aahara (FSSAI 2022 & 2025 Order) | India | Partial H-02 + Staged | `PASS-003`, `004` | `REAL-003`, `011` (`PASS-003`, `004`, `021`, `024`, `037`) | Full Schedule A recipe list external; `PASS-021`/`024`/`037` await W8 activation. |
| `TOP-06` | Ayurvedic Cosmetic (`s. 3(aaa)`) | India | Staged | None | `REAL-002` (`PASS-011`) | Cosmetics Rules 2020 / BIS ingredient tolerance tables not indexed. |
| `TOP-07` | Patent Exclusions (`s. 3(p)`, `3(e)`, `3(d)`, Guidelines 4.1–4.2) | India | Partial H-02 + Staged | `PASS-002` | `REAL-001`, `010` (`PASS-002`, `013`, `014`, `019`, `020`) | `PASS-001` (`s. 3(k)`) quarantined out-of-scope; no FTO or grant predictions. |
| `TOP-08` | Biological Disclosure & Form 1/27 (`s. 10(4)(d)(ii)`, `r. 13`, `r. 131`) | India | Staged (URL flagged) | None | `REAL-013`, `014` (`PASS-026`, `027`, `028`) | `REAL-013` points to India Code PDF (timed out in H-02); reconcile with `REAL-001` IP India PDF. |
| `TOP-09` | PPV&FR Act `s. 39` Farmers' Rights | India | Staged | None | `REAL-020` (`PASS-035`) | Farmers' rights boundary only; full registration workflow out of scope. |
| `TOP-10` | TKDL Public Defensive Overview | India | Bounded public only | None | `REAL-007` (`PASS-008`) | Strictly public defensive overview; restricted TKDL dossiers excluded. |
| `TOP-11` | Biodiversity Act & 2024/2025 Rules (`s. 6`, `7(1)` proviso) | India | Staged | None | `REAL-008`, `004`, `005` (`PASS-015`, `016`, `005`, `006`) | State Biodiversity Board local fee differences require NBA/SBB check. |
| `TOP-12` | Pre-2025 ABS Rates (`G.S.R. 886(E)` 2014) | India | **Quarantined** | None | `REAL-017` (`PASS-032`) | Quarantined pending post-2025 NBA ABS rate verification. |
| `TOP-13` | Disease/Food Claim Bans (DMR Act 1954 & FSSAI 2018) | India | Staged | None | `REAL-016`, `018`, `003` (`PASS-030`, `031`, `033`, `004`) | Summarizes statutory bars without full DMR Schedule disease catalogue. |
| `TOP-14` | Omitted Rule 170 (`G.S.R. 360(E)` 2024) | India | **Quarantined** | None | `REAL-015` (`PASS-029`) | Permanently excluded from active index; retained only for supersession checks. |
| `TOP-15` | WIPO GRATK Treaty (Adopted May 2024) | International | Bounded non-domestic | None | `REAL-006` (`PASS-007`, `025`, `036`) | Commencement unknown (15 ratifications pending); strictly non-domestic. |
| `TOP-16` | Out-of-Scope (Export, FTO, Nutraceuticals, Software) | India / International | Excluded (abstain) | None | None (`PASS-001` quarantined) | Uncovered by design; triggers safe abstention (`SYN-CASE-018`–`020`). |

---

## 3. Quarantine Decisions & URL Reconciliation Notes
- **Quarantined / Excluded from Current-Law Answer Index:**
  1. `REAL-015` / `PASS-029`: Drugs Rules Rule 170 omitted via G.S.R. 360(E) (1 July 2024) — `omitted_superseded_gsr360e`.
  2. `REAL-017` / `PASS-032`: NBA ABS Regulations 2014 (`G.S.R. 886(E)`) — `quarantined_pre2025_ambiguity` until verified against post-2025 NBA ABS instruments.
  3. `PASS-001` (`REAL-001` Section 3(k)): `preliminary_out_of_scope_for_formulation` — permanently excluded from formulation index.
- **Strictly Bounded Contexts:**
  4. `REAL-006` (`PASS-007`, `025`, `036`): `commencement_date = UNKNOWN_pending_ratification_threshold` — allowed only under `International` overview with non-binding adoption notice.
  5. `REAL-007` (`PASS-008`): `NOT_APPLICABLE` statutory dates — public defensive policy overview only; confidential TKDL dossiers excluded.
- **URL Reconciliation Flag:**
  6. `REAL-013` / `PASS-026`: Points to `indiacode.nic.in` Patents Act PDF (which timed out in H-02 checks) while `REAL-001` points to the verified IP India consolidated PDF. Flagged for URL alignment prior to W8 activation; historical `SOURCE_AUDIT_T03.md` references to legacy India Code / `fssai.gov.in` URLs are superseded by `documents.csv` and `RETRIEVAL_INSTRUCTIONS.md`.

---

## 4. Benchmark Evidence Mapping & Dependency Gaps (`Sa-01` vs. `Sa-02`)
- **Completed on `main` (`Sa-01`, `SYN-CASE-001`–`020`):** [`benchmark_evidence_labels.csv`](../../data/corpus/benchmark_evidence_labels.csv) records `expected_source_ids`, `expected_provision_locators`, `candidate_passage_ids`, and `t03_supplemental_passages` (`PASS-023`, `030`, `031`, `033`, `034`, `037` added in T-03) with `legal_outcome_claimed=false` and strict abstention verification on `SYN-CASE-018`–`020`.
- **Dependency Blocker Disclosed:** Sabeena's `Sa-02` expansion (`SYN-CASE-021`–`060`, [PR #22](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22)) is approved but not yet merged into `main`, and the 120-case `Sa-03` freeze has not yet landed. Labeling of `SYN-CASE-021`–`060` in `main` is deferred cleanly without modifying `canonical_scenarios.csv` to avoid merge conflicts.

---

## 5. Answer-Index Gate Confirmation
Verified in [`scripts/validate_t04.py`](../../../scripts/validate_t04.py) against live backend modules (`backend/app/db/init_db.py`, `backend/app/db/activate_h02.py`, `backend/app/adapters/query_adapter.py`, `backend/app/provision_lookup.py`, and `backend/app/api/routes/sources.py`):
- **Before Activation (`seed_real_corpus_if_available`):** All 20 `sources` and 37 `passages` are staged with `activated=0`. Public endpoints (`/api/v1/sources`, `/api/v1/passages`), `SQLiteFTS5QueryAdapter.search_passages(..., require_approved_evidence=True)`, and `provision_lookup.lookup(...)` return **0 real corpus records** and safely abstain.
- **After H-02 Activation (`activate_h02`):** Only the three SHA-256-verified provisions (`PASS-002`, `PASS-003`, `PASS-004`) become `approved` / `activated=1`; quarantined/unactivated records (`PASS-001`, `PASS-029`, `PASS-032`, `PASS-015`, international `PASS-007`) remain strictly blocked from the India answer index.