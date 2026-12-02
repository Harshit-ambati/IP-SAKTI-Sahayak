# Corpus Retrieval & Verification Instructions (Task T-04 Baseline v1)

**Version:** `t04-baseline-v1`
**Owner:** Thulasi (`@Nagathulasi01`) | **Activation Owner:** Harshit (`@Harshit-ambati`)
**Purpose:** Deterministic instructions to fetch, hash, and verify all 20 official corpus instruments (`REAL-001`–`REAL-020`) outside git without redistributing third-party binaries or accessing restricted databases.

---

## 1. General Rules & Boundaries
1. **No Raw Binaries in Git:** Official PDFs and HTML snapshots remain outside the repository (`backend/data/raw_sources/`) and are hashed locally during Week 8+ ingestion (`checksum_status` remains `pending_w8_file_ingestion` in git until local capture is recorded by Harshit).
2. **Quarantined Sources:** Do **not** index `REAL-015` (`omitted_superseded_gsr360e`) or `REAL-017` (`quarantined_pre2025_ambiguity`) into the active answer index. Only fetch for audit reproducibility if explicitly needed.
3. **TKDL Non-Scraping Boundary:** For `REAL-007` (`TKDL Public Overview`), capture only the public overview page. Never crawl, scrape, automate login, or ingest restricted TKDL dossier portals.
4. **Timeout Fallback (`REAL-013`):** `REAL-013` currently records `https://www.indiacode.nic.in/bitstream/123456789/1392/1/A1970-39.pdf`, which timed out during H-02 link verification. Use the verified IP India consolidated Patents Act PDF (`REAL-001`) to verify Section 10(4)(d)(ii) until `REAL-013` URL reconciliation is merged.

---

## 2. Automated Verification of Staged CSV/Rule Artifacts & H-02 Record Digests
Repository corpus files are checksummed in [`corpus_manifest.json`](corpus_manifest.json) and verified cleanly via:
```powershell
python -B scripts/validate_t04.py
```
For the three H-02 approved provisions (`PASS-002`, `PASS-003`, `PASS-004`), `backend/app/db/activate_h02.py` additionally enforces SHA-256 record digests (`source_id`, `jurisdiction`, `document_title`, `locator`, `paraphrased_content`, `source_url`) before SQLite activation:
- `PASS-002`: `856a8e00139d1275986040c717bdad1dae80f8ebfd5df6cf8f6c099789d6a137`
- `PASS-003`: `ebe334fd446dc0227665689272f5bb3649ec5b1d32ba8d46e74f100d7630c694`
- `PASS-004`: `40fee08ef6b212d00be9500a56ca5e204da66ab3eac68357295f6c6823b5c1b1`

---

## 3. Official Instrument Retrieval Table

| Source ID | Status in Index | Official Portal URL | Retrieval & Provision Locator Verification |
|---|---|---|---|
| `REAL-001` | Partially active (`PASS-002` H-02) | `https://www.ipindia.gov.in/frontend/pdf/patents/1_113_1_The_Patents_Act__1970___incorporating_all_amendments_till_1-08-2024.pdf` | Fetch PDF; check Section 3(p) (p. 10), s. 3(e), s. 3(d), and s. 10(4)(d)(ii); record SHA-256. |
| `REAL-002` | Staged pending activation | `https://ayush.gov.in/resources/pdf/quality_standards/Drugs-and-Cosmetics-Act-Rules.pdf` | Fetch PDF; check s. 3(a), First Schedule, s. 3(h), s. 3(aaa), Rule 2(eb). |
| `REAL-003` | Partially active (`PASS-003`, `PASS-004` H-02) | `https://stg-old.fssai.gov.in/upload/notifications/2022/05/62789a20b54bdGazette_Notification_Ayurveda_Aahara_09_05_2022.pdf` | Fetch Gazette PDF (`CG-DL-E-07052022-235642`); check Reg 2(b), 3(4), 8, 13(a), 13(f), Schedule A (pp. 15–17). |
| `REAL-004` | Staged pending activation | `https://nbaindia.nic.in/sites/default/files/2026-05/BD_Rules.pdf` | Fetch PDF; check Rule 1(2), Form 7, Form 8. |
| `REAL-005` | Staged pending activation | `https://nbaindia.nic.in/sites/default/files/2026-05/AmendmentBD_Rules.pdf` | Fetch PDF; check 2025 commencement and amended Form 7/8 schedules. |
| `REAL-006` | Bounded International only | `https://www.wipo.int/wipolex/en/treaties/textdetails/19849` | Fetch HTML; verify Articles 3, 5, 6 and ratification threshold status. |
| `REAL-007` | Bounded public overview only | `https://www.tkdl.res.in/tkdl/langdefault/common/Abouttkdl.asp` | Fetch public overview HTML only; never access confidential dossiers. |
| `REAL-008` | Staged pending activation | `https://www.indiacode.nic.in/bitstream/123456789/21545/1/the_biological_diversity_act%2C_2002.pdf` | Fetch PDF; verify Act 10 of 2023 amended s. 6(1), 6(1A), 6(1B), 7(1) proviso. |
| `REAL-009` | Staged pending activation | `https://ayush.gov.in/resources/pdf/quality_standards/Drugs-and-Cosmetics-Act-Rules.pdf` | Verify Rule 158-B(I) and Rule 158-B(II) in compiled Rules PDF. |
| `REAL-010` | Staged pending activation | `https://ipindia.gov.in/writereaddata/Portal/IPOGuidelines/1_37_1_guidelines-for-examination-of-patent-applications-traditional-knowledge.pdf` | Fetch PDF; verify Guidelines 2012 Paragraph 4.1 and Paragraph 4.2. |
| `REAL-011` | Staged pending activation | `https://www.fssai.gov.in/upload/advisories/2025/07/68835f872eaf4Order%20dated%2025-07-2025%20enclosing%20Ayurveda%20Aahara.pdf` | Fetch PDF; verify 25 July 2025 Category A list & FBO inclusion procedure. |
| `REAL-012` | Staged pending activation | `https://cdsco.gov.in/opencms/export/sites/CDSCO_WEB/pdf-page/GSR-918E.pdf` | Fetch PDF; verify G.S.R. 918(E) Schedule Y Appendix I/IA. |
| `REAL-013` | Flagged URL reconciliation | `https://www.indiacode.nic.in/bitstream/123456789/1392/1/A1970-39.pdf` | India Code URL timed out in H-02; cross-verify s. 10(4)(d)(ii) against `REAL-001` IP India PDF. |
| `REAL-014` | Staged pending activation | `https://ipindia.gov.in/writereaddata/Portal/Images/pdf/Patents_Amendment_Rules_2024.pdf` | Fetch PDF; verify Rule 13 Form 1 and Rule 131 Form 27. |
| `REAL-015` | **Quarantined (`omitted_superseded_gsr360e`)** | `https://ayush.gov.in/resources/pdf/quality_standards/GazOfIndiaASUD.pdf` | Historical record only; verify G.S.R. 360(E) omission dated 2024-07-01. Do not activate. |
| `REAL-016` | Staged pending activation | `https://www.indiacode.nic.in/handle/123456789/1473` | Fetch portal/PDF; verify DMR Act 1954 Sections 3 and 4. |
| `REAL-017` | **Quarantined (`quarantined_pre2025_ambiguity`)** | `https://nbaindia.nic.in/sites/default/files/2026-05/ABS_Regulations_2014.pdf` | Pre-2025 rates (`0.1%–0.5%`); verify against post-2025 NBA ABS rules before activation. |
| `REAL-018` | Staged pending activation | `https://fssai.gov.in/upload/notifications/2019/07/5d1db96860c23Gazette_Notification_Advertising_Claims_03_07_2019.pdf` | Fetch Gazette PDF; verify Regulation 4 food claims restrictions. |
| `REAL-019` | Staged pending activation | `https://cdsco.gov.in/opencms/export/sites/CDSCO_WEB/pdf-page/guidance_phytopharmaceutical.pdf` | Fetch PDF; verify Section 3 chemical profiling & marker guidance. |
| `REAL-020` | Staged pending activation | `https://www.indiacode.nic.in/handle/123456789/1908` | Fetch portal/PDF; verify PPV&FR Act 2001 Section 39 farmers' rights. |

---

## 4. Local Checksum Capture Command (PowerShell)
When downloading official files locally during Week 8+ ingestion, record each SHA-256 hash cleanly without committing raw PDFs:
```powershell
Get-ChildItem -Path .\raw_sources\ -File | ForEach-Object {
    $h = Get-FileHash -Path $_.FullName -Algorithm SHA256
    "$($_.Name)  $($h.Hash.ToLower())"
}
```