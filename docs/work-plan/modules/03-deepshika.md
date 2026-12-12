# Deepshika: Multilingual experience, terminology, translation quality and accessibility

[Work-plan index](../README.md) · [Master plan](../MASTER_PLAN.md) · [Project README](../../../README.md)

**Owner:** Deepshika

**Schedule:** weeks 1-16 from kickoff

**Capacity:** 10 hours/week; 125 planned hours over 16 weeks, with remaining capacity reserved for review, rework and integration.

**Status:** planned; completion must be supported by linked deliverables and checks.

## Module specification

- **Primary tasks:** design intake and answer flows; own translation resources, language switching, glossary and accessible interaction; implement multilingual rendering and legal-term preservation with Harshit.
- **Supporting tasks:** give Akshay component specifications and reviewed strings; arrange language review within the team; help assess comprehension and translation failures.
- **Inputs needed:** response schema, initial source terminology, supported-topic list and confirmed regional language. Do not assume external bilingual experts are available.
- **Outputs:** user-flow sketches, three-language strings, 80-120 controlled glossary entries, reviewed translation fixtures, citation-parity checks and accessibility findings.
- **Acceptance:** core task can be completed in all three languages; legal names/provision IDs remain stable; no critical change to negation, duty, exception or jurisdiction in release samples; 100% citation-ID parity across translated benchmark variants; keyboard navigation, visible labels and usable mobile layout. Unverified dynamic translation falls back to a localized uncertainty message and cited source, not an invented translation.
- **Dependencies and handoff:** strings and screen specifications begin in week 2; integrate against mocked answers in week 3; English/Hindi by week 8 and regional language by week 10.
- **Effort:** 125 hours: UX 20; glossary/strings 30; multilingual integration 30; meaning review 25; accessibility/usability 20.

## Work boundaries and review

Own UX and language quality, including simple multilingual rendering work. Akshay builds straightforward components from your specifications. Harshit owns evidence correctness; do not translate new legal conclusions independently or permit a translation layer to replace citations.

Thulasi reviews domain terminology; Sabeena tests task completion; Harshit reviews evidence mapping and shared-contract changes.

Harshit has project-wide technical review and integration access. Each member remains accountable for their own deliverables. Routine work proceeds through the designated peer reviewer; access settings must be configured separately by the repository owner.

## Task packages

**Phase entry rule:** Do not create a branch, files, implementation or PR for the next task package until the previous package is complete and its phase PR is merged. Verify and record the merged PR URL and merge commit. Read-only preparation is allowed. An early start requires Harshit's explicit written permission naming this member, next phase, reason and permitted scope; link it in the issue and next PR. The previous phase stays open until merged. For Harshit's own exception, record his decision and obtain Suresh's independent review. Week targets do not override this rule.

| Task | Target | Deliverable |
|---|---|---|
| D-01 | W1-2 | Confirm reviewable languages, user flows and a small translation feasibility sample. |
| D-02 | W3-4 | Deliver English/Hindi strings and accessible source-view specifications. |
| D-03 | W5-8 | Integrate Hindi, preserve legal terms and complete English/Hindi acceptance. |
| D-04 | W9-10 | Complete regional-language core flow and paired-language evidence checks. |
| D-05 | W11-14 | Resolve usability issues, freeze language resources and score multilingual fidelity. |
| D-06 | W15-16 | Run translation regression and verify final language assets. |

## Weekly responsibilities

| Week | Responsibility |
|---|---|
| 1 | User flow and language audit |
| 2 | Glossary v0; translation trial |
| 3 | English/Hindi strings |
| 4 | Source-view UX |
| 5 | Multilingual answer contract |
| 6 | Hindi render integration |
| 7 | Glossary v1; Hindi QA |
| 8 | English/Hindi acceptance |
| 9 | Regional integration |
| 10 | Three-language acceptance |
| 11 | Usability and meaning review |
| 12 | Freeze strings/glossary |
| 13 | Language scoring |
| 14 | Language/UX signoff |
| 15 | Translation regression |
| 16 | Verify language assets |

Weeks 15-16 are reserved for testing, repairs, packaging and submission; do not introduce new features during this buffer.

## Deliverable checklist

- [x] Intake and answer-flow specifications for Akshay ([deepshika-d01-specification.md](deepshika-d01-specification.md))
- [x] Controlled glossary v0 of 30 foundational terms ([controlled_glossary_v0.csv](../../../data/glossary/controlled_glossary_v0.csv); expanding to 80-120 in v1)
- [x] Accessibility checklist, semantic-fidelity and translation feasibility results ([deepshika-d01-specification.md](deepshika-d01-specification.md))
- [x] English and Hindi UI strings dictionary ([ui_strings_en.json](../../../data/translations/ui_strings_en.json), [ui_strings_hi.json](../../../data/translations/ui_strings_hi.json), [README.md](../../../data/translations/README.md))
- [x] Accessible source-view and component specifications for Akshay ([deepshika-d02-specification.md](deepshika-d02-specification.md))
- [x] Automated string parity and statutory preservation verification ([verify_strings.py](../../../scripts/verify_strings.py))
- [x] Controlled glossary v1 of 90 terms across 4 domains ([controlled_glossary_v1.csv](../../../data/glossary/controlled_glossary_v1.csv))
- [x] Reviewed translated answer fixtures, multilingual contract, and citation-parity verification ([paired_answer_fixtures.json](../../../data/translations/paired_answer_fixtures.json), [verify_citation_parity.py](../../../scripts/verify_citation_parity.py), [deepshika-d03-specification.md](deepshika-d03-specification.md))
- [x] Frontend Hindi display and unreviewed dynamic translation fallback module ([frontend/js/multilingual.js](../../../frontend/js/multilingual.js))
- [x] Telugu (`te`) trilingual core UI strings, frontend screen integration (home/scope/intake/answer/referral), keyboard/responsive checks, and paired-language evidence/prompt checks ([ui_strings_te.json](../../../data/translations/ui_strings_te.json), [deepshika-d04-specification.md](deepshika-d04-specification.md), [verify_frontend_a11y.mjs](../../../scripts/verify_frontend_a11y.mjs))
- [x] Release-candidate language freeze, Issue #36 & citation-display repairs, consenting-user walkthrough protocol, and fidelity denominator scoring ([deepshika-d05-specification.md](deepshika-d05-specification.md), [frozen_language_manifest.json](../../../data/translations/frozen_language_manifest.json), [multilingual_fidelity_scores.json](../../../data/translations/multilingual_fidelity_scores.json), [walkthrough_ledger_template.csv](../../../data/translations/walkthrough_ledger_template.csv), [verify_d05_freeze.py](../../../scripts/verify_d05_freeze.py), [test_d05_fixes.mjs](../../../scripts/test_d05_fixes.mjs))
- [x] Final trilingual regression suite across intake, answer, uncertainty, source cards, and referral + post-`T-04` corpus sync (`PASS-019`, `PASS-022`, `PASS-023`, `out_of_scope` badge) and submission freeze `d06-final-language-freeze-v1` ([deepshika-d06-specification.md](deepshika-d06-specification.md), [verify_d06_regression.py](../../../scripts/verify_d06_regression.py), [test_d06_e2e.mjs](../../../scripts/test_d06_e2e.mjs))
- [ ] Relevant master-plan acceptance gates met and actual evidence recorded (30-case `Sa-03` bilingual variants `0/60` and `6–8` external walkthrough sessions `0/6–8` pending external integration PRs #30 / #37).
- [x] Independent peer review completed and all critical findings resolved for merged phases (D-01 merged `95504a35`; D-02 merged `e7e5b8c7bba23f9fd6a6bf9d734a275e3166b3fc`; D-03 merged `cc44e3ec480a1fd4842e0b53144c9fd3061ea0d5`; D-04 merged `54c6457b9b6939687e9959f4e6819f560ef3f878`; D-05 merged `998f0251bea700b26c8725f4d3e5a880535189a1`).
- [ ] Outputs integrated into the shared project; handoff notes and limitations documented (`D-06` Draft PR pending peer review).

## Start here

1. Name available Hindi and regional-language reviewers at kickoff. (Completed in Phase 1: see [deepshika-d01-specification.md](deepshika-d01-specification.md) Section 2; Telugu (`te`) confirmed for D-04 implementation with bilingual team reviewers Thulasi and Harshit).
2. Define reviewed translations for jurisdiction, uncertainty, abstention and referral. (Completed in Phase 1: 30 terms in [controlled_glossary_v0.csv](../../../data/glossary/controlled_glossary_v0.csv); applied to 183 UI strings in Phase 2; expanded to 90 terms in Phase 3 [controlled_glossary_v1.csv](../../../data/glossary/controlled_glossary_v1.csv); extended to 183 Telugu UI strings in Phase 4 [ui_strings_te.json](../../../data/translations/ui_strings_te.json)).
3. Specify how original legal names, section numbers and source IDs remain visible. (Completed in Phase 2: dual-script presentation and statutory preservation rules in [deepshika-d02-specification.md](deepshika-d02-specification.md); 100% citation parity enforced in Phase 3 [deepshika-d03-specification.md](deepshika-d03-specification.md) and across EN/HI/TE answers, prompts, and referral packets in Phase 4 [deepshika-d04-specification.md](deepshika-d04-specification.md)).

## Progress record

Use task IDs in issues and PRs. Replace the placeholder row only when work starts; checked boxes must link to real artifacts or results.

| Task ID | Status | Evidence / issue / PR | Reviewer | Blocker / next action |
|---|---|---|---|---|
| D-01 | Merged | Branch `deepshika/d-01-phase-1`; [PR #2](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/2) (Merged at `95504a35`); [deepshika-d01-specification.md](deepshika-d01-specification.md), [controlled_glossary_v0.csv](../../../data/glossary/controlled_glossary_v0.csv), [verify_glossary.py](../../../scripts/verify_glossary.py) | Harshit (approved), Thulasi (approved), Sabeena (approved) | Merged into main at `95504a35`; phase gate cleared for D-02 |
| D-02 | Merged | Branch `deepshika/d-02-phase-2`; [PR #10](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/10) (Merged at `e7e5b8c7bba23f9fd6a6bf9d734a275e3166b3fc`); Prior merged PR #2 (merge commit `95504a35`); Phase gate exception [Issue #9](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/9); [deepshika-d02-specification.md](deepshika-d02-specification.md), [ui_strings_en.json](../../../data/translations/ui_strings_en.json), [ui_strings_hi.json](../../../data/translations/ui_strings_hi.json), [verify_strings.py](../../../scripts/verify_strings.py) | Harshit (approved), Thulasi (approved), Sabeena (approved) | Merged into main at `e7e5b8c7bba23f9fd6a6bf9d734a275e3166b3fc`; phase gate cleared for D-03 |
| D-03 | Merged | Branch `deepshika/d-03-phase-3`; [PR #18](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/18) (Merged at `cc44e3ec480a1fd4842e0b53144c9fd3061ea0d5`); [Issue #17](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/17); Prior merged PR #10 (`e7e5b8c7bba23f9fd6a6bf9d734a275e3166b3fc`); [deepshika-d03-specification.md](deepshika-d03-specification.md), [controlled_glossary_v1.csv](../../../data/glossary/controlled_glossary_v1.csv), [paired_answer_fixtures.json](../../../data/translations/paired_answer_fixtures.json), [verify_citation_parity.py](../../../scripts/verify_citation_parity.py), [verify_glossary.py](../../../scripts/verify_glossary.py), [multilingual.js](../../../frontend/js/multilingual.js) | Sabeena (approved), Thulasi (approved; Review #6127048706), Harshit (approved at `5f11f15`) | Merged into main at `cc44e3ec480a1fd4842e0b53144c9fd3061ea0d5`; phase gate cleared for D-04 |
| D-04 | Merged | Branch `deepshika/d-04-phase-4`; [PR #27](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/27) (Merged at `54c6457b9b6939687e9959f4e6819f560ef3f878`); Prior merged PR #18 (`cc44e3ec480a1fd4842e0b53144c9fd3061ea0d5`); [deepshika-d04-specification.md](deepshika-d04-specification.md), [ui_strings_te.json](../../../data/translations/ui_strings_te.json), [paired_answer_fixtures.json](../../../data/translations/paired_answer_fixtures.json), [frontend/screens](../../../frontend/screens/home.html), [frontend/js/strings.js](../../../frontend/js/strings.js), [frontend/js/multilingual.js](../../../frontend/js/multilingual.js), [verify_strings.py](../../../scripts/verify_strings.py), [verify_citation_parity.py](../../../scripts/verify_citation_parity.py), [test_d04_guards.py](../../../scripts/test_d04_guards.py), [verify_frontend_a11y.mjs](../../../scripts/verify_frontend_a11y.mjs), [test_answer_screen.mjs](../../../scripts/test_answer_screen.mjs), [test_language_roundtrip.mjs](../../../scripts/test_language_roundtrip.mjs) | Thulasi (approved at `c584e09`), Harshit (approved at `c584e09`), Sabeena (approved at `1908971`) | Merged into `main` at `54c6457b9b6939687e9959f4e6819f560ef3f878` (2026-12-03T15:40:39Z); phase gate cleared for D-05 |
| D-05 | Merged | Branch `deepshika/d-05-phase-5`; [PR #40](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/40) (Merged at `998f0251bea700b26c8725f4d3e5a880535189a1`); Prior merged PR #27 (`54c6457b9b6939687e9959f4e6819f560ef3f878`); [deepshika-d05-specification.md](deepshika-d05-specification.md), [frozen_language_manifest.json](../../../data/translations/frozen_language_manifest.json), [multilingual_fidelity_scores.json](../../../data/translations/multilingual_fidelity_scores.json), [walkthrough_ledger_template.csv](../../../data/translations/walkthrough_ledger_template.csv), [verify_d05_freeze.py](../../../scripts/verify_d05_freeze.py), [test_d05_guards.py](../../../scripts/test_d05_guards.py), [test_d05_fixes.mjs](../../../scripts/test_d05_fixes.mjs) | Thulasi (approved `af24b8e`), Harshit (approved `af24b8e`), Sabeena (approved) | Merged into `main` at `998f0251bea700b26c8725f4d3e5a880535189a1` (2026-12-07T08:06:25Z); phase gate cleared for D-06 |
| D-06 | Draft PR / Pending Peer Review | Branch `deepshika/d-06-phase-6`; Prior merged [PR #40](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/40) (`998f0251bea700b26c8725f4d3e5a880535189a1`); [deepshika-d06-specification.md](deepshika-d06-specification.md), [verify_d06_regression.py](../../../scripts/verify_d06_regression.py), [test_d06_e2e.mjs](../../../scripts/test_d06_e2e.mjs), [paired_answer_fixtures.json](../../../data/translations/paired_answer_fixtures.json), [frozen_language_manifest.json](../../../data/translations/frozen_language_manifest.json), [multilingual_fidelity_scores.json](../../../data/translations/multilingual_fidelity_scores.json), [sources.html](../../../frontend/screens/sources.html), [multilingual.js](../../../frontend/js/multilingual.js), [source-drawer.js](../../../frontend/js/source-drawer.js), [home.html](../../../frontend/screens/home.html), [strings.js](../../../frontend/js/strings.js) | Thulasi (terminology), Sabeena (usability), Harshit (evidence mapping) | Synced `T-04` (`PASS-019`/`022`/`023`, source URLs, treatise range, `out_of_scope` badge), refreshed home corpus notes, verified EN/HI/TE E2E regression & manifest `d06-final-language-freeze-v1`; `0/60` Sa-03 bilingual & `0/6–8` external walkthrough blockers documented |
