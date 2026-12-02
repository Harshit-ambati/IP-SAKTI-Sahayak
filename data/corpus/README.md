# Knowledge corpus

The corpus contains the authoritative legal and regulatory source records for IP-SAKTI Sahayak:

- [documents.csv](documents.csv): Twenty official source records and their primary URLs across Indian patent/TK law, ASU product classification, Ayurveda Aahara, biodiversity (ABS), and advertising regulations.
- [source_register.csv](source_register.csv): Comprehensive source registry with expanded provenance metadata (issuing authority, jurisdiction, enactment/commencement dates, amendment history, operative version, capture date, checksums, access/reuse status, and reviewer).
- [passages.csv](passages.csv): Thirty-seven source-backed passage summaries with precise statutory provision locators, URLs, review status, and audit notes.
- [SOURCE_AUDIT_T01.md](SOURCE_AUDIT_T01.md): Formal provenance and amendment audit note for Task T-01 (Phase 1).
- [SOURCE_AUDIT_T02.md](SOURCE_AUDIT_T02.md): Formal provenance and amendment audit note for Task T-02 (Phase 2).
- [SOURCE_AUDIT_T03.md](SOURCE_AUDIT_T03.md): Formal provenance and amendment audit note for Task T-03 (Phase 3), auditing 20 official instruments, 37 provision passages, biodiversity rules harmonization, and peer review revisions.

These are **real-source data**, not synthetic questions. The CSV holds paraphrased summaries rather than full text of official instruments. Open the source URL to inspect the underlying law or gazette text.

### Verification Status & Milestones

1. **Task T-01 Phase 1 Baseline:**
   - Verified 3 core instruments (`REAL-001`, `REAL-002`, `REAL-003`).
   - Defined initial six provisional routes and decision logic in [thulasi-t01-specification.md](../../docs/work-plan/modules/thulasi-t01-specification.md).

2. **Task T-02 Phase 2 Corpus Extension:**
   - Extended to 12 official sources and 25 passages.
   - Built minimum-question intake protocol in [thulasi-t02-intake-rules.md](../../docs/work-plan/modules/thulasi-t02-intake-rules.md).

3. **Task T-03 Phase 3 Bounded Rules & Biodiversity Harmonization:**
   - Extended corpus to **twenty reviewed official sources** (`REAL-001` through `REAL-020`) and **37 provision-level passages** (`PASS-001` through `PASS-037`).
   - Machine-readable decision rule contract implemented in [decision_rules.json](../rules/decision_rules.json).
   - Detailed specification and 10 reviewed sample rule firings published in [thulasi-t03-decision-rules.md](../../docs/work-plan/modules/thulasi-t03-decision-rules.md).
   - Harmonized *Biological Diversity Rules, 2024* (notified 22 Oct 2024, commenced 21 Dec 2024) with *Biological Diversity Amendment Rules, 2025* (notified 6 May 2025, commencing 1 Nov 2025) and *Biological Diversity Act, 2002* (as amended 2023, effective 1 Apr 2024, distinguishing s. 6(1) foreign approval Form 7 from s. 6(1A) domestic registration Form 8, s. 6(1B) commercialization approval, and s. 7(1) proviso vaid/hakim exemption).
   - Documented omission of Drugs Rules Rule 170 via G.S.R. 360(E) dated 1 July 2024 (`REAL-015`, `PASS-029` marked `omitted_superseded_gsr360e`).
   - Explicit strict TKDL non-confidentiality boundary and uncertain/needs-expert referral pathways.
   - Addressed peer review revisions on FSSAI locators (Reg 3(4) vitamins/minerals/amino acids ban, Reg 13(a) logo), WIPO Articles 5/6, checksum status (`pending_w8_file_ingestion`), and classical routing fallback to Route 7.

*Activation Gate:* Submitted for Harshit's technical review and validation before activation into the production RAG index.

For benchmark evaluation, see the [benchmark protocol](../benchmark/README.md).

## H-02 source corrections

On 1 December 2026, the India Code PDF timed out and the original FSSAI file returned HTTP 404 in the direct verification. The corpus now points to official PDFs that opened during the check. The source IDs and provision locators are unchanged. The T-01 and T-02 audit notes record the earlier review.

- `REAL-001` uses IP India's consolidated Patents Act, incorporating amendments through 1 August 2024. Section 3(p) appears on PDF page 10. [Official PDF](https://www.ipindia.gov.in/frontend/pdf/patents/1_113_1_The_Patents_Act__1970___incorporating_all_amendments_till_1-08-2024.pdf#page=10)
- `REAL-003` uses the Gazette PDF linked from FSSAI's regulations register, notification `CG-DL-E-07052022-235642`. The provisions cited by `PASS-003` and `PASS-004` appear on PDF pages 15–17. The `PASS-004` paraphrase now says Regulation 13(a) requires the Schedule E logo on the front of the pack. [Official PDF](https://stg-old.fssai.gov.in/upload/notifications/2022/05/62789a20b54bdGazette_Notification_Ayurveda_Aahara_09_05_2022.pdf#page=15)
