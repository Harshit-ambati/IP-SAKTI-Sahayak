# Thulasi: Authoritative source corpus, formulation categories and decision rules

[Work-plan index](../README.md) · [Master plan](../MASTER_PLAN.md) · [Project README](../../../README.md)

**Owner:** Thulasi

**Schedule:** weeks 1-16 from kickoff

**Capacity:** 10 hours/week; 125 planned hours over 16 weeks, with remaining capacity reserved for review, rework and integration.

**Status:** in progress; T-01, T-02, T-03, T-04, and T-05 merged in main; T-06 final handover submitted for review in draft PR (`t06-handover-v1.0`).

## Module specification

- **Primary tasks:** research public official sources; record provenance and access rights; extract provision locators; build formulation questions, category rules and bounded IP/ABS/TK routing tables.
- **Supporting tasks:** create source-grounded expected answers, verify corpus revisions, review citation support, document unresolved interpretations and international scope boundaries.
- **Inputs needed:** frozen MVP topic list, the existing [corpus documents and passages](../../../data/corpus/README.md), and ingestion feedback; public source portals, not private datasets.
- **Outputs:** reviewed and expanded corpus CSVs, approved provision extracts, version/change log, rule table with question/condition/route/source fields, coverage map and expected-evidence annotations.
- **Acceptance:** at least 25 useful approved documents or a documented smaller corpus covering every supported topic; every source has URL, authority, jurisdiction, publication/effective date and version where available, capture date, checksum status, access/reuse status and reviewer. Missing dates are explicitly unknown, never invented; uncertain legal status excludes an item from definitive guidance. Every decision rule cites a provision; ambiguity produces clarification/referral.
- **Dependencies and handoff:** deliver three records in week 2, 10 approved sources in week 4, around 20 in week 6 and baseline coverage in week 8. One reviewer checks a sample from each batch before activation.
- **Effort:** 125 hours: research 45; metadata/extraction 25; rules 25; evidence annotation 20; freshness/report review 10.

## Work boundaries and review

Own the evidence and rule specification. Harshit implements reasoning and retrieval; Sabeena records evaluations. Treat novel/non-classical and phytopharmaceutical categories as referral routes unless a narrow source-backed answer is approved. Do not equate Ayurveda Aahara with all nutraceuticals.

Harshit reviews provenance integration and activates corpus versions; Deepshika reviews terminology. An independent teammate checks each source batch.

Harshit has project-wide technical review and integration access. Each member remains accountable for their own deliverables. Routine work proceeds through the designated peer reviewer; access settings must be configured separately by the repository owner.

## Task packages

| Task | Target | Deliverable |
|---|---|---|
| T-01 | W1-2 | Define supported topics; deliver three complete source records and draft category rules. |
| T-02 | W3-4 | Deliver ten reviewed sources and classify representative product scenarios. |
| T-03 | W5-6 | Complete bounded IP/ABS/TK rules and approximately twenty useful source records. |
| T-04 | W7-8 | Check benchmark evidence and publish the baseline corpus coverage map. |
| T-05 | W9-14 | Review conflicts, evaluate claim support and sign off source status for release candidate. |
| T-06 | W15-16 | Recheck sources and deliver the versioned corpus and exclusions log. |

## Weekly responsibilities

| Week | Responsibility |
|---|---|
| 1 | Topic/source coverage map |
| 2 | Three sources; draft rules |
| 3 | Category questions; six sources |
| 4 | Ten sources; expected evidence |
| 5 | IP/ABS/TK rule table |
| 6 | About 20 sources; rule review |
| 7 | Check benchmark evidence |
| 8 | Corpus baseline v1 |
| 9 | Conflict/freshness review |
| 10 | Review supported answers |
| 11 | Review legal error cases |
| 12 | Corpus/rules freeze |
| 13 | Evidence scoring |
| 14 | Source-status signoff |
| 15 | Source recheck |
| 16 | Verify corpus handover |

Weeks 15-16 are reserved for testing, repairs, packaging and submission; do not introduce new features during this buffer.

## Deliverable checklist

- [x] Source register and access/reuse metadata ([source_register.csv](../../../data/corpus/source_register.csv), [SOURCE_AUDIT_T01.md](../../../data/corpus/SOURCE_AUDIT_T01.md), [SOURCE_AUDIT_T02.md](../../../data/corpus/SOURCE_AUDIT_T02.md))
- [x] Approved provision excerpts with locators and version manifest ([passages.csv](../../../data/corpus/passages.csv): PASS-002 through PASS-040; H-02 PASS-002..004 active, remaining T-04/T-05 records staged for activation)
- [x] Formulation intake questions and source-backed routing table ([thulasi-t01-specification.md](thulasi-t01-specification.md), [thulasi-t02-intake-rules.md](thulasi-t02-intake-rules.md))
- [x] Topic coverage map, exclusions and supersession/change log ([topic_coverage_map.csv](../../../data/corpus/topic_coverage_map.csv), [quarantine_registry.csv](../../../data/corpus/quarantine_registry.csv), [CHANGELOG.md](../../../data/corpus/CHANGELOG.md), [thulasi-t04-baseline-corpus.md](thulasi-t04-baseline-corpus.md), [thulasi-t05-claim-review-freeze.md](thulasi-t05-claim-review-freeze.md), [T06_SOURCE_FRESHNESS_AND_HANDOVER.md](../../../data/corpus/T06_SOURCE_FRESHNESS_AND_HANDOVER.md), [thulasi-t06-handover.md](thulasi-t06-handover.md))
- [x] Expected evidence annotations & 120-case domain audit ([benchmark_evidence_labels.csv](../../../data/benchmark/reviews/benchmark_evidence_labels.csv), [t05_domain_evidence_audit.csv](../../../data/benchmark/reviews/t05_domain_evidence_audit.csv), [t05_representative_claims_audit.json](../../../data/benchmark/reviews/t05_representative_claims_audit.json))
- [ ] Relevant master-plan acceptance gates met and actual evidence recorded (full 120-case RAG claim-support scoring blocked pending `H-04` Issue #48).
- [ ] Independent peer review completed and all critical findings resolved (T-06 handover pending Harshit & Deepshika review).
- [ ] Outputs integrated into the shared project; handoff notes and limitations documented ([T06_SOURCE_FRESHNESS_AND_HANDOVER.md](../../../data/corpus/T06_SOURCE_FRESHNESS_AND_HANDOVER.md), [t05_claim_support_summary.json](../../../data/benchmark/reviews/t05_claim_support_summary.json)).

## Start here

1. Create one source-record example with authority, URL, jurisdiction, dates, version and locator. (Completed in Phase 1: see [SOURCE_AUDIT_T01.md](../../../data/corpus/SOURCE_AUDIT_T01.md))
2. Identify sources for the first supported question in each selected topic. (Completed in Phase 1: see [thulasi-t01-specification.md](thulasi-t01-specification.md))
3. Mark missing dates, unclear applicability and restricted access explicitly. (Completed in Phase 1 & 2: documented honestly in [source_register.csv](../../../data/corpus/source_register.csv))

## Progress record

Use task IDs in issues and PRs. Replace the placeholder row only when work starts; checked boxes must link to real artifacts or results.

| Task ID | Status | Evidence / issue / PR | Reviewer | Blocker / next action |
|---|---|---|---|---|
| T-01 | Merged | Branch `thulasi/t-01-phase-1`; [PR #1](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/1) (merge commit `1a7cae4`); [thulasi-t01-specification.md](thulasi-t01-specification.md), [SOURCE_AUDIT_T01.md](../../../data/corpus/SOURCE_AUDIT_T01.md) | Harshit (activation), Deepshika (terminology) | Merged into main on 2026-11-21 |
| T-02 | Merged | Branch `thulasi/t-02-phase-2`; [Issue #11](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/11); [PR #8](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/8) (merge commit `e345456`); [thulasi-t02-intake-rules.md](thulasi-t02-intake-rules.md), [SOURCE_AUDIT_T02.md](../../../data/corpus/SOURCE_AUDIT_T02.md), [source_register.csv](../../../data/corpus/source_register.csv), [documents.csv](../../../data/corpus/documents.csv), [passages.csv](../../../data/corpus/passages.csv), [validate_t02.py](../../../scripts/validate_t02.py) | Harshit (activation), Deepshika (terminology) | Merged into main on 2026-11-23 |
| T-03 | Merged | Branch `thulasi/t-03-phase-3`; [Issue #13](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/13); [PR #19](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/19) (merge commit `13a7673`); [thulasi-t03-decision-rules.md](thulasi-t03-decision-rules.md), [decision_rules.json](../../../data/rules/decision_rules.json), [SOURCE_AUDIT_T03.md](../../../data/corpus/SOURCE_AUDIT_T03.md), [validate_t03.py](../../../scripts/validate_t03.py) | Harshit (activation), Deepshika (terminology) | Merged into main; 20 sources, 37 passages, 14 bounded decision rules |
| T-04 | Merged | Branch `thulasi/t-04-phase-4`; [Issue #32](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/32); [PR #33](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/33) (merge commit `c7bb99b`); [thulasi-t04-baseline-corpus.md](thulasi-t04-baseline-corpus.md), [corpus_manifest.json](../../../data/corpus/corpus_manifest.json), [topic_coverage_map.csv](../../../data/corpus/topic_coverage_map.csv), [quarantine_registry.csv](../../../data/corpus/quarantine_registry.csv), [benchmark_evidence_labels.csv](../../../data/benchmark/reviews/benchmark_evidence_labels.csv), [RETRIEVAL_INSTRUCTIONS.md](../../../data/corpus/RETRIEVAL_INSTRUCTIONS.md), [CHANGELOG.md](../../../data/corpus/CHANGELOG.md), [validate_t04.py](../../../scripts/validate_t04.py) | Harshit (activation), Deepshika (terminology) | Merged into main on 2026-12-07; Issue #32 closed; `t04-baseline-v1.1` (21 sources, 39 passages) |
| T-05 | Merged | Branch `thulasi/t-05-phase-5`; [Issue #49](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/49); [PR #50](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/50) (merge commit `e8cd841`); [thulasi-t05-claim-review-freeze.md](thulasi-t05-claim-review-freeze.md), [t05_representative_claims_audit.json](../../../data/benchmark/reviews/t05_representative_claims_audit.json), [t05_domain_evidence_audit.csv](../../../data/benchmark/reviews/t05_domain_evidence_audit.csv), [t05_claim_support_summary.json](../../../data/benchmark/reviews/t05_claim_support_summary.json), [corpus_manifest.json](../../../data/corpus/corpus_manifest.json), [passages.csv](../../../data/corpus/passages.csv), [validate_t05.py](../../../scripts/validate_t05.py), [test_t05_guards.py](../../../scripts/test_t05_guards.py) | Harshit (technical/refresh), Deepshika (terminology/locators) | Merged into main on 2026-12-11; Issue #49 closed; `t05-rc-v1.0` (40 passages, 120-case audit, 10 guard tests) |
| T-06 | In review (draft PR) | Branch `thulasi/t-06-phase-6`; [Issue #51](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/51); [thulasi-t06-handover.md](thulasi-t06-handover.md), [T06_SOURCE_FRESHNESS_AND_HANDOVER.md](../../../data/corpus/T06_SOURCE_FRESHNESS_AND_HANDOVER.md), [source_register.csv](../../../data/corpus/source_register.csv), [corpus_manifest.json](../../../data/corpus/corpus_manifest.json), [RETRIEVAL_INSTRUCTIONS.md](../../../data/corpus/RETRIEVAL_INSTRUCTIONS.md), [CHANGELOG.md](../../../data/corpus/CHANGELOG.md), [validate_t06.py](../../../scripts/validate_t06.py), [test_t06_guards.py](../../../scripts/test_t06_guards.py) | Harshit (activation/handover), Deepshika (terminology) | Submitted for final handover (`t06-handover-v1.0`); 16/16 PDFs HTTP 200 SHA-256 exact match on 2026-12-12, 3/3 HTML portals live/text-unchanged, `REAL-017`/`019` confirmed 404 quarantined; full RAG scoring blocked pending `H-04` (#48) |
