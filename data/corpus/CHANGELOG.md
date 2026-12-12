## t06-handover-v1.1 — source-link repair (13 December 2026)

- Replaced stale operational URLs with verified official locations, including 36 EN/HI/TE fixture URL fields; IDs, claims, translations and review statuses are unchanged.
- Recovered the superseded 2014 ABS text from the official Assam archive (G.S.R. 827, correcting the former GSR 886(E) caption). REAL-019 has a labelled CDSCO discovery link; its exact 2018 guidance remains unavailable.
- Kept REAL-017/REAL-019 and PASS-032/PASS-034 quarantined, preserved the H-02 pinned digests, and refreshed the six-artifact corpus and language manifests. D-05 maintenance version is `d05-rc-language-freeze-v2-source-links`; independent re-review is required.
- Added offline canonical-reference checks and optional live HTTP/PDF-hash verification in `scripts/check_source_links.py`.

# Corpus Version & Change Log

All corpus versions retain strict separation between `India` and `International` sources and prevent unactivated, superseded, or unverified records from entering the live answer index.

---

## `[t06-handover-v1.0]` — 2026-12-12 (Task T-06 Final Freshness Recheck & Handover, Branch `thulasi/t-06-phase-6`)
**Weeks 15–16 Live Link Verification, Quarantine Reconfirmation & Versioned Handover Package**
- **21-Source Live URL & SHA-256 Recheck (`2026-12-12`):**
  - Verified all `16` operative PDF instruments (`REAL-001`–`005`, `008`–`014`, `016`, `018`, `020`, `021`) returned `HTTP 200` with **100% byte-for-byte SHA-256 parity** against `source_register.csv` (zero substantive text changes).
  - Verified all `3` HTML portals (`REAL-006` WIPO GRATK, `REAL-007` CSIR-TKDL overview, `REAL-015` PIB Rule 170 notice) returned `HTTP 200` with zero substantive statutory text change; refreshed `capture_date = 2026-12-12` and dynamic `html_sha256` snapshot digests across `source_register.csv`, `corpus_manifest.json`, and `RETRIEVAL_INSTRUCTIONS.md`.
  - Reconfirmed both broken/quarantined URLs (`2026-12-12`) with explicit differentiated dispositions (`quarantine_registry.csv` & `T06_SOURCE_FRESHNESS_AND_HANDOVER.md`): `REAL-017` (`superseded—replacement available`: archived & excluded, superseded by `REAL-021` / `PASS-038`–`039`) and `REAL-019` (`official copy unavailable—quarantined`: re-checked `cdsco.gov.in` portals on `2026-12-12` without locating the exact 2018 CDSCO PDF; stays quarantined using only `PASS-012` / `PASS-022`). Neither is marked active merely to clear a `404`.
- **No Unreviewed Approvals / H-02 Preserved:** Zero new features added and zero unreviewed passages marked `approved` (H-02 pinned digests `PASS-002`–`004` preserved; remaining reviewed rows staged `activated = 0` pending Harshit's activation workflow).
- **Final Handover Documentation:** Published [`T06_SOURCE_FRESHNESS_AND_HANDOVER.md`](T06_SOURCE_FRESHNESS_AND_HANDOVER.md) and updated `corpus_manifest.json` (`t06-handover-v1.0`, prior merged phase `T-05` PR #50 at `e8cd8411cc19d64a2a016c5cc373cb5aa52ecc57`).

---

## `[t05-rc-v1.0]` — 2026-12-10 (Task T-05 Release-Candidate Freeze, Branch `thulasi/t-05-phase-5`)
**Claim Review, Amendment/Conflict Resolution & Reproducible Release-Candidate Freeze**
- **Standalone BD Act Section 7(1) Proviso (`PASS-040`):** Added verified standalone passage `PASS-040` under `REAL-008` (`cleanbdactA5.pdf` PDF p. 14) resolving the Section 7(1) practitioner exemption boundary (`PROVENANCE_AND_REVIEW_LOG.md`): confines the `s. 7(1)` *vaid/hakim/registered AYUSH practitioner (sustenance and livelihood)* and grower exemption strictly to Section 7 commercial-utilisation prior intimation without waiving `Section 6(1A)` Form 8 / `Section 6(1B)` IPR duties.
- **2025 ABS Provisos (`PASS-038` & `RULE-ABS-01`):** Tightened `PASS-038` (`REAL-021`) and `RULE-ABS-01` to cite **Regulation 5(1)** (`Section 40` notified cultivated medicinal-plant bound) and the **Regulation 5(7)** MoEFCC-notified-product proviso alongside `Regs 4(4)/5(8)` conservation/high-value/Section 38 exceptions and NBA/SBB referral.
- **Conflict, Treaty & Abstention Audit (`TOP-11`–`TOP-16`):** Recorded explicit conflict-resolution & treaty boundaries (Ayush vs. FSSAI vs. CDSCO; operative `DMR Act` / `FSSAI` vs. subjudice stayed `Rule 170` `PASS-029`; superseded 2014 ABS `PASS-032`; non-in-force `WIPO GRATK Treaty` `REAL-006` bounded to `International` overview only; unsupported topics `TOP-16` & HTTP 404 `REAL-019` routed strictly to abstention).
- **Benchmark Claim Support & Disagreement Audit (`data/benchmark/reviews/`):** Logged representative live endpoint/fixture claim checks and full 120-case domain/locator/disagreement audit (`t05_domain_evidence_audit.csv`, `t05_representative_claims_audit.json`, `t05_claim_support_summary.json`), preserving H-02 pinned digests (`PASS-002`–`004`) untouched and disclosing pending `H-04` (#48) full RAG scoring.

---

## `[t04-baseline-v1.1]` — 2026-12-02 (Task T-04 Review Follow-up, Branch `thulasi/t-04-phase-4`)
**URL Audit Remediation, 2025 ABS Replacement (`REAL-021`), Source Checksums & Reproducible Manifest**
- **2014 ABS Supersession & 2025 Replacement:**
  - Quarantined `REAL-017` / `PASS-032` (`superseded_quarantined_2014_abs`) across `documents.csv`, `source_register.csv`, `passages.csv`, and `quarantine_registry.csv` because the 2014 ABS Regulations PDF URL returned HTTP 404 and was expressly superseded on 2025-04-30 by the 2025 Gazette (`CG-TN-E-30042025-262783`, except for prior acts or omissions).
  - Added and reviewed `REAL-021` (*Biological Diversity (Access to Biological Resources and Knowledge Associated thereto and Fair and Equitable Sharing of Benefits) Regulations 2025*, `https://nbaindia.nic.in/sites/default/files/2026-07/GNABSREG_2025.pdf`) and staged `PASS-038` (Regs 4(1)/5(7) commercial utilisation turnover slabs plus Regs 4(4)/5(8) high-value/conservation/Section 38 special upfront >=5% and +20% uplift exceptions with NBA/SBB referral restriction, and Regs 4(2)/5(9) Form A >Rs. 1 crore reporting) and `PASS-039` (Regs 7(3)/8(1)/9 IPR commercialisation slabs) as `reviewed_t04_pending_activation`.
  - Updated `RULE-ABS-01` in `data/rules/decision_rules.json` to cite `REAL-021` (`PASS-038`, `PASS-039`) instead of quarantined `REAL-017` / `PASS-032`.
- **Verified Broken/Timed-Out URL Replacements, Edition/Locator Fixes & Source Checksums:**
  - Replaced all 404/timed-out URLs with verified live official URLs (`HTTP 200`): `REAL-002`/`REAL-009` (CDSCO 2016 compilation PDF), `REAL-007` (CSIR-TKDL overview), `REAL-008` (NBA consolidated `cleanbdactA5.pdf`), `REAL-010` (IP India 2012 TK Guidelines PDF; locators updated to Para 13 & Para 14 GPs 2, 3, 6 / Para 15), `REAL-012` (CDSCO G.S.R. 918(E) Gazette PDF; locator `Schedule Y Appendix I B`), `REAL-013` (IP India Patents Act PDF; locator `Section 10(4)(d)(ii)(D)`), `REAL-014` (IP India Patents Amendment Rules 2024 PDF; corrected to `G.S.R. 211(E)` dated 2024-03-15, Form 1 Para 12(iii) & r. 131(2) Form 27), `REAL-015` (PIB release `PRID=2148433` documenting G.S.R. 360(E) omission & 2024-08-27 SC stay; kept quarantined out of active index pending further verification of its subjudice status), `REAL-016` (India Code DMR Act 1954 PDF), `REAL-018` (FSSAI 2018 Claims Gazette PDF; locator `Regulation 4(1), Regulation 4(13) & Regulation 10(1)`), and `REAL-020` (PPV&FRA Gazette PDF; `Section 39(1)(iv)`).
  - Quarantined `REAL-019` / `PASS-034` (`unverified_source_url_404`) and removed them from `RULE-CLS-04` and `SYN-CASE-003` active/candidate citations because the 2018 CDSCO guidance URL returned HTTP 404 and remains unverified.
  - Recorded byte-for-byte SHA-256 checksums for all 16 verified official PDFs and 3 verified official HTML snapshots in `source_register.csv`, `RETRIEVAL_INSTRUCTIONS.md`, and `corpus_manifest.json`.
  - Standardized CSV/JSON artifacts to canonical UTF-8 LF (`\n`) via `.gitattributes` and normalized hashing in `scripts/validate_t04.py`; updated `Sa-01` validation in `scripts/validate_t04.py` to select `SYN-CASE-001`–`020` by ID for merge-order independence with `Sa-02`.

---

## `[t04-baseline-v1]` — 2026-12-02 (Task T-04, Branch `thulasi/t-04-phase-4`)
**Baseline Corpus Coverage Map, Quarantine Registry, Benchmark Evidence Labels & Manifest**
- **Published Machine-Readable Artifacts:**
  - Added [`data/corpus/topic_coverage_map.csv`](topic_coverage_map.csv) mapping 16 operational and boundary topics (`TOP-01`–`TOP-16`) across India and International jurisdictions.
  - Added [`data/corpus/quarantine_registry.csv`](quarantine_registry.csv) formally quarantining or bounding superseded (`REAL-015` / `PASS-029`), historical pre-2025 ambiguous (`REAL-017` / `PASS-032`), non-domestic/unratified (`REAL-006`), non-confidential/undated portal (`REAL-007`), out-of-scope (`PASS-001`), and URL-timeout-flagged (`REAL-013` / `PASS-026`) records.
  - Added [`data/benchmark/reviews/benchmark_evidence_labels.csv`](../benchmark/reviews/benchmark_evidence_labels.csv) labeling expected `source_id`s and provision locators for all 20 merged `Sa-01` scenarios (`SYN-CASE-001`–`020`) without inventing legal outcomes or modifying `data/benchmark/canonical_scenarios.csv` (preserving clean merge for `Sa-02` PR #22).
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
