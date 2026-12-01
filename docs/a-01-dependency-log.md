# A-01 Dependency Log — rev1

**Task:** A-01 — Screen skeleton and mock intake/answer flow
**Owner:** Akshay
**Branch:** `akshay-a01-phase1`
**Last updated:** 2026-11-30 (rev1 — Suresh PR #16 review fixes)

## Dependency status (current — post-rebase on main)

| Dependency | Expected from | Merged PR | Status | Frontend action |
|---|---|---|---|---|
| Stub `classify`/`answer`/`source`/`referral/export` API endpoints | Suresh (Su-01) | **PR #3 ✅ merged** | Delivered | `MOCK_MODE=true`; paths updated to `/api/v1/*`; referral changed to `POST /api/v1/referral/export` |
| v1 contract schema | Harshit (H-01) | **PR #5 ✅ merged** | Delivered | Mocks, api.js and HTML aligned to `contracts/v1/sahayak.schema.json` and `schemas.py` |
| UX flow specification | Deepshika (D-01) | **PR #2 ✅ merged** | Delivered | `docs/work-plan/modules/deepshika-d01-specification.md` read; intake form restructured |
| English/Hindi string table | Deepshika (D-02) | **PR #10 ✅ merged** | Delivered | `data/translations/ui_strings_en.json` consulted; route labels and status labels aligned. Full Hindi string integration deferred to A-02. |
| Regional language | Kickoff decision | N/A | **Not confirmed** | Option disabled in all selectors |

## Schema alignment fixes applied in rev1

| Finding (Suresh review) | Fix applied |
|---|---|
| Missing `/api/v1` prefix on all paths | All paths in `api.js` updated: `/api/v1/classify`, `/api/v1/answer`, `/api/v1/sources`, `/api/v1/passages`, `/api/v1/referral/export` |
| `GET /referral/{session_id}` → `POST /api/v1/referral/export` with Intake body | `exportReferral(intakePayload)` now uses POST; `answer.html` and `intake.html` updated |
| Jurisdiction casing `"india"` → `"India"` | All radio values, badge logic, sessionStorage, mock fixtures updated to `"India"` / `"International"` |
| Route enum `aahara` → `ayurveda_aahara` | `classMap` in `answer.html` corrected; labels from `ui_strings_en.json` |
| `status: "clarify"` / `clarifying_questions` → `missing_facts` + `provisional_route` | Mock `classify.json` restructured to `ClassificationResult` schema |
| `support_status` per-claim → `evidence_status` top-level on `AnswerResult` | `answer.html` reads `data.evidence_status`; mock `answer.json` updated |
| `{ sources: [...] }` → `{ total, items }` (SourceListResponse) | Mock `source-list.json` and `api.js` updated |
| Navigation state loss — double `answer()` call, context discarded | `intake.html` stores full context in `sessionStorage("sakti_answer_ctx")`; `answer.html` reads it and makes exactly one `answer()` call |
| Trailing whitespace `sakti.css:3` | Stripped; `git diff --check` clean |
| `<h2 id="scope-heading">` missing `tabindex="-1"` | Added in `home.html` |
| `aria-describedby` references missing `id="desc-hint"` | `id="desc-hint"` added to hint `<p>` in `intake.html` |
| Outdated status claims (Su-01/D-01/D-02/H-01 described as undelivered) | All status text updated; home.html status card, dependency log, module progress record corrected |

## Privacy & Classification Fact Handling (A-01 rev2 — Harshit review fixes)

1. **Explicit classification facts & live classification gate:**
   - `intake.html` collects `intended_use` (defaulting to `unspecified`) and explicit tri-state controls (`Unknown / Not specified`, `Yes`, `No`) for `external_application_only`, `claims_disease_treatment`, `claims_disease_cure`, `has_novel_ingredient`, `standardized_fraction`, and `is_proprietary_branded`.
   - Unanswered facts are omitted from `Intake` so clarification/abstention is never suppressed, and `external_application_only` is never inferred from `intended_use === "cosmetic"`.
   - **Live classification gate:** Because `backend/app/models/schemas.py` (`Intake`) currently defaults omitted boolean fields to `False`, `intake.html` gates live `POST /api/v1/classify` calls whenever `getUnresolvedClassificationFacts()` detects any unresolved/`unknown`/`unspecified` fact (`!isMockMode() && unresolvedFacts.length > 0`), surfacing `unknown_ambiguous` + `missing_facts` and hiding `#btn-proceed-answer` until all facts are explicitly answered or the backend API preserves `Optional[bool]` / `unknown`.
2. **Short-lived navigation handoff & immediate cleanup:**
   - `sakti_answer_ctx` is written to `sessionStorage` only at the moment of navigating from `intake.html` to `answer.html`.
   - `answer.html` reads `sakti_answer_ctx` into memory and calls `sessionStorage.removeItem("sakti_answer_ctx")` immediately in a `finally` block (plus on `pagehide` and on `intake.html` load/edit). No formulation data is retained in browser storage.

## Remaining items / handoff

1. **A-02:** Wire real endpoints (flip `MOCK_MODE = false`, confirm `API_BASE_URL`).
2. **A-02:** Integrate Hindi strings from `data/translations/ui_strings_hi.json` (D-02 merged).
3. **A-02:** Build proper clarifying-question step driven by `missing_facts[]` from `ClassificationResult`.
4. Regional language option: enable once confirmed at kickoff.
