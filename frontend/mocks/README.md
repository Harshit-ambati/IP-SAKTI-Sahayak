# Frontend Mock Fixtures — A-01 (Phase 1 rev1)

**Purpose:** Isolated synthetic fixtures aligned to Suresh's Su-01 backend contracts (PR #3, merged)
and Harshit's H-01 exchange schema (PR #5, merged). These are **not** real API responses or approved legal content.

## Dependency and Integration Status

| Module / Dependency | Owner | Merged PR | Status | Notes |
|---|---|---|---|---|
| Stub classify/answer/source API endpoints | Suresh (Su-01) | **PR #3 ✅** | Merged on main | Endpoints live under `/api/v1/`; frontend uses `MOCK_MODE = true` in A-01 skeleton |
| v1 exchange schema contracts | Harshit (H-01) | **PR #5 ✅** | Merged on main | `contracts/v1/sahayak.schema.json` & `schemas.py` |
| UX specifications & UI strings | Deepshika (D-01, D-02) | **PR #2, PR #10 ✅** | Merged on main | `ui_strings_en.json` & `ui_strings_hi.json` available; full Hindi integration in A-02 |
| Source corpus & intake rules | Thulasi (T-01, T-02) | **PR #1, PR #8 ✅** | Merged on main | 12 documents, 25 passages (activation gate applies) |

In A-01, `MOCK_MODE = true` in `frontend/js/api.js` keeps the frontend decoupled for UI skeleton demonstration and test verification. To switch to the merged Su-01 backend:
1. Start the backend: `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload` (per `backend/README.md`).
2. Serve from the repository root on an allowed CORS origin (`backend/app/config.py` `CORS_ORIGINS`: port `3000` or `5173`, e.g., `python -m http.server 3000`, then open `http://127.0.0.1:3000/frontend/screens/home.html`).
3. Set `MOCK_MODE = false` in `frontend/js/api.js` (`API_BASE_URL` is `http://127.0.0.1:8000`).

## Files and Contract Mapping

| File | Stands in for | Schema / Contract Ref |
|---|---|---|
| `classify.json` | `POST /api/v1/classify` response | `ClassificationResult` (`missing_facts`, `provisional_route: "unknown_ambiguous"`) |
| `answer.json` | `POST /api/v1/answer` response (`jurisdiction: "India"`) | `AnswerResult` (`evidence_status: "partial"`, `claims` with `claim_id`/`claim_text`/`evidence_ids`, jurisdiction `"India"`) |
| `answer-international.json` | `POST /api/v1/answer` response (`jurisdiction: "International"`) | `AnswerResult` (`evidence_status: "partial"`, `provisional_class: null`, jurisdiction `"International"`) |
| `source-list.json` | `GET /api/v1/sources` response | `SourceListResponse` (`{ total: 2, items: [...] }`) |
| `source-detail.json` | `GET /api/v1/sources/{id}` response | `SourceRecord` (`source_id`, `topic`, `authority`, `official_url`, etc.) |

## Data Notice

All fixture content is **visibly synthetic**. Product names, provisions, citations, formulation details,
and any numerical values are invented for UI skeleton testing only. They do not represent any
approved source, real legal provision, actual product, or test result.
