> **Current revision: t06-handover-v1.1 (13 December 2026).** All 21 operational source URLs now return HTTP 200: 17 PDF source records (including the superseded 2014 archive) and 4 HTML records (including the explicitly labelled CDSCO discovery page). REAL-017 and REAL-019 remain quarantined. The exact 2018 PDF is still unavailable. See [source link repair history](SOURCE_LINK_REPAIR_HISTORY.md) and `python -B scripts/check_source_links.py --live`. The dated v1.0 recheck below is retained as historical evidence, not the current access-link inventory.

# Task T-06 Final Source Freshness Recheck, Exclusions Log & Corpus Handover (`t06-handover-v1.0`)

**Phase:** T-06 (Weeks 15–16 | Source recheck and final versioned corpus handover)
**Version:** `t06-handover-v1.0` | **Recheck Date:** `2026-12-12`
**Owner:** Thulasi (`@Nagathulasi01`) | **Technical & Activation Owner:** Harshit (`@Harshit-ambati`) | **Terminology Reviewer:** Deepshika (`@deepshikapalepu20`)
**Prior Merged Phase:** [T-05 PR #50](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/50) (merged `2026-12-11T19:20:26Z` at commit `e8cd8411cc19d64a2a016c5cc373cb5aa52ecc57`)

---

## 1. Live URL, Digest & Effective-Status Recheck Summary (`2026-12-12`)

Every official URL across all **21 corpus sources** (`REAL-001`–`REAL-021`) was re-checked live over HTTPS on `2026-12-12`:
- **16/16 Official PDFs (`HTTP 200`, 100% Byte-for-Byte SHA-256 Match):** All operative PDFs (`REAL-001`–`REAL-005`, `REAL-008`–`REAL-014`, `REAL-016`, `REAL-018`, `REAL-020`, `REAL-021`) matched their baseline SHA-256 digests identically. Zero statutory text changes occurred.
- **3/3 Official HTML Portals (`HTTP 200`, Zero Substantive Legal Text Drift):**
  - `REAL-006` (*WIPO GRATK Treaty*, `https://www.wipo.int/wipolex/en/treaties/textdetails/19849`): Stripped treaty text unchanged (`4,488` chars; treaty remains `UNKNOWN_pending_ratification_threshold`, not in force). HTML wrapper snapshot refreshed to `html_sha256:cdd744fb00da47a032e9f036934404f4a77be68875aa753fefaffe43f6fe56ae`.
  - `REAL-007` (*CSIR-TKDL Public Overview*, `https://www.csir.res.in/en/documents/tkdl`): TKDL body text unchanged (global CSIR nav added Business Development Group link & footer updated `11/Dec/2026`). HTML snapshot refreshed to `html_sha256:33a8d36d38202501b8b83437438d64fd0398218c278dfd8f3cf7b89d9c61e634`; confidential TKDL dossiers remain strictly excluded.
  - `REAL-015` (*PIB Press Release PRID=2148433 on Drugs Rules Rule 170*): Body text unchanged except visitor counter (`1283` -> `1314`). HTML snapshot refreshed to `html_sha256:b0c0f38f87030ba225d5dda410eebfbf1242acefbb072f4edc3b229001e7b98a`; `Rule 170` (`G.S.R. 360(E)` omission stayed SC `2024-08-27`, `W.P.(C) 645/2022`) stays quarantined (`omitted_superseded_gsr360e`).
- **2/2 Quarantined `HTTP 404` URLs Reconfirmed (`2026-12-12` Differentiated Dispositions):**
  - `REAL-017` (*2014 ABS Regulations*, superseded `2025-04-30`) — **`superseded—replacement available`**: keep archived and excluded from current-law answers (no need to restore the 2014 URL); serve current ABS guidance from verified 2025 replacement `REAL-021` / `PASS-038`–`039`.
  - `REAL-019` (*2018 CDSCO Phytopharmaceutical Guidance*) — **`official copy unavailable—quarantined`**: re-checked `cdsco.gov.in` (`Guidance-documents/`, `Traditional_Drugs/`, `New-Drugs/`, `Subsequent-New-Drugs/`) and `.gov.in` archives on `2026-12-12` without locating the exact 2018 CDSCO PDF (only `REAL-012` `G.S.R. 918(E)`, legacy 2014 CDSCO FAQs, and separate IPC development guidance exist online); keep quarantined and rely only on `PASS-012` / `PASS-022` for supported topics until an exact official copy is found, checksummed, and independently reviewed. Neither `REAL-017` nor `REAL-019` is ever marked active merely to clear the 404.

---

## 2. Final Document Register, Access/Reuse Conditions & Freshness Ledger

| Source ID | Authority & Title | Jurisdiction | Effective Status (`version_status`) | Access / Reuse Status | Live HTTP (`2026-12-12`) | Activation / Review Status |
|---|---|---|---|---|---|---|
| `REAL-001` | IP India — The Patents Act 1970 | India | Operative (`s.3(p)`, `s.3(e)`, `s.3(d)`) | Public domain (Indian Copyright Act s. 52(1)(q)) | `200` (PDF exact) | `reviewed_t02_pending_activation` (`PASS-002` active in H-02) |
| `REAL-002` | CDSCO — D&C Act 1940 & Rules 1945 Compilation | India | Operative | Public domain (s. 52(1)(q)) | `200` (PDF exact) | `reviewed_t04_pending_activation` |
| `REAL-003` | FSSAI — Ayurveda Aahara Regulations 2022 | India | Operative | Public domain (Gazette) | `200` (PDF exact) | `reviewed_t02_pending_activation` (`PASS-003`, `PASS-004` active in H-02) |
| `REAL-004` | NBA — Biological Diversity Rules 2024 | India | Operative (amended by `REAL-005`) | Public domain (Gazette) | `200` (PDF exact) | `reviewed_t02_pending_activation` |
| `REAL-005` | NBA — BD Amendment Rules 2025 | India | Operative (w.e.f. `2025-11-01`) | Public domain (Gazette) | `200` (PDF exact) | `reviewed_t02_pending_activation` |
| `REAL-006` | WIPO — GRATK Treaty (Adopted May 2024) | International | Adopted treaty text (commencement unknown) | Public treaty text | `200` (HTML refreshed) | `reviewed_t02_pending_activation` (bounded `International` overview) |
| `REAL-007` | CSIR / Ayush — TKDL Public Overview | India | Informational portal | Public overview only; **restricted TKDL excluded** | `200` (HTML refreshed) | `reviewed_t04_pending_activation` |
| `REAL-008` | NBA — Biological Diversity Act 2002 (amended 2023) | India | Operative (Act 10 of 2023 w.e.f. `2024-04-01`) | Public domain (s. 52(1)(q)) | `200` (PDF exact) | `reviewed_t05_pending_activation` |
| `REAL-009` | CDSCO / Ayush — Drugs Rules Rule 158-B | India | Operative (`G.S.R. 510(E)`) | Public domain (Gazette) | `200` (PDF exact) | `reviewed_t04_pending_activation` |
| `REAL-010` | CGPDTM — TK & Biological Material Guidelines 2012 | India | Operative guidance | Public domain guidelines | `200` (PDF exact) | `reviewed_t04_pending_activation` |
| `REAL-011` | FSSAI — Category A Ayurveda Aahara Order (`25 Jul 2025`) | India | Operative order | Public domain order | `200` (PDF exact) | `reviewed_t02_pending_activation` |
| `REAL-012` | CDSCO — Phytopharmaceutical `G.S.R. 918(E)` | India | Operative (`r. 2(eb)` & Sched Y App I B) | Public domain (Gazette) | `200` (PDF exact) | `reviewed_t04_pending_activation` |
| `REAL-013` | IP India — Patents Act s. 10(`4`)(d)(ii)(D) | India | Operative | Public domain (s. 52(1)(q)) | `200` (PDF exact) | `reviewed_t04_pending_activation` (`PASS-026` staged after reconciliation) |
| `REAL-014` | CGPDTM — Patents Amendment Rules 2024 `G.S.R. 211(E)` | India | Operative (Form 1 & Form 27) | Public domain (Gazette) | `200` (PDF exact) | `reviewed_t04_pending_activation` |
| `REAL-015` | Ayush / PIB — Drugs Rules Rule 170 Stay Notice | India | Subjudice (`G.S.R. 360(E)` stayed SC `2024-08-27`) | Public PIB press release | `200` (HTML refreshed) | **`omitted_superseded_gsr360e` (Quarantined)** |
| `REAL-016` | MoHFW — Drugs & Magic Remedies Act 1954 | India | Operative | Public domain (s. 52(1)(q)) | `200` (PDF exact) | `reviewed_t04_pending_activation` |
| `REAL-017` | NBA — 2014 ABS Regulations `G.S.R. 886(E)` | India | Superseded `2025-04-30` by `REAL-021` (`superseded—replacement available`) | Public Gazette (`404` URL; archived) | `404` (Confirmed) | **`superseded_quarantined_2014_abs` (Archived / Excluded)** |
| `REAL-018` | FSSAI — Advertising & Claims Regs 2018 | India | Operative | Public domain (Gazette) | `200` (PDF exact) | `reviewed_t04_pending_activation` |
| `REAL-019` | CDSCO — Phytopharmaceutical Guidance 2018 | India | `official copy unavailable—quarantined` (`HTTP 404`) | Unverified official availability | `404` (Confirmed) | **`unverified_source_url_404` (Quarantined; use `PASS-012`/`022` only)** |
| `REAL-020` | PPV&FR Authority — PPV&FR Act 2001 s. 39 | India | Operative | Public domain (s. 52(1)(q)) | `200` (PDF exact) | `reviewed_t04_pending_activation` |
| `REAL-021` | NBA — 2025 ABS Regulations (`GNABSREG_2025.pdf`) | India | Operative (`2025-04-30`; supersedes 2014 ABS) | Public domain (Gazette) | `200` (PDF exact) | `reviewed_t05_pending_activation` |

---

## 3. Final Provision Review Ledger & Exclusions Summary (`PASS-001`–`PASS-040`)

No unreviewed passages were marked approved to inflate counts; all `40` passage records follow explicit H-02 / staged / quarantined boundaries:
- **Approved & Active in H-02 SQLite Index (`3` passages, SHA-256 pinned):**
  - `PASS-002` (`REAL-001`, Patents Act `Section 3(p)`), `PASS-003` (`REAL-003`, Ayurveda Aahara `Reg. 2(b) & Reg. 3(4)`), `PASS-004` (`REAL-003`, `Reg. 8 & Reg. 13(a)`).
- **Reviewed & Staged Pending Staff SQLite Activation (`33` passages, `activated = 0`):**
  - `reviewed_t02_pending_activation` non-H02 (`8`): `PASS-005`, `PASS-006`, `PASS-007` (International only), `PASS-013`, `PASS-014`, `PASS-021`, `PASS-024`, `PASS-025` (International only).
  - `reviewed_t03_pending_activation` (`2`): `PASS-036` (International only), `PASS-037`.
  - `reviewed_t04_pending_activation` (`21`): `PASS-008`–`PASS-012`, `PASS-015`–`PASS-020`, `PASS-022`, `PASS-023`, `PASS-026` (URL reconciled to IP India consolidated Act; staged for activation review), `PASS-027`, `PASS-028`, `PASS-030`, `PASS-031`, `PASS-033`, `PASS-035`, `PASS-039`.
  - `reviewed_t05_pending_activation` (`2`): `PASS-038` (`2025 ABS Regs 4(1)/4(4)/5(1)/5(7)/5(8)`), `PASS-040` (`BD Act Section 7(1) Proviso`).
- **Quarantined / Excluded from Current-Law India Formulation Index (`4` passages + `REAL-007` private database):**
  - `PASS-001` (`REAL-001` `Section 3(k)` software/algorithms): `preliminary_out_of_scope_for_formulation` (`exclude_permanently_from_formulation_index`).
  - `PASS-029` (`REAL-015` Drugs Rules `Rule 170`): `omitted_superseded_gsr360e` (`exclude_from_active_index_pending_verification` due to `W.P.(C) 645/2022` SC stay).
  - `PASS-032` (`REAL-017` 2014 ABS Regulations `Regs 3 & 4`): `superseded_quarantined_2014_abs` (`exclude_from_current_law_index`).
  - `PASS-034` (`REAL-019` 2018 CDSCO Phytopharmaceutical Guidance `Section 3`): `unverified_source_url_404` (`exclude_from_current_law_index`).
  - `REAL-007` Confidential TKDL records: `bounded_public_overview_only` (`exclude_restricted_tkdl_records`).

---

## 4. Handover Inventory, Validation & Open Dependencies

- **Deliverable Files Handed Over:** [`documents.csv`](documents.csv), [`source_register.csv`](source_register.csv), [`passages.csv`](passages.csv), [`topic_coverage_map.csv`](topic_coverage_map.csv) (`TOP-01`–`TOP-16`), [`quarantine_registry.csv`](quarantine_registry.csv) (`11` records), [`decision_rules.json`](../rules/decision_rules.json) (`14` bounded rules), [`corpus_manifest.json`](corpus_manifest.json) (`t06-handover-v1.0`), [`RETRIEVAL_INSTRUCTIONS.md`](RETRIEVAL_INSTRUCTIONS.md), [`CHANGELOG.md`](CHANGELOG.md), [`T06_SOURCE_FRESHNESS_AND_HANDOVER.md`](T06_SOURCE_FRESHNESS_AND_HANDOVER.md), benchmark audit files under `data/benchmark/reviews/`, and validators [`validate_t02.py`](../../scripts/validate_t02.py)–[`validate_t06.py`](../../scripts/validate_t06.py) & [`test_t05_guards.py`](../../scripts/test_t05_guards.py) / [`test_t06_guards.py`](../../scripts/test_t06_guards.py).
- **Remaining Project Dependency:** Full 120-case generated model-output claim-support scoring (`>= 90%`) remains explicitly **blocked pending `H-04` (Issue #48)**; runtime activation beyond `PASS-002`–`004` remains gated behind Harshit’s `backend.app.db.corpus_refresh` + staff activation approval workflow (`Issue #35` / `PR #38`).
