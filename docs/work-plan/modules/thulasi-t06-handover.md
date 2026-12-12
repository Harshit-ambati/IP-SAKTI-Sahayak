> **Current revision: t06-handover-v1.1 (13 December 2026).** All 21 operational source URLs now return HTTP 200: 17 PDF source records (including the superseded 2014 archive) and 4 HTML records (including the explicitly labelled CDSCO discovery page). REAL-017 and REAL-019 remain quarantined. The exact 2018 PDF is still unavailable. See [source link repair history](../../../data/corpus/SOURCE_LINK_REPAIR_HISTORY.md) and `python -B scripts/check_source_links.py --live`. The dated v1.0 recheck below is retained as historical evidence, not the current access-link inventory.

# Task T-06: Source Freshness Recheck, Exclusions Ledger & Final Corpus Handover (`t06-handover-v1.0`)

**Owner:** Thulasi (`@Nagathulasi01`)
**Phase:** T-06 (Weeks 15–16 | Freshness recheck, repairs/quarantine confirmation & handover)
**Branch:** `thulasi/t-06-phase-6`
**Tracking Issue:** [Issue #51](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/51)
**Prior Merged Phase:** [T-05 PR #50](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/50) (merged `2026-12-11T19:20:26Z` at commit `e8cd8411cc19d64a2a016c5cc373cb5aa52ecc57`; Issue #49 closed)
**Requested Reviewers:** Harshit (`@Harshit-ambati`, corpus activation & technical integration), Deepshika (`@deepshikapalepu20`, domain terminology & locator parity)

---

## 1. Weeks 15–16 Scope & Gate Compliance

Consistent with `MASTER_PLAN.md` and `docs/work-plan/modules/02-thulasi.md`:
- Weeks 15–16 introduced **zero new features** or unreviewed shortcut approvals.
- Every official URL across all **21 sources (`REAL-001`–`REAL-021`)** was re-verified live on `2026-12-12`.
- H-02 approved SQLite passage digests (`PASS-002`, `PASS-003`, `PASS-004`) remain unchanged, while all T-04/T-05 reviewed additions remain staged (`activated = 0`) pending Harshit's staff review via `backend.app.db.corpus_refresh`.

---

## 2. Live Source Recheck Findings (`2026-12-12`)

1. **16/16 Operative PDFs (`HTTP 200` + Exact Byte-for-Byte SHA-256 Match):**
   - `REAL-001`, `REAL-002`, `REAL-003`, `REAL-004`, `REAL-005`, `REAL-008`, `REAL-009`, `REAL-010`, `REAL-011`, `REAL-012`, `REAL-013`, `REAL-014`, `REAL-016`, `REAL-018`, `REAL-020`, `REAL-021` returned `HTTP 200` with identical SHA-256 bytes to those recorded in T-04/T-05.
2. **3/3 Official HTML Portals (`HTTP 200` + Diff-Verified Zero Legal Text Changes):**
   - `REAL-006` (WIPO GRATK Treaty): `4,488` chars of treaty text unchanged; ratification commencement still pending (`UNKNOWN_pending_ratification_threshold`); HTML wrapper hash refreshed (`cdd744fb...`).
   - `REAL-007` (CSIR-TKDL Overview): TKDL framework text unchanged (CSIR site nav/footer updated `11/Dec/2026`); HTML snapshot hash refreshed (`33a8d36d...`); restricted dossiers remain excluded.
   - `REAL-015` (PIB `PRID=2148433`, Rule 170): Press release body identical (visitor counter incremented `1283 -> 1314`); HTML snapshot hash refreshed (`b0c0f38f...`); Rule 170 remains quarantined (`omitted_superseded_gsr360e`, stayed subjudice `W.P.(C) 645/2022`).
3. **2/2 Quarantined `HTTP 404` URLs Reconfirmed (`2026-12-12` Differentiated Dispositions):**
   - `REAL-017` (2014 ABS Regulations, superseded `2025-04-30` by `REAL-021`): tracked as **`superseded—replacement available`**; archived and permanently excluded from current-law answers (serve verified replacement `REAL-021` / `PASS-038`–`039`; no need to restore 2014 URL).
   - `REAL-019` (2018 CDSCO Phytopharmaceutical Guidance): tracked as **`official copy unavailable—quarantined`** after re-checking `cdsco.gov.in` (`Guidance-documents/`, `Traditional_Drugs/`, `New-Drugs/`, `Subsequent-New-Drugs/`) on `2026-12-12` without finding the exact 2018 CDSCO PDF; stays quarantined using `PASS-012` / `PASS-022` only unless/until an official copy is located, verified, checksummed, and independently reviewed. Neither source is marked active merely to clear the 404.

---

## 3. Delivered Final Handover Artifacts

- Final freshness, register, provision-status, exclusion, access-condition & review ledger: [`T06_SOURCE_FRESHNESS_AND_HANDOVER.md`](../../../data/corpus/T06_SOURCE_FRESHNESS_AND_HANDOVER.md)
- Refreshed metadata & checksums (`capture_date = 2026-12-12`): [`source_register.csv`](../../../data/corpus/source_register.csv), [`RETRIEVAL_INSTRUCTIONS.md`](../../../data/corpus/RETRIEVAL_INSTRUCTIONS.md), [`CHANGELOG.md`](../../../data/corpus/CHANGELOG.md)
- Final handover manifest (`t06-handover-v1.0`): [`corpus_manifest.json`](../../../data/corpus/corpus_manifest.json)
- Module tracking & validators: [`02-thulasi.md`](02-thulasi.md), [`validate_t06.py`](../../../scripts/validate_t06.py), [`test_t06_guards.py`](../../../scripts/test_t06_guards.py) (plus `validate_t04.py` & `validate_t05.py` updated for `t06-handover-v1.0` compatibility while keeping all `test_t05_guards.py` passing)

---

## 4. Open Dependencies & Blockers Disclosed Honestly

- **Full 120-Case RAG Claim-Support Gate (`H-04` / Issue #48):** Full generated-output scoring (`>= 90%` supported material claims) remains blocked until `H-04` integrates the RAG/classification benchmark runner into `main`.
- **Corpus Activation Gate:** Promoting reviewed passages beyond H-02 (`PASS-002`–`004`) to `activated = 1` remains gated on Harshit's SQLite refresh (`corpus_refresh`) and staff activation review.
