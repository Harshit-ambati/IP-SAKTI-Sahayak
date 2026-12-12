> **URL maintenance revision (13 December 2026):** Current manifest is `t06-handover-v1.1`. Run `python -B scripts/check_source_links.py --live --output output/source-links.json` to check every operational source and fixture URL. REAL-017 uses an official Assam archive; REAL-019 links only to the official CDSCO discovery portal, not the missing 2018 PDF. Both remain excluded from current-law answers. See `SOURCE_LINK_REPAIR_HISTORY.md` for original unavailable URLs and the URL-only language freeze revision.

# Corpus Retrieval & Verification Instructions (Task T-06 Final Handover v1)

**Version:** `t06-handover-v1.0`
**Last Freshness Recheck:** `2026-12-12`
**Owner:** Thulasi (`@Nagathulasi01`) | **Activation Owner:** Harshit (`@Harshit-ambati`)
**Purpose:** Deterministic instructions to fetch, hash, and verify all 21 official corpus instruments (`REAL-001`–`REAL-021`) and 40 reviewed/quarantined provision passages (`PASS-001`–`PASS-040`) outside git without redistributing third-party binaries or accessing restricted databases.

---

## 1. General Rules & Boundaries
1. **No Raw Binaries in Git:** Official PDFs and HTML snapshots remain outside the repository (`backend/data/raw_sources/`) and are verified byte-for-byte against the SHA-256 digests recorded in `source_register.csv` and `corpus_manifest.json`.
2. **Quarantined & Unverified Sources:** Do **not** index `REAL-015` (`omitted_superseded_gsr360e`, stayed subjudice), `REAL-017` (`superseded_quarantined_2014_abs`, superseded by `REAL-021` on 2025-04-30), or `REAL-019` (`unverified_source_url_404`) into the active answer index.
3. **TKDL Non-Scraping Boundary:** For `REAL-007` (`TKDL Public Overview`, `https://www.csir.res.in/en/documents/tkdl`), capture only the public CSIR-TKDL overview page. Never crawl, scrape, automate login, or ingest restricted TKDL dossier portals.
4. **Canonical Repository Artifact Hashing:** Versioned CSV and JSON corpus/rule artifacts (`data/corpus/*.csv`, `data/rules/*.json`) use canonical **UTF-8 LF (`\n`)** byte representation (enforced via `.gitattributes` and normalized in `scripts/validate_t04.py`) so manifest SHA-256 checks are identical across Windows, Linux CI, and `git archive` snapshots. Downloaded official source PDFs/HTMLs are hashed strictly **byte-for-byte**.

---

## 2. Automated Verification of Staged CSV/Rule Artifacts & H-02 Record Digests
Repository corpus files are checksummed in [`corpus_manifest.json`](corpus_manifest.json) and verified cleanly via:
```powershell
python -B scripts/validate_t06.py
python -B scripts/validate_t05.py
python -B scripts/validate_t04.py
```
For the three H-02 approved provisions (`PASS-002`, `PASS-003`, `PASS-004`), `backend/app/db/activate_h02.py` additionally enforces SHA-256 record digests (`source_id`, `jurisdiction`, `document_title`, `locator`, `paraphrased_content`, `source_url`) before SQLite activation:
- `PASS-002`: `856a8e00139d1275986040c717bdad1dae80f8ebfd5df6cf8f6c099789d6a137`
- `PASS-003`: `ebe334fd446dc0227665689272f5bb3649ec5b1d32ba8d46e74f100d7630c694`
- `PASS-004`: `40fee08ef6b212d00be9500a56ca5e204da66ab3eac68357295f6c6823b5c1b1`

---

## 3. Official Instrument Retrieval & Checksum Table (Rechecked 2026-12-12)

| Source ID | Status in Index | Verified Official Portal URL | Recorded Checksum (Byte-for-Byte) & Locator Notes |
|---|---|---|---|
| `REAL-001` | Partially active (`PASS-002` H-02) | `https://www.ipindia.gov.in/frontend/pdf/patents/1_113_1_The_Patents_Act__1970___incorporating_all_amendments_till_1-08-2024.pdf` | `sha256:d57084888c69d70b16ed6a52a612363a526994203effa58880a26faaaa6e0678` (665,996 bytes); s. 3(p) p. 10, s. 3(e), s. 3(d). |
| `REAL-002` | Staged pending activation | `https://cdsco.gov.in/opencms/export/sites/CDSCO_WEB/Pdf-documents/acts_rules/2016DrugsandCosmeticsAct1940Rules1945.pdf` | `sha256:62bc0d8fd5f9d0c6be90b2fb86f67f8ed5280ac719a038fbf9f26fc8aa5036bf` (8,643,659 bytes); s. 3(a) p. 6, s. 3(aaa) p. 7, s. 3(h) p. 8, First Sched pp. 35–36, r. 2(eb) p. 39. |
| `REAL-003` | Partially active (`PASS-003`, `PASS-004` H-02) | `https://stg-old.fssai.gov.in/upload/notifications/2022/05/62789a20b54bdGazette_Notification_Ayurveda_Aahara_09_05_2022.pdf` | `sha256:1ae8cfc632fad0a775316a84999a48adb6cf4b47d05bd4faa75f5190c511f699` (2,307,105 bytes); Reg 2(b), 3(4), 8, 13(a), 13(f), Sched A (pp. 15–17). |
| `REAL-004` | Staged pending activation | `https://nbaindia.nic.in/sites/default/files/2026-05/BD_Rules.pdf` | `sha256:33ec189d783e1124cb9c7f027ea9fabcae850bbb3df1a6753cdebc7fe776f4d1` (2,414,630 bytes); Rule 1(2), Form 7, Form 8. |
| `REAL-005` | Staged pending activation | `https://nbaindia.nic.in/sites/default/files/2026-05/AmendmentBD_Rules.pdf` | `sha256:a32a3bcac48955f0285e7a5c589880e6bfa00ac9f5d53c3d969616761d4dc63a` (1,913,922 bytes); 2025 amendment schedules. |
| `REAL-006` | Bounded International only | `https://www.wipo.int/wipolex/en/treaties/textdetails/19849` | `html_sha256:cdd744fb00da47a032e9f036934404f4a77be68875aa753fefaffe43f6fe56ae` (30,856 bytes HTML refreshed `2026-12-12`; treaty text unchanged); Articles 3, 5, 6. |
| `REAL-007` | Bounded public overview only | `https://www.csir.res.in/en/documents/tkdl` | `html_sha256:33a8d36d38202501b8b83437438d64fd0398218c278dfd8f3cf7b89d9c61e634` (107,338 bytes HTML refreshed `2026-12-12`; TKDL body unchanged); public CSIR-TKDL overview only. |
| `REAL-008` | Staged pending activation | `https://nbaindia.nic.in/sites/default/files/2026-11/cleanbdactA5.pdf` | `sha256:ed72d976e3a338a95d80bf380398cd6d0d2d256a0914fb8e4a1906cea5c8f826` (1,832,857 bytes); s. 6(1), 6(1A), 6(1B), s. 7(1) proviso (`PASS-040`), s. 40 (pp. 13–14, 33). |
| `REAL-009` | Staged pending activation | `https://cdsco.gov.in/opencms/export/sites/CDSCO_WEB/Pdf-documents/acts_rules/2016DrugsandCosmeticsAct1940Rules1945.pdf` | `sha256:62bc0d8fd5f9d0c6be90b2fb86f67f8ed5280ac719a038fbf9f26fc8aa5036bf` (8,643,659 bytes); Rule 158(B)(I) & (II) (pp. 182–184). |
| `REAL-010` | Staged pending activation | `https://ipindia.gov.in/storage/uploads/docs-operator/220f0e1c-1301-4f0f-84a0-6709fa66c592.pdf` | `sha256:6e4945840b00a79f97d9e5d3d42962e0e30eb343f6b0d6a9bb7f0d5971e4652c` (317,122 bytes); Para 13 (p. 4), Para 14 GPs 2, 3, 6 & Para 15 (pp. 4–8). |
| `REAL-011` | Staged pending activation | `https://www.fssai.gov.in/upload/advisories/2025/07/68835f872eaf4Order%20dated%2025-07-2025%20enclosing%20Ayurveda%20Aahara.pdf` | `sha256:498d6f579357e7bb8e8d7b9f7741db5863f6eea8d29ffd559ff9add7d32d7edc` (9,881,569 bytes); 25 Jul 2025 Category A order. |
| `REAL-012` | Staged pending activation | `https://www.cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2018/UploadGazette_NotificationsFiles/GSR_918-E-dated-30-11-2015.pdf` | `sha256:add09d13877ca9195bf97ee49ed7c20cdad3bb51ff1f1fac3ec26b0f72a3d7ab` (126,638 bytes); Rule 2(eb) & Schedule Y Appendix I B (pp. 6–10). |
| `REAL-013` | Staged pending activation | `https://www.ipindia.gov.in/frontend/pdf/patents/1_113_1_The_Patents_Act__1970___incorporating_all_amendments_till_1-08-2024.pdf` | `sha256:d57084888c69d70b16ed6a52a612363a526994203effa58880a26faaaa6e0678` (665,996 bytes); s. 10(4)(d)(ii)(D) (p. 13). |
| `REAL-014` | Staged pending activation | `https://www.ipindia.gov.in/storage/uploads/docs-operator/17e7b633-4b6f-4737-9408-8c8fe72c9cfc.pdf` | `sha256:2c7c546b595ce1137f08cbd977f9e17ba1668cbf78e9c2fd124ef8961158abe2` (1,876,217 bytes); G.S.R. 211(E) Form 1 Para 12(iii) & r. 131(2) Form 27 (pp. 22–37). |
| `REAL-015` | **Quarantined (`omitted_superseded_gsr360e`, subjudice)** | `https://www.pib.gov.in/PressReleasePage.aspx?PRID=2148433&reg=48&lang=2` | `html_sha256:b0c0f38f87030ba225d5dda410eebfbf1242acefbb072f4edc3b229001e7b98a` (91,279 bytes HTML refreshed `2026-12-12`; release text unchanged); PIB release confirming G.S.R. 360(E) omission & 2024-08-27 SC stay (subjudice); quarantined pending legal verification. Do not activate. |
| `REAL-016` | Staged pending activation | `https://www.indiacode.nic.in/indiacode/bitstream/123456789/1412/1/A1954-21.pdf` | `sha256:2140521aae8b7954dc5181f5d541e4431ae0a9dd494c3744bebba2f562bbe630` (314,359 bytes); DMR Act 1954 Sections 3 and 4 (pp. 4–5). |
| `REAL-017` | **Quarantined (`superseded_quarantined_2014_abs`)** | `https://nbaindia.nic.in/sites/default/files/2026-05/ABS_Regulations_2014.pdf` | `unavailable_official_url_404`; expressly superseded on 2025-04-30 by `REAL-021` (saving prior acts/omissions). Do not activate. |
| `REAL-018` | Staged pending activation | `https://www.fssai.gov.in/upload/uploadfiles/files/Gazette_Notification_Advertising_Claims_27_11_2018.pdf` | `sha256:58184c716ad254e2ec698e3c4d212dfaacea4bf43cc09dcd48daeb590e94d9f4` (1,178,339 bytes); Reg 4(1), 4(13) & Reg 10(1) (pp. 22, 25). |
| `REAL-019` | **Quarantined (`unverified_source_url_404`)** | `https://cdsco.gov.in/opencms/export/sites/CDSCO_WEB/pdf-page/guidance_phytopharmaceutical.pdf` | `unavailable_official_url_404`; exact 2018 CDSCO guidance remains unverified. Keep out of active answer index. |
| `REAL-020` | Staged pending activation | `https://plantauthority.gov.in/sites/default/files/ppvfract2001.pdf` | `sha256:24873381a20faead56285b48a7eb898586fd46e90b0cbb77dd515ab38921806e` (178,955 bytes); PPV&FR Act s. 39(1)(iv) (p. 26). |
| `REAL-021` | Staged pending activation | `https://nbaindia.nic.in/sites/default/files/2026-07/GNABSREG_2025.pdf` | `sha256:15beed19974f0948db417a6a0be39d147f8ff5b1871824888a2062b37a4f20e0` (1,512,354 bytes); 2025 ABS Regs (pp. 16–20), Regs 4(1)/5(7) slabs, Reg 5(1) s. 40 & Reg 5(7) MoEFCC provisos, Regs 4(4)/5(8) special-resource limits, & Regs 7(3)/8(1)/9 IPR slabs; supersedes 2014 ABS Regs. |

---

## 4. Local Checksum Capture Command (PowerShell)
When downloading official files locally during Week 8+ ingestion, verify each byte-for-byte SHA-256 hash cleanly without committing raw PDFs:
```powershell
Get-ChildItem -Path .\raw_sources\ -File | ForEach-Object {
    $h = Get-FileHash -Path $_.FullName -Algorithm SHA256
    "$($_.Name)  $($h.Hash.ToLower())"
}
```
