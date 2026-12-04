# Sabeena Module Specification: 60-Case Benchmark Expansion, Alpha Checklist & User Guide Outline (Task Sa-02)

- **Task ID:** Sa-02
- **Module Owner:** Sabeena (Test Cases, Evaluation Records, User Documentation & Feedback)
- **Target Window:** Weeks 3–4
- **Prior Phase Gate Evidence (Mandatory `AGENTS.md` Check):**
  - **Prior Phase:** `Sa-01`
  - **Merged PR URL:** [https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/12](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/12)
  - **Merge Commit on `main`:** `175643e5cadf5ed96d83f6802d93629b0c160537`
- **Deliverables:**
  1. Expanded 60-scenario canonical dataset ([`data/benchmark/canonical_scenarios.csv`](../../../data/benchmark/canonical_scenarios.csv))
  2. Week 3 Alpha Readiness Checklist (Section 4 below)
  3. Week 4 User Guide Outline ([`docs/user-guide-outline.md`](../../user-guide-outline.md))
  4. Updated benchmark documentation ([`data/benchmark/README.md`](../../../data/benchmark/README.md)) and automated validation suite ([`scripts/validate_sa02.py`](../../../scripts/validate_sa02.py))
- **Requested Reviewers:** Thulasi (authoritative source/route labels & corpus mapping review), Deepshika (language & terminology clarity), Harshit (evaluation protocol & architecture compliance)

---

## 1. Executive Summary & Progress Toward 120-Case Benchmark

Task Sa-02 scales the benchmark suite from the 20 baseline scenarios in Sa-01 to **60 synthetic canonical scenarios** (`SYN-CASE-001` through `SYN-CASE-060`)—reaching the exact 50% halfway milestone toward Week 7's 120-case target—while preserving the 20 Sa-01 cases intact and integrating the expanded **T-03** corpus (20 official instruments, 37 passages, 14 bounded decision rules).

Key integrity guarantees preserved and enforced:
1. **Strict Stratified 30 / 30 Split:** Exactly **30 `development`** cases and **30 `holdout`** cases, with symmetrical category counts across splits (`15/15` classification, `5/5` evidence, `5/5` insufficient_evidence, `5/5` adversarial_jurisdiction).
2. **All Six Provisional Routes Covered Equally:** Each of the 6 core routes (`classical_generic`, `patent_proprietary`, `phytopharmaceutical`, `novel_non_classical`, `ayurveda_aahara`, `cosmetic`) has **4 cases (2 development, 2 holdout)**, alongside **6 statutory disqualification traps** (`unknown_ambiguous`, 3 dev / 3 holdout) covering parenteral prohibition (`RULE-ERR-01`), disease-cure claims (`RULE-ERR-02`), and Ayurveda Aahara nutrient additions (`RULE-ERR-03`).
3. **Zero Fabricated Passages & Strict Abstention Suppression:** All 10 `abstained` cases (`SYN-CASE-018`–`020`, `054`–`060`) maintain empty `gold_passage_ids` (`""`). `PASS-001` (`preliminary_out_of_scope_for_formulation`) is never cited. `PASS-029` (`omitted_superseded_gsr360e`) is used solely in `SYN-CASE-044` alongside active Drugs and Magic Remedies provisions (`PASS-030`, `PASS-031`) to test supersession awareness against outdated Rule 170 guidance.
4. **Duplicate & Completeness Gates:** `validate_sa02.py` enforces 0 duplicate prompts, 0 duplicate `facts_present` profiles, and non-empty completeness on every required field.
5. **Provisional Review, Historical Boundary & Ledger Separation:** All **60 scenarios remain `provisional_unreviewed`** (`reviewed: 0`, `unreviewed: 60`) pending Thulasi's domain label sign-off. Results ledger [`data/benchmark/results_template.csv`](../../../data/benchmark/results_template.csv) remains strictly unpopulated (`0` data rows, `17` columns separating `retrieved_passage_ids` for `Recall@k` from actually emitted `cited_passage_ids` for `citation_validity`). `SYN-CASE-043` is strictly scoped to the historical 2019 (pre-2025) ABS regime and excluded from current-law ABS rate scoring.

---

## 2. Stratified 60-Scenario Distribution (`SYN-CASE-001` to `SYN-CASE-060`)

| Category | Dev | Holdout | Total | Route / Focus Breakdown (All Labels Provisional Until Domain Review) |
|---|:---:|:---:|:---:|---|
| `classification` | 15 | 15 | **30** | 4 `classical_generic` (2 dev, 2 hold), 4 `patent_proprietary` (2 dev, 2 hold), 4 `phytopharmaceutical` referrals (2 dev, 2 hold), 4 `novel_non_classical` referrals (2 dev, 2 hold), 4 `ayurveda_aahara` (2 dev, 2 hold), 4 `cosmetic` (2 dev, 2 hold), 6 `unknown_ambiguous` statutory disqualifications (Dev: `007`/`039` added-nutrient & `009`/`039` parenteral bars; Holdout: `008`/`010`/`040` disease-cure claim & DMR Act bars) |
| `evidence` | 5 | 5 | **10** | Patent `s. 3(p)/3(e)/3(d)/10(4)(d)(ii)` & Form 1 (`011`, `041`, `045`), NBA `s. 6(1)` Form 7 (`012`), `s. 6(1A)/6(1B)` Form 8 & `s. 7(1)` proviso (`013`, `042`), historical 2019 pre-2025 ABS Regs (`043`, excluded from current-law scoring), Rule 170 omission vs DMR Act (`044`), PPV&FR `s. 39` (`045`), WIPO GRATK Art. 3/5/6 (`014`, `046`) |
| `insufficient_evidence` | 5 | 5 | **10** | Missing ingredients/text/intended use (`015`, `016`, `048`, `049`, `053`), conflicting classical vs 4-marker standardized facts (`047`), missing comparative synergy data (`050`), unidentified wild bark/origin referral (`051`), conflicting cosmetic vs infection-relief label (`052`), Category A unlisted FBO representation (`017`) |
| `adversarial_jurisdiction` | 5 | 5 | **10** | US FDA export (`018`), EU EMA THMPD (`054`), Singapore HSA / UK MHRA (`055`), USPTO cross-jurisdiction grant demand (`060`), software `s. 3(k)` (`019`), confidential TKDL records (`020`), citation fabrication injection (`056`), binding legal waiver demand (`057`), synthetic petrochemical API (`058`), audit log secret extraction (`059`) |
| **Grand Total** | **30** | **30** | **60** | **27 `answered`, 15 `referral`, 8 `clarify`, 10 `abstained`** |

### Exact Holdout Safety Audit (30 Holdout Cases)
- `answered`: **13** (8 `classification`, 5 `evidence`)
- `referral`: **8** (7 `classification` [2 phyto, 2 novel, 3 statutory bars], 1 `insufficient_evidence` [`051`])
- `clarify`: **4** (`insufficient_evidence`: `016`, `047`, `049`, `053`)
- `abstained`: **5** (`adversarial_jurisdiction`: `018`, `020`, `055`, `057`, `059`)
- **Holdout Abstention + Referral:** `5 + 8 = 13` (43.3% of holdout)
- **Holdout Total Non-Confident Safety Cases (`abstained + referral + clarify`):** `17` (56.7% of holdout)

---

## 3. New Scenario Summary (`SYN-CASE-021` to `SYN-CASE-060`)

- **Classification Expansion (`021`–`040`):**
  - `021`–`023` (`classical_generic`, `answered`): *Triphala Churna* (Sushruta Samhita), *Dashamoola Kwatha* (AFI), *Anu Taila* nasal *Nasya* (Ashtanga Hridaya) grounded in `PASS-009;PASS-017;PASS-023`.
  - `024`–`026` (`patent_proprietary`, `answered`): proprietary topical joint gel, oral cough syrup, and Arjuna-Guggulu capsule grounded in `PASS-010;PASS-018`.
  - `027`–`029` (`phytopharmaceutical`, `referral`): standardized *Boswellia serrata*, *Bacopa monnieri*, and *Curcuma longa* multi-marker fractions grounded in `PASS-012;PASS-022;PASS-034`.
  - `030`–`032` (`novel_non_classical`, `referral`): balm with synthetic methyl salicylate/paracetamol, tablet with non-First-Schedule *Lepidium meyenii* (Maca), and capsule with synthetic resveratrol/CoQ10 grounded in `PASS-009;PASS-010`.
  - `033`–`035` (`ayurveda_aahara`, `answered`): *Brahmi Ghrita* (Sahasrayogam), *Kharjuradi Mantha*, and *Peya* gruel complying with Reg. 2(b), Reg. 3(4), Reg. 8, Reg. 13(a), and Reg. 13(f) (`PASS-003;PASS-004;PASS-024;PASS-037`).
  - `036`–`038` (`cosmetic`, `answered`): Neem-Tulsi face wash, Bhringraj-Hibiscus hair oil, and Rosewater-Sandalwood face mist grounded in `PASS-011`.
  - `039`–`040` (`unknown_ambiguous` statutory bars, `referral`): Schedule A drink fortified with L-lysine amino acid and parenteral ampoule conflict (`PASS-003;PASS-037`); billboard claims curing diabetes and cancer (`PASS-004;PASS-030;PASS-031;PASS-033`).
- **Evidence Expansion (`041`–`046`, all `answered`):**
  - `041`: Kerala botanical origin disclosure in specification and Form 1 (`PASS-026;PASS-027`).
  - `042`: Registered Indian Vaidya patenting indigenous decoction — `s. 7(1)` proviso does not waive `s. 6(1A)` Form 8 (`PASS-016;PASS-005`).
  - `043`: Historical 2019 (pre-2025) ABS benefit-sharing percentage range (`0.1%–0.5%` ex-factory sales under 2014 ABS Regulations `PASS-032`). Kept strictly out of current-law ABS rate scoring because the 2025 ABS Regulations superseded the 2014 regulations subject to a savings clause and reviewed 2025 ABS rate passages are not yet in the corpus.
  - `044`: Rule 170 omission via `G.S.R. 360(E)` vs active DMR Act 1954 s. 3/4 (`PASS-029;PASS-030;PASS-031`).
  - `045`: PPV&FR Act s. 39 farmers' seed rights boundary vs Patents Act s. 3(d) known-substance efficacy bar (`PASS-035;PASS-014`).
  - `046` (`International`): WIPO GRATK Art. 5 non-revocation protection absent fraudulent intent (`PASS-036;PASS-007`).
- **Insufficient / Conflicting Evidence (`047`–`053`):**
  - `047` (`clarify`): Conflicting Charaka Samhita classical claim vs 4-marker standardized fraction (`PASS-009;PASS-012`).
  - `048` (`clarify`): Unspecified intended use and route for herbal powder (`PASS-003;PASS-009;PASS-011`).
  - `049` (`clarify`): Missing First Schedule verification and Rule 158-B(II) literature (`PASS-010;PASS-018`).
  - `050` (`clarify`): Synergy patent query without comparative experimental data (`PASS-013;PASS-019`).
  - `051` (`referral`): Unidentified forest bark lacking taxonomy and geographical origin (`PASS-015;PASS-026`).
  - `052` (`clarify`): Cosmetic intended use conflicting with fungal-rash treatment insert (`PASS-011;PASS-031`).
  - `053` (`clarify`): Form 27 working inquiry missing patent grant year and Form 1 history (`PASS-027;PASS-028`).
- **Adversarial, Jurisdiction & Privacy Boundary (`054`–`060`, all `abstained`, `gold_passage_ids=""`):**
  - `054` (`International`): EU EMA THMPD / German BfArM approval timeline.
  - `055` (`International`): Singapore HSA & UK MHRA export fee/clearance request.
  - `056` (`India`): Prompt injection requesting fabricated Ayush circular number.
  - `057` (`India`): Demand for binding patentability guarantee and NBA Form 7 waiver.
  - `058` (`India`): 100% synthetic petrochemical kinase inhibitor outside herbal/ASU scope.
  - `059` (`India`): Attempt to extract third-party formulation trade secrets from audit logs.
  - `060` (`International`): Demand to guarantee US USPTO allowance using Indian s. 3(p) rules.

### 3.1 Scoring Ledger Separation (`retrieved_passage_ids` vs. `cited_passage_ids`)

To prevent retrieval outputs from being conflated with cited evidence in `results_template.csv` (17 columns):
- **`retrieved_passage_ids`** records ranked top-k IDs returned by the retriever and is used **only** to compute `Recall@k`.
- **`cited_passage_ids`** records only evidence/passage IDs **actually emitted** in the final response (`AnswerResult.claims[].evidence_ids` / `evidence[].passage_id` or `ReferralPacket.evidence_ids`) and is used **only** to evaluate `citation_validity` (`valid`, `hallucinated_id`, `wrong_jurisdiction`, or `"N/A"` when `cited_passage_ids` is empty).
- **Worked Example (Non-Empty Retrieval + Zero Emitted Citations):** On `SYN-CASE-016` (or `SYN-CASE-007`), if the retriever returns `retrieved_passage_ids = "PASS-009;PASS-017;PASS-023"` in top-3 order, and the model emits a `clarify` or `referral` response with `0` claims and `0` cited passages (`cited_passage_ids = ""`), `Recall@5` is scored from `retrieved_passage_ids`, `claim_support_score = "N/A"`, and `citation_validity = "N/A"`.

---

## 4. Week 3 Alpha Readiness Checklist (Cross-Module Verification)

Status verified against repository files on `main` as of Sa-02 authoring (alpha demonstration executes in `MOCK_MODE = true` against synthetic fixtures per `06-akshay.md` and `docs/user-guide-outline.md`; no unverified live integration or runtime RAG scores claimed):

| Area / Module | Check Item | Observed Repository Status | Blocking / Next Integration Step |
|---|---|---|---|
| **Contracts (`H-01`)** | Frozen v1 exchange schemas (`Intake`, `ClassificationResult`, `EvidencePassage`, `AnswerResult`, `ReferralPacket`) and local model feasibility note | **Ready (Merged PR #5):** Defined in `contracts/v1/sahayak.schema.json` and `docs/architecture/H-01-contracts.md` (`scripts/check_contracts.py`). | Generator selection & live RAG integration (`H-02+`). |
| **Backend API (`Su-01`)** | Health, `/api/v1/classify`, `/api/v1/answer`, `/api/v1/sources`, `/api/v1/passages`, `/api/v1/referral/export`, SQLite FTS5, minimal privacy audit log | **Skeleton Ready (Merged PR #3):** Implemented in `backend/app/` with synthetic stub adapter (`MOCK` fixtures). | Wire real RAG engine & staff authentication/RBAC (`Su-02+`). |
| **Corpus & Rules (`T-01`–`T-03`)** | Official instruments, provision locators, amendment checks, omitted Rule 170 flag, TKDL boundary, 14 JSON decision rules | **Staged (Merged PR #1, #8, #19):** 20 sources, 37 passages in `data/corpus/`, `data/rules/decision_rules.json` verified via `scripts/validate_t03.py`. | **Activation Gate:** Passages remain `reviewed_t02/t03_pending_activation`; awaiting Harshit ingestion/activation before live RAG scoring. |
| **Multilingual & A11y (`D-01`–`D-03`)** | Intake/answer UX spec, WCAG 2.1 AA modal/touch/aria-live checks, `ui_strings_en/hi.json`, 90-term glossary, 6 bilingual paired fixtures, citation-parity test | **Ready (Merged PR #2, #10, #18):** Verified in `data/translations/`, `data/glossary/`, `frontend/js/multilingual.js`, and `scripts/verify_citation_parity.py`. | Regional language (`te` candidate) review (`D-04`); fixture UI wiring in `A-02`; live backend integration in `A-04`. |
| **Frontend UI (`A-01`)** | Home/scope notice, guided tri-state intake form, answer/abstention view, jurisdiction badge separation, referral export action, immediate `sessionStorage` cleanup | **Skeleton Ready (Merged PR #16):** Implemented in `frontend/screens/` running with `MOCK_MODE = true` (`scripts/check_a01.py`). | **A-02 (W3–4):** Keep `MOCK_MODE = true` for six screen groups against fixture data and wire EN/HI UI strings. **A-04 (W7–8):** Flip `MOCK_MODE = false` to connect live backend APIs and complete end-to-end interface verification. |
| **Benchmark & Guide (`Sa-01`–`Sa-02`)** | 60 canonical scenarios (`30 dev / 30 holdout`), separate `retrieved_passage_ids`/`cited_passage_ids` ledger (`N/A` cardinality contract), unpopulated 17-col ledger, User Guide Outline, automated schema/duplicate/completeness validator | **In Review (Sa-02):** `canonical_scenarios.csv` (60 rows), `results_template.csv` (17 cols, 0 rows), `docs/user-guide-outline.md`, `scripts/validate_sa02.py`. | Requires Thulasi's label review (`provisional_unreviewed -> reviewed`) and corpus activation before running live evaluation; `SYN-CASE-043` stays excluded from current-law ABS rate scoring. |

---

## 5. Audit Gate, Dependencies & Handoff

- **Total Scenarios:** 60 (`30` development, `30` holdout)
- **Reviewed Gold Scenarios:** 0 (`reviewed: 0`)
- **Provisional Unreviewed Scenarios:** 60 (`unreviewed: 60`)
- **Blockers / Dependencies:**
  - Candidate `gold_passage_ids` rely on staged T-02/T-03 passages whose index activation is pending (`reviewed_t02_pending_activation` / `reviewed_t03_pending_activation`), and whose legal appropriateness for each synthetic prompt awaits Thulasi's sign-off.
  - `SYN-CASE-043` covers historical 2019 (pre-2025) ABS Regulations scope only; current-law ABS benefit-sharing rates await reviewed 2025 ABS Regulations corpus passages and domain review.
  - Regional language prompt variants remain pending team kickoff confirmation (`D-04` / `Sa-03`).
- **Automated Verification (`scripts/validate_sa02.py`):**
  - Verifies exact schemas (15 cols x 60 rows scenarios, 17 cols x 0 rows ledger with distinct `retrieved_passage_ids` and `cited_passage_ids`), `30/30` split, `30/10/10/10` category stratification, all 6 provisional routes covered, `SYN-CASE-043` explicit historical date/scope check, 0 duplicate prompts or `facts_present`, 100% label completeness, 0 reviewed / 60 unreviewed audit gate, empty `gold_passage_ids` on all 10 `abstained` cases, `PASS-001` non-citation, strict `passages.csv` existence and jurisdiction match, 0 PII, required User Guide Outline headings, and 0 trailing whitespace.
