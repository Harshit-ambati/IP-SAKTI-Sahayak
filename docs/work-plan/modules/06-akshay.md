# Akshay: Frontend screens, source display, interface checks and demonstration

[Work-plan index](../README.md) · [Master plan](../MASTER_PLAN.md) · [Project README](../../../README.md)

**Owner:** Akshay

**Schedule:** weeks 1-16 from kickoff

**Capacity:** 6 hours/week; 75 planned hours over 16 weeks, with remaining capacity reserved for review, rework and integration.

**Status:** planned; completion must be supported by linked deliverables and checks.

## Module specification

- **Primary tasks:** implement home/scope notice, intake form, answer view, jurisdiction/language controls, source cards and referral-download screen from approved specifications.
- **Supporting tasks:** add loading/error/empty/abstention states, responsive styles, basic interface checks, screenshots and demo setup.
- **Inputs needed:** Deepshika's layouts/strings and Suresh's response fixtures. Harshit owns evidence logic; Suresh owns authentication.
- **Outputs:** six simple screen/component groups, source-link behavior, API-connected interface, UI checklist and demonstration assets.
- **Acceptance:** the complete flow works with mock data by week 4 and real data by week 8; citations open the correct source/excerpt; jurisdiction and language persist correctly; unsupported/error states remain understandable; no backend rules or secrets are embedded in the interface.
- **Dependencies and handoff:** start with fixture JSON in week 2; finish core components by week 6 and end-to-end UI by week 8, leaving later capacity for testing and demo work.
- **Effort:** 75 hours: screen/components 35; API wiring 15; interface checks 15; demo assets 10.

## Work boundaries and review

Own straightforward component implementation and demo operation. Deepshika owns UX and translation quality; Suresh owns authentication and backend rules; Harshit owns citations and evidence logic. Render API states rather than deciding legal outcomes in the browser.

Deepshika reviews UX, language use and accessibility; Suresh reviews API integration; Harshit reviews citation/jurisdiction behavior.

Harshit has project-wide technical review and integration access. Each member remains accountable for their own deliverables. Routine work proceeds through the designated peer reviewer; access settings must be configured separately by the repository owner.

## Task packages

**Phase entry rule:** Do not create a branch, files, implementation or PR for the next task package until the previous package is complete and its phase PR is merged. Verify and record the merged PR URL and merge commit. Read-only preparation is allowed. An early start requires Harshit's explicit written permission naming this member, next phase, reason and permitted scope; link it in the issue and next PR. The previous phase stays open until merged. For Harshit's own exception, record his decision and obtain Suresh's independent review. Week targets do not override this rule.

| Task | Target | Deliverable |
|---|---|---|
| A-01 | W1-2 | Build the screen skeleton and mock intake/answer flow. |
| A-02 | W3-4 | Complete the six simple screen/component groups against fixture data. |
| A-03 | W5-6 | Complete source/referral screens and core UI states. |
| A-04 | W7-8 | Connect the real APIs and complete an end-to-end interface check. |
| A-05 | W9-14 | Fix responsive/accessibility issues and prepare screenshots and rehearsed demonstration. |
| A-06 | W15-16 | Smoke-test the UI and deliver the live-demo and backup assets. |

## Weekly responsibilities

| Week | Responsibility |
|---|---|
| 1 | Screen skeleton |
| 2 | Mock intake/answer |
| 3 | Intake validation/states |
| 4 | Six component groups |
| 5 | Source/referral views |
| 6 | Finish core screens |
| 7 | API wiring and error states |
| 8 | End-to-end UI acceptance |
| 9 | Responsive/keyboard fixes |
| 10 | Full-flow UI regression |
| 11 | UI feedback repairs |
| 12 | Screenshots/demo draft |
| 13 | Browser/accessibility checks |
| 14 | Demo rehearsal/backup |
| 15 | Demo/UI smoke tests |
| 16 | Live demo/video handover |

Weeks 15-16 are reserved for testing, repairs, packaging and submission; do not introduce new features during this buffer.

## Deliverable checklist

- [ ] Home/scope notice and guided intake
- [ ] Answer view with visible jurisdiction and language controls
- [ ] Source cards/excerpt view and referral-download screen
- [ ] Loading/error/empty/abstention states and responsive styling
- [ ] UI checklist, screenshots and demo script/backup assets
- [ ] Relevant master-plan acceptance gates met and actual evidence recorded.
- [ ] Independent peer review completed and all critical findings resolved.
- [ ] Outputs integrated into the shared project; handoff notes and limitations documented.

## Start here

1. Request fixture JSON from Suresh and screen/strings specifications from Deepshika.
2. Build loading, validation, no-evidence and network-failure states early.
3. Ensure each source card opens the actual cited source and displays the provision locator.

## Progress record

Use task IDs in issues and PRs. Replace the placeholder row only when work starts; checked boxes must link to real artifacts or results.

| Task ID | Status | Evidence / issue / PR | Reviewer | Blocker / next action |
|---|---|---|---|---|
| A-01 | Merged | PR #16 (`https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/16`), merge commit `3d0ef99d7f8ce17a3766a838b5d2144313329e14` | Deepshika (UX), Suresh (API), Harshit (citation behavior) | Merged into `main` on 2026-12-01. |
| A-02 | Merged | PR #20 (`https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/20`), merge commit `90e21b833cc6ae9729194c7defd1351a44fc3b33` | Deepshika (UX), Suresh (API), Harshit (citation behavior) | Merged into `main` on 2026-12-02. |
| A-03 | Merged | PR #23 (`https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/23`), merge commit `e9f169554657c6170dcea17894960aad6bee46be` | Deepshika (UX), Suresh (API), Harshit (citation behavior) | Merged into `main` on 2026-12-02. |
| A-04 | In progress (PR open — draft) | Branch `akshay-a04-phase4`; prior merged A-03 PR #23 (`e9f169554657c6170dcea17894960aad6bee46be`) | Deepshika (UX), Suresh (API), Harshit (citation behavior) | Connected real `/api/v1/*` APIs (`MOCK_MODE=false` default with `?mock=1` fallback), wired `home.html` health probe and H-02 `POST /api/v1/provisions/lookup` in `sources.html`, and completed end-to-end interface check. |


### A-04 integration repair (8 December 2026)

PR #30 incorporates main at `5a1e49a8c4380f3d6d71f8baffd605d1280db678` (merged PR #43 CI fixture correction). Shared-screen conflicts retain the merged EN/HI/TE navigation, unreviewed-response suppression, source drawer labels and short-lived referral handoff, alongside A-04 live API calls and provision-lookup race guards. Explicit `?mock=0` / `?mock=1` travels with internal navigation even when browser storage is unavailable.

Observed verification: backend pytest 81 passed; A-01–A-04 checks, 135 citation checks, D-04/D-05 guards, frozen language assets, corpus and Sa-03 validators passed. Browser smoke against an isolated temporary SQLite database verified live intake/classification, no-approved-evidence abstention, Hindi English-fallback disclosure, referral packet generation and Telugu live health display without console errors. This is a focused integration smoke test; mobile/device, screen-reader and external-user acceptance remain separate. PR #30 stays draft pending independent re-review; A-05 has not been started. International live referral export remains gated until PR #29 merges.
