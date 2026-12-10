# Task T-05: Claim Review, Legal Conflict Resolution & Release Candidate Manifest Freeze (`t05-rc-v1.0`)

**Owner:** Thulasi (`@Nagathulasi01`)
**Phase:** T-05 (Weeks 9–14 | Review claims and freeze sources)
**Branch:** `thulasi/t-05-phase-5`
**Tracking Issue:** [Issue #49](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/49)
**Prior Merged Phase:** [T-04 PR #33](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/33) (merged into `main` at `c7bb99b3580a252cfa64fc2e30ca9ddc55d71a53` on `2026-12-07T08:06:56Z`)
**Requested Reviewers:** Harshit (`@Harshit-ambati`, technical/pipeline integration), Deepshika (`@deepshikapalepu20`, domain terminology & Telugu/Hindi locator alignment)

---

## 1. Objective & Scope

Task T-05 audits emitted claims and statutory/domain mappings across live system endpoints and frozen benchmark artifacts, resolves statutory provisos, supersessions, and international treaty boundaries, records claim-support findings honestly (disclosing the upstream H-04 dependency), and freezes the reproducible release-candidate corpus manifest `t05-rc-v1.0`.

All work adheres to `AGENTS.md`:
- Frozen H-02 SQLite activated records (`PASS-002`, `PASS-003`, `PASS-004`) remain bit-for-bit preserved and unchanged.
- `data/benchmark/canonical_scenarios.csv` (120 rows) and `data/benchmark/frozen_split_manifest.json` remain unmutated.
- India domestic law and International overview (`REAL-006`) remain strictly isolated.

---

## 2. Amendment, Conflict, Proviso & International Treaty Resolutions

1. **Biological Diversity Act, 2002 (as amended by Act 10 of 2023) — Section 7(1) Proviso (`PASS-040` / `REAL-008`):**
   - Verified verbatim against NBA consolidated PDF [`cleanbdactA5.pdf`](https://nbaindia.nic.in/sites/default/files/2026-11/cleanbdactA5.pdf) (`sha256:ed72d976e3a338a95d80bf380398cd6d0d2d256a0914fb8e4a1906cea5c8f826`, page 14).
   - Added `PASS-040` (`Section 7(1) Proviso`): confirms Section 7 prior intimation to the State Biodiversity Board does not apply to codified traditional knowledge, cultivated medicinal plants and their products, local people and communities (including growers and cultivators), and `vaids, hakims and registered AYUSH practitioners only who have been practising indigenous medicines, including Indian systems of medicine as profession for sustenance and livelihood`.
   - Explicitly bounds `s. 7(1)` to Section 7 commercial-utilisation intimation so `SYN-CASE-042` and `RULE-ABS-01` do **not** waive `Section 6(1)` (`Form 7`), `Section 6(1A)` (`Form 8` domestic registration before patent grant), or `Section 6(1B)` (commercialisation approval).
2. **2025 ABS Regulations Provisos & Special-Resource Limits (`PASS-038` / `REAL-021`):**
   - Updated `PASS-038` (and `RULE-ABS-01`) against NBA Gazette [`GNABSREG_2025.pdf`](https://nbaindia.nic.in/sites/default/files/2026-07/GNABSREG_2025.pdf) (`pp. 16-18`) to include both `Regs 4(4)/5(8)` high-value/conservation/`Section 38` thresholds (`>=5%` upfront payment + `+20%` uplift) AND `Regulation 5(1)` proviso (Section 40 cultivated medicinal plants exempt from Section 7 prior intimation) and `Regulation 5(7)` proviso (mixed cultivated/non-cultivated benefit-sharing exemption strictly limited to products notified by MoEFCC in consultation with NBA and Ministry of Ayush; requires NBA/SBB referral).
3. **2014 vs 2025 ABS Supersession (`REAL-017` / `PASS-032` vs `REAL-021`):**
   - Retained `REAL-017` / `PASS-032` under quarantine (`superseded_quarantined_2014_abs`, `exclude_from_current_law_index`). Historical pre-2025 inquiry `SYN-CASE-043` is flagged `quarantined_superseded_2014_abs_historical_only` and excluded from current-law ABS guidance.
4. **Drugs Rules 1945 Rule 170 Subjudice Quarantine (`REAL-015` / `PASS-029`):**
   - `G.S.R. 360(E)` (2024-07-01) omission was stayed by the Supreme Court on 2024-08-27 (`W.P.(C) 645/2022`). `PASS-029` remains excluded (`omitted_superseded_gsr360e`), while active advertising queries route cleanly to operative **DMR Act 1954** (`REAL-016` / `PASS-030`, `PASS-031`) and **FSSAI Claims Regulations 2018** (`REAL-018` / `PASS-033`, `PASS-004`) (`TOP-13`, `SYN-CASE-044`).
5. **Unverified 2018 CDSCO Phytopharmaceutical Guidance (`REAL-019` / `PASS-034`):**
   - Official CDSCO PDF URL returns HTTP 404; remains excluded from `RULE-CLS-04`, `TOP-04`, and all 10 phytopharmaceutical benchmark scenarios (`SYN-CASE-003`, `027`–`029`, `069`–`072`, `098`, `103`), which rely solely on verified `Rule 2(eb)` (`PASS-012`) and `Schedule Y Appendix I B` (`PASS-022`).
6. **WIPO GRATK Treaty 2024 (`REAL-006` / `PASS-007`, `PASS-025`, `PASS-036`):**
   - Adopted 24 May 2024; entry-into-force ratification threshold pending (`TOP-15`). Strictly bounded to `International` overview queries and excluded from Indian patent/ABS index queries.

---

## 3. Representative Claim Review & 120-Scenario Domain Audit

Deliverables created under [`data/benchmark/reviews/`](../../../data/benchmark/reviews/):
- [`t05_representative_claims_audit.json`](../../../data/benchmark/reviews/t05_representative_claims_audit.json) (`27` live/fixture checks across `POST /api/v1/answer`, `provision_lookup.lookup`, `POST /api/v1/classify`, and `data/translations/paired_answer_fixtures.json` `PAIR-001`–`PAIR-007`):
  - `14` exact supported statutory claims (`PASS-002`, `PASS-003`, `PASS-004`, 6 `/classify` routes, `PAIR-001`, `PAIR-002`).
  - `10` verified abstention/referral/clarify safety responses (`Rule 170`, `Section 3(k)`, unactivated `2025 ABS`, `International` WIPO/US FDA probes, `PASS-007`/`029`/`032`/`034`/`038`/`040`, `PAIR-005` `abstained` with `claims: []` and `evidence: [PASS-011]`, `PAIR-006` `referral` under `international_overview` / `TOP-15` attaching `PASS-007` & `PASS-025` in `evidence[]` & `referral_packet[].evidence_ids[]`, `PAIR-007` `clarify` attaching `PASS-009` in `evidence[]` & `referral_packet[].evidence_ids[]`).
  - `3` constructive open quality findings logged honestly:
    1. `RCA-024` (`PAIR-004`): Claim 3 retains pre-T-04 locator `Paragraph 4.1` / `Guidelines for Examination...` instead of verified `Paragraph 14 (Guiding Principles 2 3 & 6) & Paragraph 15` / `Guidelines for Processing...` (`D-05` alignment needed).
    2. `RCA-023` (`PAIR-003`): Claim 2 cites `PASS-018` (`Rule 158-B(II)` P&P ASU) instead of `PASS-022` (`Schedule Y Appendix I B`) for phytopharmaceutical new drug requirements.
    3. `RCA-020` (`/api/v1/classify` `Su-01` synthetic skeleton): `jurisdiction="International"` with missing classical reference defaults to `Section 3(h)` instead of abstaining/referring (`H-04` wiring fix).
  - `0` fabricated authorities and `0` legal-outcome claims (`legal_outcome_claimed = false`).
- [`t05_domain_evidence_audit.csv`](../../../data/benchmark/reviews/t05_domain_evidence_audit.csv): Reconciles all `120` frozen `SYN-CASE-001..120` rows (`60` development, `60` holdout) against `t05-rc-v1.0` (`103` exact, `10` quarantine-adjusted excluding `PASS-029`/`PASS-034`, `1` proviso addition `SYN-CASE-042` -> `PASS-040`, `5` post-T-04 locator/branch updates including `SYN-CASE-051` nationality branching and `SYN-CASE-011`/`050`/`091`/`107` TK guideline locators, and `1` historical quarantine `SYN-CASE-043`).
- [`t05_claim_support_summary.json`](../../../data/benchmark/reviews/t05_claim_support_summary.json): Structured summary & second-reviewer audit log (`second_reviewer_status = pending_peer_review`).

### Upstream H-04 Dependency Disclosure
Open [Issue #48](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/48) (`[H-04] Development benchmark runner and three-language evidence integration`) has not merged full RAG/classification outputs onto `main`. Accordingly, full 120-case generated model-output claim-support scoring (`>=90%` release gate in `MASTER_PLAN.md` §6) is recorded honestly as **`BLOCKED_PENDING_H04_ISSUE_48`** rather than simulated.

---

## 4. Release Candidate Freeze (`t05-rc-v1.0`)

- Manifest [`corpus_manifest.json`](../../../data/corpus/corpus_manifest.json) frozen at `corpus_version = "t05-rc-v1.0"`, recording `21` sources, `40` passages (`PASS-001..040`), `11` quarantine/bounded records, `16` topics, `120` audited scenarios, preserved H-02 SHA-256 digests (`PASS-002`, `PASS-003`, `PASS-004`), and canonical UTF-8 LF SHA-256 checksums across all 6 core JSON/CSV corpus & rule artifacts.
- Verified compatible with transactional `backend.app.db.corpus_refresh` (`Issue #35` / `PR #38`) dry-run & apply migrations while keeping all `T-05` edits staged (`activated = 0`) pending Harshit's technical activation review.
- **Note for Open Draft PR #47 (`D-06`):** `verify_d06_regression.py` in unmerged PR #47 asserted `len(corpus_rows) == 39`; once `t05-rc-v1.0` lands (`40` passages with `PASS-040`), D-06 should avoid hardcoding `39` passages.
