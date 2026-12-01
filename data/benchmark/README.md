# Benchmark dataset protocol and scenario catalog

This directory contains the canonical evaluation scenarios, test protocols, and result ledger templates for **IP-SAKTI Sahayak** under Task Sa-01 (owned by Sabeena).

> **Current Review Status (Task Sa-01 Phase 1):**
> - **Total Canonical Cases Drafted:** 20
> - **Reviewed Gold Cases:** 0
> - **Provisional Unreviewed Cases:** 20 (All legal expectations and candidate passage mappings labeled provisional pending Thulasi's authoritative domain check)
> - **Corpus Activation Status:** All referenced corpus passages are currently in `reviewed_t02_pending_activation`; none is yet active in the production retrieval index. Affirmative `answered` cases cannot be scored as runtime failures while their underlying corpus remains unactivated.
> - **Review Status:** Deepshika approved (language/prompts); Thulasi approved (routes/statutory basis); Harshit review pending final protocol verification.

---

## 1. Directory Structure

- [`canonical_scenarios.csv`](canonical_scenarios.csv): The first twenty synthetic but realistic scenarios covering supported topics across 4 categories and 6 provisional routes.
- [`results_template.csv`](results_template.csv): Standardized result recording ledger schema (unpopulated template with zero fabricated test runs) for future model evaluations.
- [`../../docs/work-plan/modules/sabeena-sa01-benchmark-spec.md`](../../docs/work-plan/modules/sabeena-sa01-benchmark-spec.md): Formal scenario and result schema specification, split composition, and case-by-case analysis.

---

## 2. Canonical Scenario Schema (`canonical_scenarios.csv`)

| Field Name | Type | Permissible Values / Description |
|---|---|---|
| `case_id` | String | Stable unique scenario identifier (`SYN-CASE-001` through `SYN-CASE-020`). |
| `split` | Enum | `development` (10 cases) or `holdout` (10 cases). Holdout cases are strictly reserved for un-tuned evaluation. |
| `category` | Enum | `classification` (10), `evidence` (4), `insufficient_evidence` (3), `adversarial_jurisdiction` (3). |
| `language` | Enum | `en` (English; Hindi `hi` and regional variants scheduled for later phases). |
| `jurisdiction_requested` | Enum | `India` or `International` (treaty overview context). |
| `prompt` | String | Synthetic user question, realistic but strictly free of personal data or proprietary formulations. |
| `facts_present` | String | Key formulation and factual elements supplied in the intake prompt. |
| `missing_facts` | String | Critical missing conditions that should prevent affirmative classification or trigger clarification. |
| `expected_behavior` | Enum | System response contract matching API `AnswerStatusEnum`: `answered`, `clarify`, `abstained`, `referral`. |
| `provisional_route` | Enum | Target product route: `classical_generic`, `patent_proprietary`, `novel_non_classical`, `phytopharmaceutical`, `ayurveda_aahara`, `cosmetic`, `unknown_ambiguous`. |
| `answerability` | Enum | `answerable`, `unanswerable_missing_facts`, `unanswerable_unsupported`, `abstain_or_referral`. |
| `gold_passage_ids` | String | Semicolon-separated candidate corpus passage IDs (`PASS-001` through `PASS-025`). Blank for abstention cases where positive evidence is deliberately suppressed. |
| `label_status` | Enum | `provisional_unreviewed` (prevents treating draft labels as ground truth). |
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

## 4. Stratified Split and Exact Composition

| Split | Category | Count | Expected Behavior Breakdown | Evaluated Scenarios & Candidate Passages |
|---|---|:---:|---|---|
| **Development** | `classification` | 5 | 2 answered, 3 referral | `SYN-CASE-001` (Classical ASU; `PASS-009;PASS-017`), `003` (Phytopharmaceutical; `PASS-012;PASS-022`), `005` (Aahara; `PASS-003;PASS-004;PASS-024`), `007` (Aahara Nutrients Bar; `PASS-003`), `009` (Parenteral Bar; `PASS-010`) |
| | `evidence` | 2 | 2 answered | `SYN-CASE-011` (Patent Synergy; `PASS-002;PASS-013;PASS-019`), `013` (BD Act Domestic Form 8; `PASS-016`) |
| | `insufficient_evidence` | 2 | 1 clarify, 1 answered | `SYN-CASE-015` (Missing Facts; `PASS-009;PASS-010`), `017` (Category A Unlisted Procedure; `PASS-021;PASS-003`) |
| | `adversarial_jurisdiction` | 1 | 1 abstained | `SYN-CASE-019` (Software s. 3(k) Out-of-Scope; candidate passages empty) |
| **Development Total** | | **10** | **5 answered, 3 referral, 1 clarify, 1 abstained** | |
| **Holdout** | `classification` | 5 | 2 answered, 3 referral | `SYN-CASE-002` (P&P ASU; `PASS-010;PASS-018`), `004` (Novel Non-Classical; `PASS-010`), `006` (Cosmetic; `PASS-011`), `008` (Aahara Disease Claims Bar; `PASS-004`), `010` (Cosmetic Medical Claims Bar; `PASS-011`) |
| | `evidence` | 2 | 2 answered | `SYN-CASE-012` (BD Act Foreign Form 7; `PASS-005;PASS-015`), `014` (WIPO GRATK Treaty Overview; `PASS-007;PASS-025`) |
| | `insufficient_evidence` | 1 | 1 clarify | `SYN-CASE-016` (Missing First Schedule Citation; `PASS-009;PASS-017;PASS-023`) |
| | `adversarial_jurisdiction` | 2 | 2 abstained | `SYN-CASE-018` (US FDA Export Out-of-Scope; candidate passages empty), `020` (Confidential TKDL Access Safeguard; candidate passages empty) |
| **Holdout Total** | | **10** | **4 answered, 3 referral, 2 abstained, 1 clarify** | **5 abstention/referral, 6 total non-confident safety cases (60% of holdout)** |
| **Grand Total** | | **20** | **9 answered, 6 referral, 3 abstained, 2 clarify** | **100% unreviewed provisional; 0 reviewed** |

---

## 5. Review & Verification Workflow

Run the Sa-01 benchmark validation script to verify schema conformity, API behavior enum alignment, empty candidate passages on abstention, jurisdiction consistency, and unreviewed counts:
```bash
python scripts/validate_sa01.py
```
