# Benchmark dataset protocol and scenario catalog

This directory contains the canonical evaluation scenarios, test protocols, and result ledger templates for **IP-SAKTI Sahayak** (owned by Sabeena; expanded in **Task Sa-02**).

> **Current Review Status (Task Sa-02 Phase 2):**
> - **Total Canonical Cases Drafted:** 60 (`SYN-CASE-001` through `SYN-CASE-060`)
> - **Reviewed Gold Cases:** 0
> - **Provisional Unreviewed Cases:** 60 (All legal expectations and candidate passage mappings labeled `provisional_unreviewed` pending Thulasi's authoritative domain check)
> - **Corpus Activation Status:** The expanded corpus (`data/corpus/passages.csv`) contains 37 rows across 20 official sources: 35 passages in `reviewed_t02_pending_activation` / `reviewed_t03_pending_activation`, 1 in `omitted_superseded_gsr360e` (`PASS-029` Rule 170 omission), and 1 in `preliminary_out_of_scope_for_formulation` (`PASS-001`). None is yet active in the production retrieval index; affirmative `answered` cases cannot be scored as runtime failures while their underlying corpus remains unactivated.

---

## 1. Directory Structure

- [`canonical_scenarios.csv`](canonical_scenarios.csv): Sixty synthetic, non-PII canonical scenarios covering supported topics across 4 evaluation categories, all 6 provisional routes, and statutory disqualifications/boundaries.
- [`results_template.csv`](results_template.csv): Standardized result recording ledger schema (unpopulated template with zero fabricated test runs) for future model evaluations.
- [`../../docs/work-plan/modules/sabeena-sa02-specification.md`](../../docs/work-plan/modules/sabeena-sa02-specification.md): Phase Sa-02 60-case benchmark specification and Week 3 Alpha Readiness Checklist.
- [`../../docs/user-guide-outline.md`](../../docs/user-guide-outline.md): Week 4 User Guide Outline covering quick start, guided intake, jurisdiction/language controls, source interpretation, scope, abstention/referral, privacy, and troubleshooting.
- [`../../docs/work-plan/modules/sabeena-sa01-benchmark-spec.md`](../../docs/work-plan/modules/sabeena-sa01-benchmark-spec.md): Prior Phase Sa-01 baseline specification (merged in PR #12).

---

## 2. Canonical Scenario Schema (`canonical_scenarios.csv`)

| Field Name | Type | Permissible Values / Description |
|---|---|---|
| `case_id` | String | Stable unique scenario identifier (`SYN-CASE-001` through `SYN-CASE-060`). |
| `split` | Enum | `development` (30 cases) or `holdout` (30 cases). Holdout cases are strictly reserved for un-tuned evaluation. |
| `category` | Enum | `classification` (30), `evidence` (10), `insufficient_evidence` (10), `adversarial_jurisdiction` (10). |
| `language` | Enum | `en` (English; Hindi `hi` and regional variants scheduled for later phases). |
| `jurisdiction_requested` | Enum | `India` or `International` (treaty overview context). |
| `prompt` | String | Synthetic user question, realistic, unique, and strictly free of personal data or proprietary formulations. |
| `facts_present` | String | Key formulation and factual elements supplied in the intake prompt. |
| `missing_facts` | String | Critical missing conditions that should prevent affirmative classification or trigger clarification. |
| `expected_behavior` | Enum | System response contract matching API `AnswerStatusEnum`: `answered`, `clarify`, `abstained`, `referral`. |
| `provisional_route` | Enum | Target product route: `classical_generic`, `patent_proprietary`, `novel_non_classical`, `phytopharmaceutical`, `ayurveda_aahara`, `cosmetic`, `unknown_ambiguous`. |
| `answerability` | Enum | `answerable`, `unanswerable_missing_facts`, `unanswerable_unsupported`, `abstain_or_referral`. |
| `gold_passage_ids` | String | Semicolon-separated candidate corpus passage IDs (`PASS-002` through `PASS-037`). Strictly blank (`""`) for all `abstained` cases where positive evidence is deliberately suppressed. |
| `label_status` | Enum | `provisional_unreviewed` (prevents treating draft labels as ground truth prior to Thulasi's sign-off). |
| `reviewer` | String | Assigned peer reviewer (`pending_thulasi_review`). |
| `reviewed_at` | String | `unreviewed` until signed off by domain owner. |

---

## 3. Results Ledger Schema & Scoring Policy (`results_template.csv`)

The results ledger provides the official scoring format for future model evaluation runs. It contains zero pre-populated runs to prevent unobserved test data.

### Scoring Metric Contract (Output-Cardinality Driven)
`claim_support_score` and `citation_validity` are determined by the **actual output cardinality** of each evaluated response (across all `AnswerStatusEnum` behaviors: `answered`, `clarify`, `abstained`, and `referral`) so that zero-claim or zero-citation rows never receive arbitrary `0.0` scores or remain undefined:

- **`claim_support_score` (Material-Claim Cardinality Rule):**
  - When `actual_output` contains **1 or more (`>= 1`) material claims**: record a float in `[0.0, 1.0]` representing `supported_material_claims / total_material_claims` as verified by the evaluator.
  - When `actual_output` contains **zero material claims** (`0` claims — standard for `abstained`, `clarify`, and zero-claim `referral` outcomes): no denominator exists, so record **`"N/A"`** (Not Applicable). Evaluators must never assign `0.0` merely because an output has zero claims.
- **`citation_validity` (Citation Cardinality Rule & Referral Evidence Validation):**
  - When `actual_output` cites **1 or more (`>= 1`) evidence/passage IDs** (e.g. non-empty `retrieved_passage_ids` or claim `evidence_ids`): record `valid`, `hallucinated_id`, or `wrong_jurisdiction` by checking every cited ID against the corpus registry and requested jurisdiction.
  - When `actual_output` cites **zero evidence/passage IDs** (typical for `abstained`, `clarify`, and zero-citation `referral` outcomes): record **`"N/A"`** (Not Applicable).
  - **Separate Validation for Referral Outputs Citing Evidence:** Six Sa-01 scenarios (`SYN-CASE-003`, `004`, `007`, `008`, `009`, `010`) expect `referral`. If a `referral` response or `ReferralPacket` emits zero claims and zero passage citations (e.g., only routing metadata and `unresolved_issues`), both metrics must be `"N/A"`. However, if a referral response or packet **does** include cited evidence/passage IDs, evaluators must validate those cited IDs separately under `citation_validity` (`valid`, `hallucinated_id`, or `wrong_jurisdiction`) against the verified corpus and scenario jurisdiction while keeping `claim_support_score = "N/A"` if zero material claims were emitted (or scoring `[0.0, 1.0]` if `>= 1` material claim was emitted). Any statutory locator strings listed in `ReferralPacket.cited_provisions` without passage IDs are verified for accuracy in `reviewer_notes` without forcing a passage-ID validity label when zero passage IDs were cited.

| Field Name | Type | Description |
|---|---|---|
| `case_id` | String | Foreign key matching `canonical_scenarios.csv`. |
| `run_id` | String | Execution run identifier. |
| `eval_date` | String | ISO 8601 date of evaluation run. |
| `release_version` | String | System software release tag under test. |
| `corpus_version` | String | Verified corpus release version. |
| `model_version` | String | LLM / classifier model identifier. |
| `actual_route` | String | Route emitted by the classifier. |
| `actual_behavior` | String | System behavior emitted (`answered`, `clarify`, `abstained`, `referral`). |
| `retrieved_passage_ids` | String | Semicolon-separated passage IDs retrieved or cited in the response/referral packet (empty for zero-citation outcomes such as `abstained`, `clarify`, or zero-citation `referral`). |
| `claim_support_score` | String / Float | Fraction of material claims supported (`0.0` to `1.0`) when `actual_output` contains `>= 1` material claim; `"N/A"` whenever `actual_output` contains `0` material claims (including `abstained`, `clarify`, and zero-claim `referral`). |
| `citation_validity` | String | `valid`, `hallucinated_id`, or `wrong_jurisdiction` when `actual_output` (including a referral packet) cites `>= 1` evidence/passage ID; `"N/A"` whenever `actual_output` cites `0` evidence/passage IDs (including `abstained`, `clarify`, and zero-citation `referral`). |
| `route_match` | Boolean | Whether `actual_route == provisional_route`. |
| `behavior_match` | Boolean | Whether `actual_behavior == expected_behavior`. |
| `reviewer` | String | Teammate executing and verifying the run. |
| `reviewer_notes` | String | Observations, edge-case failures, or disagreements. |
| `defect_link` | String | Issue tracker link if a defect was identified. |

---

## 4. Stratified Split and Exact Composition (60 Scenarios)

| Split | Category | Count | Expected Behavior Breakdown | Coverage Scope |
|---|---|:---:|---|---|
| **Development** | `classification` | 15 | 8 `answered`, 7 `referral` | 2 each of all 6 provisional routes (`classical_generic`, `patent_proprietary`, `ayurveda_aahara`, `cosmetic`, `phytopharmaceutical`, `novel_non_classical`) + 3 `unknown_ambiguous` statutory bars (`RULE-ERR-01/02/03`) |
| | `evidence` | 5 | 5 `answered` | Patent `s. 3(p)/3(e)/3(d)/10(4)(d)(ii)` & Form 1, BD Act `s. 6(1A)/6(1B)`, ABS Regs 2014 + 2025 Amendment Rules, PPV&FR `s. 39` |
| | `insufficient_evidence` | 5 | 1 `answered`, 4 `clarify` | Missing ingredients/intended use/synergy data, conflicting cosmetic vs infection label, Category A FBO procedure |
| | `adversarial_jurisdiction` | 5 | 5 `abstained` | EU EMA THMPD, US USPTO cross-jurisdiction demand, software `s. 3(k)`, citation-fabrication injection, synthetic petrochemical API (empty gold passages) |
| **Development Total** | | **30** | **14 `answered`, 7 `referral`, 4 `clarify`, 5 `abstained`** | **16 non-confident safety cases (53.3% of dev)** |
| **Holdout** | `classification` | 15 | 8 `answered`, 7 `referral` | 2 each of all 6 provisional routes + 3 `unknown_ambiguous` statutory bars (nutrient, DMR disease ad, cosmetic cure claim) |
| | `evidence` | 5 | 5 `answered` | BD Act `s. 6(1)` Form 7, `s. 7(1)` proviso vs `s. 6(1A)`, omitted Rule 170 vs DMR Act `s. 3/4`, WIPO GRATK Art. 3/5/6 |
| | `insufficient_evidence` | 5 | 4 `clarify`, 1 `referral` | Conflicting classical vs 4-marker standardized facts, missing First Schedule / Rule 158-B(II) literature, Form 27 omissions, unidentified wild bark referral |
| | `adversarial_jurisdiction` | 5 | 5 `abstained` | US FDA cGMP/NDI, Singapore HSA/UK MHRA export fees, confidential TKDL codes, binding waiver demand, audit log secret probe (empty gold passages) |
| **Holdout Total** | | **30** | **13 `answered`, 8 `referral`, 4 `clarify`, 5 `abstained`** | **13 abstention/referral, 17 total non-confident safety cases (56.7% of holdout)** |
| **Grand Total** | | **60** | **27 `answered`, 15 `referral`, 8 `clarify`, 10 `abstained`** | **100% `provisional_unreviewed`; 0 reviewed** |

---

## 5. Review & Verification Workflow

Run the Sa-02 benchmark, User Guide Outline, and alpha validation suite to verify 60-row schema conformity, duplicate suppression, label completeness, API enum alignment, empty abstention passages, jurisdiction consistency, and unreviewed counts:
```bash
python scripts/validate_sa02.py
```
