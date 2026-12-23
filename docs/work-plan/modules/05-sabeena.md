# Sabeena: Test cases, evaluation records, user documentation and feedback

[Work-plan index](../README.md) · [Master plan](../MASTER_PLAN.md) · [Project README](../../../README.md)

**Owner:** Sabeena

**Schedule:** weeks 1-16 from kickoff

**Capacity:** 6 hours/week; 75 planned hours over 16 weeks, with remaining capacity reserved for review, rework and integration.

**Status:** planned; completion must be supported by linked deliverables and checks.

## Module specification

- **Primary tasks:** create the synthetic but source-grounded scenarios described in the [benchmark protocol](../../../data/benchmark/README.md); maintain expected-result records; execute repeatable test checklists; record results, defects and user feedback; write the guide and organize report/presentation evidence. The earlier unreviewed fixture CSV was removed, so no validated cases exist yet.
- **Supporting tasks:** coordinate six to eight consenting student/potential-user walkthroughs where feasible, maintain milestone checklist and rehearse the live demo with Akshay. Usability participants do not certify legal correctness.
- **Inputs needed:** test template from Harshit, source-based labels from Thulasi and language fixtures from Deepshika. Sabeena records legal evaluations but does not independently determine legal truth.
- **Outputs:** 120 canonical scenarios, test-run ledger, issue evidence, user guide, feedback summary, report draft and presentation outline.
- **Acceptance:** scenarios contain ID, facts, jurisdiction, expected route, answerability, evidence IDs and rubric; development/holdout labels are frozen separately; each final result records release/model/corpus version and actual output; documentation covers supported scope, limitations, citations, abstention, privacy and referral.
- **Dependencies and handoff:** 20 scenarios by week 2, 60 by week 4, 120 by week 7; guide skeleton by week 4 and usable guide by week 10. Complex automation belongs to Harshit/Suresh.
- **Effort:** 75 hours: scenario organization 20; test execution 20; guide/report/presentation 25; feedback/coordination 10.

## Work boundaries and review

Own organization, manual test execution and reporting. Harshit/Suresh implement complex test automation; Thulasi supplies source-grounded labels. Do not independently certify legal correctness or invent passed results. Keep the module manageable with reusable tables and checklists.

Thulasi checks source-based expected answers; Deepshika checks language labels; Harshit reviews the benchmark protocol; Suresh checks reproducibility.

Harshit has project-wide technical review and integration access. Each member remains accountable for their own deliverables. Routine work proceeds through the designated peer reviewer; access settings must be configured separately by the repository owner.

## Task packages

**Phase entry rule:** Do not create a branch, files, implementation or PR for the next task package until the previous package is complete and its phase PR is merged. Verify and record the merged PR URL and merge commit. Read-only preparation is allowed. An early start requires Harshit's explicit written permission naming this member, next phase, reason and permitted scope; link it in the issue and next PR. The previous phase stays open until merged. For Harshit's own exception, record his decision and obtain Suresh's independent review. Week targets do not override this rule.

| Task | Target | Deliverable |
|---|---|---|
| Sa-01 | W1-2 | Create simple scenario/result templates and collect the first twenty cases. |
| Sa-02 | W3-4 | Organize sixty scenarios and a user-guide outline. |
| Sa-03 | W5-7 | Record safety tests and freeze the 120-case development/holdout split. |
| Sa-04 | W8-10 | Record beta runs and publish a usable guide for the complete core flow. |
| Sa-05 | W11-14 | Coordinate feedback, draft the report and record independently scored evaluation results. |
| Sa-06 | W15-16 | Complete the test ledger and submission inventory; capture submission receipt. |

## Weekly responsibilities

| Week | Responsibility |
|---|---|
| 1 | Test/report templates |
| 2 | First 20 scenarios |
| 3 | Alpha checklist |
| 4 | 60 scenarios; guide outline |
| 5 | Safety-case records |
| 6 | Citation/interface test runs |
| 7 | Freeze 120-case split |
| 8 | Beta results and guide draft |
| 9 | Defect tracking |
| 10 | User guide v1 |
| 11 | Feedback sessions/summary |
| 12 | Report draft/results tables |
| 13 | Record blinded results |
| 14 | Final report/slides |
| 15 | Final test ledger |
| 16 | Submission checklist/receipt |

Weeks 15-16 are reserved for testing, repairs, packaging and submission; do not introduce new features during this buffer.

## Deliverable checklist

- [x] 120 canonical benchmark scenarios and split manifest
- [x] Repeatable test checklists, raw result ledger and defect evidence
- [x] User guide and privacy/referral instructions
- [ ] Feedback summary and presentation/report drafts
- [ ] Final submission checklist and artifact inventory
- [ ] Relevant master-plan acceptance gates met and actual evidence recorded.
- [ ] Independent peer review completed and all critical findings resolved.
- [ ] Outputs integrated into the shared project; handoff notes and limitations documented.

## Start here

1. Use fields for scenario ID, facts, jurisdiction, expected route, answerability and evidence IDs.
2. Prepare a result sheet with release, corpus/model version, output, reviewer and defect link.
3. Request expected evidence from Thulasi rather than guessing legal outcomes.

## Progress record

Use task IDs in issues and PRs. Replace the placeholder row only when work starts; checked boxes must link to real artifacts or results.

| Task ID | Status | Evidence / issue / PR | Reviewer | Blocker / next action |
|---|---|---|---|---|
| Sa-01 | Merged | Branch `sabeena/sa-01-phase-1`; [PR #12](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/12) (merge commit `175643e5cadf5ed96d83f6802d93629b0c160537`); [`data/benchmark/canonical_scenarios.csv`](../../../data/benchmark/canonical_scenarios.csv), [`data/benchmark/results_template.csv`](../../../data/benchmark/results_template.csv), [`sabeena-sa01-benchmark-spec.md`](sabeena-sa01-benchmark-spec.md), [`scripts/validate_sa01.py`](../../../scripts/validate_sa01.py) | Thulasi (sources/routes), Deepshika (language), Harshit (protocol) — all approved | Merged into `main` on 2026-12-01; Sa-02 gate cleared |
| Sa-02 | Merged | Branch `sabeena/sa-02-phase-2`; [Issue #21](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/21); [PR #22](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/22) (merge commit `08101ff4e514ebc8e09d1617793a70a0d474e70c`); [`data/benchmark/canonical_scenarios.csv`](../../../data/benchmark/canonical_scenarios.csv) (60 cases), [`docs/user-guide-outline.md`](../../user-guide-outline.md), [`sabeena-sa02-specification.md`](sabeena-sa02-specification.md), [`scripts/validate_sa02.py`](../../../scripts/validate_sa02.py) | Thulasi (source labels), Deepshika (language labels), Harshit (protocol) — all approved | Merged into `main` on 2026-12-03; Sa-03 gate cleared |
| Sa-03 | Merged | Branch `sabeena/sa-03-phase-3`; [Issue #41](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/41); [PR #42](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/42) (merge commit `fce76823d8537e54ad32a324d574758c68dbeeb0`); [`data/benchmark/canonical_scenarios.csv`](../../../data/benchmark/canonical_scenarios.csv) (120 cases), [`data/benchmark/frozen_split_manifest.json`](../../../data/benchmark/frozen_split_manifest.json), [`data/benchmark/safety_test_matrix.csv`](../../../data/benchmark/safety_test_matrix.csv), [`data/benchmark/PROVENANCE_AND_REVIEW_LOG.md`](../../../data/benchmark/PROVENANCE_AND_REVIEW_LOG.md), [`sabeena-sa03-specification.md`](sabeena-sa03-specification.md), [`scripts/validate_sa03.py`](../../../scripts/validate_sa03.py), [`scripts/test_sa03_guards.py`](../../../scripts/test_sa03_guards.py) | Deepshika (approved `ba140f0`), Harshit (approved `ba140f0`), Thulasi (approved `ba140f0`) | Merged into `main` on 2026-12-07; Sa-04 gate cleared |
| Sa-04 | In review / Draft PR | Branch `sabeena/sa-04-phase-4`; [Issue #44](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/44); [`docs/user-guide.md`](../../user-guide.md), [`data/benchmark/beta_task_checklist.csv`](../../../data/benchmark/beta_task_checklist.csv), [`data/benchmark/beta_defect_log.csv`](../../../data/benchmark/beta_defect_log.csv), [`data/benchmark/multilingual_variant_plan.csv`](../../../data/benchmark/multilingual_variant_plan.csv), [`sabeena-sa04-specification.md`](sabeena-sa04-specification.md), [`scripts/validate_sa04.py`](../../../scripts/validate_sa04.py) | Thulasi (source labels), Deepshika (language variants & guide clarity), Harshit (protocol & beta evidence) | Pending team review and merge into `main` before starting Sa-05 |
