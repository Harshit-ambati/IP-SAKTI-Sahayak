# IP-SAKTI Sahayak - Backend Service & Data Skeleton

**Module Owner:** Suresh  
**Phase / Task:** Su-01 (Weeks 1–2: API and Data Skeleton)  
**Status:** Implemented & Verified against Phase 1 Gate Requirements  
**Requested Reviewers:**  
- Harshit (Technical lead / Architecture, response contracts & security)  
- Akshay (Frontend module owner / Client compatibility & fixture integration)  

---

## 1. Overview & Architectural Stack

In accordance with [MASTER_PLAN.md](../../docs/work-plan/MASTER_PLAN.md) (Section 5) and [04-suresh.md](../../docs/work-plan/modules/04-suresh.md), Task **Su-01** provides the initial backend API and database skeleton:
- **Web Framework:** [FastAPI](https://fastapi.tiangolo.com/) (0.128.0) with [Uvicorn](https://www.uvicorn.org/) ASGI server.
- **Data Validation & Contracts:** [Pydantic v2](https://docs.pydantic.dev/) (2.13.4) enforcing strict schema validation and error responses (HTTP 422).
- **Database & Retrieval Storage:** [SQLite with FTS5](https://www.sqlite.org/fts5.html) virtual table support for exact-term and keyword indexing.
- **Privacy Architecture:** Zero-knowledge audit logging enforcing that user formulation secrets, ingredient lists, or raw query text are never persisted in routine logs or databases.
- **Synthetic Test Fixtures:** Dedicated, visibly marked synthetic mock datasets (`backend/fixtures/synthetic_fixtures.json`) providing mock endpoints for Akshay's UI flow before real RAG engine integration in Su-02.

---

## 2. Directory Structure

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application definition and lifecycle
│   ├── config.py               # Environment configuration and privacy defaults
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py       # GET /health, GET /api/v1/health
│   │       ├── classify.py     # POST /api/v1/classify (provisional route evaluation)
│   │       ├── answer.py       # POST /api/v1/answer (evidence-constrained mock responses)
│   │       ├── sources.py      # GET /api/v1/sources, GET /api/v1/passages
│   │       └── referral.py     # POST /api/v1/referral/export (downloadable referral packet)
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py         # SQLite connection pool & FTS5 health checker
│   │   ├── schema.sql          # DDL tables: sources, passages, passages_fts, audit_events
│   │   └── init_db.py          # Database setup and fixture loader script
│   └── models/
│       ├── __init__.py
│       └── schemas.py          # Frozen Master Plan schemas (Intake, ClassificationResult, etc.)
├── fixtures/
│   └── synthetic_fixtures.json # Visibly synthetic mock dataset for testing
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Isolated SQLite test database fixture
│   ├── test_health.py          # Health check endpoint tests
│   ├── test_classify.py        # Input validation & 6 provisional routes tests
│   ├── test_answer.py          # Mock answer synthesis & privacy audit tests
│   ├── test_sources.py         # Source and passage lookup tests
│   ├── test_referral.py        # Referral packet export tests
│   └── test_db.py              # SQLite schema, FTS5 search & privacy tests
├── requirements.txt            # Python dependencies
└── README.md                   # This documentation
```

---

## 3. Installation & Run Commands

### 3.1 Prerequisites
- Python 3.10+ (Tested on Python 3.14.2)
- Pip

### 3.2 Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 3.3 Initialize the Local Database
Initializes the SQLite schema (`backend/data/ipsakti_dev.db`), compiles FTS5 triggers, and loads baseline synthetic test fixtures:
```powershell
# Windows PowerShell
python backend/app/db/init_db.py

# Linux / macOS
python backend/app/db/init_db.py
```

### 3.4 Run the Backend Development Server
```powershell
# Windows PowerShell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# Or from inside backend directory:
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Interactive OpenAPI documentation will be available at:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### 3.5 Execute Automated Test Suite
Run the 24 automated unit and integration tests:
```powershell
# Windows PowerShell
python -m pytest backend/tests -v

# Linux / macOS
pytest backend/tests -v
```

---

## 4. Endpoint Specifications & Contracts

### 4.1 Health Check: `GET /health` and `GET /api/v1/health`
Checks backend liveness and SQLite FTS5 database readiness.
```json
{
  "status": "healthy",
  "service": "IP-SAKTI Sahayak API",
  "version": "0.1.0-su01",
  "database": "connected",
  "fts5_supported": true,
  "timestamp": "2026-11-15T02:18:27Z"
}
```

### 4.2 Intake Classification: `POST /api/v1/classify`
Validates input fields (`formulation_title`, `ingredients`, `intended_use`, etc.) and returns an explicit provisional route. Contradictory inputs (e.g. cosmetics claiming disease cure) safely return `unknown_ambiguous` with clarifying questions.

**Sample Request:**
```json
{
  "formulation_title": "Synthetic Triphala Churna Sample",
  "ingredients": ["Terminalia chebula", "Terminalia bellirica", "Phyllanthus emblica"],
  "classical_text_reference": "Charaka Samhita",
  "processing_method": "Churna",
  "intended_use": "medicinal",
  "claims_disease_treatment": true,
  "claims_disease_cure": false,
  "has_novel_ingredient": false,
  "standardized_fraction": false,
  "external_application_only": false,
  "jurisdiction": "India",
  "language": "en"
}
```

**Sample Response:**
```json
{
  "provisional_route": "classical_generic",
  "confidence_label": "synthetic_mock_rule_match",
  "governing_provisions": [
    "Drugs and Cosmetics Act 1940, Section 3(a)",
    "First Schedule Authoritative Books"
  ],
  "missing_facts": [],
  "referral_required": false,
  "disclaimer": "Provisional classification only; does not constitute legal or regulatory approval.",
  "is_synthetic_fixture": true
}
```

### 4.3 Cited Answer: `POST /api/v1/answer`
Validates legal query and jurisdiction. Returns structured answer with explicit evidence IDs, cited provisions, assumptions, limitations, and synthetic status flags.

**Sample Request:**
```json
{
  "query": "Is a classical Triphala formulation patentable in India?",
  "jurisdiction": "India",
  "language": "en"
}
```

**Sample Response:**
```json
{
  "status": "answered",
  "jurisdiction": "India",
  "language": "en",
  "provisional_class": null,
  "answer_text": "[SYNTHETIC MOCK ANSWER - INDIA PATENTS] Under Indian patent law, classical Ayurvedic formulations and known herbal combinations are generally excluded from patentability. Specifically, Section 3(p) of the Patents Act, 1970 excludes inventions which in effect are traditional knowledge...",
  "assumptions": [
    "Formulation ingredients are known in classical Ayurvedic pharmacopoeia.",
    "No synergistic efficacy data demonstrating unexpected therapeutic effect was provided."
  ],
  "claims": [
    {
      "claim_id": "SYNTH-CLAIM-PAT-01",
      "claim_text": "Traditional knowledge and aggregations of known traditional components are non-patentable subject matter.",
      "evidence_ids": ["SYNTH-PASS-001"]
    }
  ],
  "cited_provisions": [
    "The Patents Act 1970, Section 3(p)",
    "The Patents Act 1970, Section 3(e)",
    "Drugs and Cosmetics Act 1940, Section 3(a)"
  ],
  "limitations": [
    "Informational guidance only; not formal legal advice, patent certification, or regulatory clearance.",
    "This response is derived from synthetic Phase 1 fixtures for skeleton testing."
  ],
  "evidence_status": "supported",
  "corpus_version": "v0.1-synthetic-su01",
  "model_version": "mock-stub-v1",
  "is_synthetic_fixture": true
}
```

### 4.4 Source & Passage Lookup: `GET /api/v1/sources/{source_id}` & `GET /api/v1/passages/{passage_id}`
Allows frontend cards and citation popups to resolve exact source documents and statutory locators. Unknown IDs return HTTP 404 with clean descriptive errors.

### 4.5 Referral Packet Export: `POST /api/v1/referral/export`
Generates a user-controlled referral packet conforming to [`contracts/v1/sahayak.schema.json`](../contracts/v1/sahayak.schema.json) (`#/$defs/ReferralPacket`) for export to professional counsel, plus plain-text summaries via `POST /api/v1/referral/export/text`. No automated third-party messages are transmitted.

### 4.6 H-02 local provision lookup

From the repository root, stage the corpus in a fresh temporary database and run:

```powershell
$env:IPSAKTI_DB_PATH = Join-Path ([IO.Path]::GetTempPath()) ("sahayak-h02-" + [guid]::NewGuid() + ".db")
python -B -m backend.app.db.init_db
python -B -m backend.app.provision_lookup --db $env:IPSAKTI_DB_PATH --jurisdiction India PASS-002
```

The lookup uses the backend's existing SQLite FTS5 index, with one indexed row per passage. It accepts a passage ID, a provision locator, or a literal phrase in an indexed title, locator or paraphrase. Choose `India` or `international_overview`. It opens the database read-only and returns an H-01 answer object. A single eligible match returns the reviewed paraphrase, passage ID, official URL and locator. Multiple matches ask for a passage ID. No matches return `abstained` with empty claims and evidence. Use a precise provision lookup rather than a product eligibility question.

Both the source and passage must be active and real, and the passage must have explicit `approved` status. A fresh database abstains until the operator applies the H-02 batch. Use the same database for activation and the backend:

```powershell
python -B -m backend.app.db.activate_h02 --db $env:IPSAKTI_DB_PATH
python -B -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Send `POST /api/v1/provisions/lookup` with JSON `{"jurisdiction":"India","phrase":"traditional knowledge"}`. The response cites `PASS-002`, which can be opened through `GET /api/v1/passages/PASS-002` and its parent `GET /api/v1/sources/REAL-001`. The API also accepts the exact passage ID and uses the same logic as the local command. The general answer endpoint is handled by Su-02.

The activation command checks the exact reviewed content and locator for `PASS-002`, `PASS-003` and `PASS-004` before making the batch visible. It rolls back if a record differs and can be rerun on the same database. The [domain review](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/15#pullrequestreview-6117893488) includes `PASS-015`, whose reviewed wording differs from the staged CSV. That passage stays inactive pending reconciliation.

#### Upgrade an existing staged database

Harshit owns the reviewed corpus upgrade, with Suresh reviewing database behavior and Thulasi verifying the authoritative text. Stop the API and take a SQLite backup. Point the command at the same database the API uses:

```powershell
python -B -m backend.app.db.activate_h02 --db $env:IPSAKTI_DB_PATH --upgrade
```

This applies the approved H-02 PDF and wording corrections to the known older T-02 records and activates only the three reviewed passages. It preserves audit rows and review and activation states for sibling passages, including `PASS-037` where present. SQLite updates the search index in the same transaction. Repeating the command is safe. Missing, locally modified, or otherwise unrecognized records cause the command to roll back. Keep the API stopped until the affected records are reviewed or a known supported database is restored. Restart the API after a successful run and check that `PASS-004` resolves to the Schedule E wording and corrected Gazette URL.

The integration tests verify resolution through the application source and passage endpoints. H-02 replaced the unreachable PDF URLs with official copies verified during the source check. See the [corpus record of the link and wording corrections](../data/corpus/README.md#h-02-source-corrections).

#### Manifest-driven corpus refresh beyond H-02 (Issue #35)

Startup (`backend.app.main:lifespan`) seeds fixtures and staged (`activated = 0`) corpus rows **only when an empty SQLite database has zero sources**. On an already-populated database, startup leaves existing rows untouched; operators must run versioned refreshes explicitly against `data/corpus/corpus_manifest.json` (e.g. `t04-baseline-v1.1`):

1. Stop the FastAPI server and back up `$env:IPSAKTI_DB_PATH` (`Copy-Item $env:IPSAKTI_DB_PATH "$env:IPSAKTI_DB_PATH.bak"`).
2. Preview changes without mutating SQLite (`--dry-run --json`):
   ```powershell
   python -B -m backend.app.db.corpus_refresh --db $env:IPSAKTI_DB_PATH --manifest data/corpus/corpus_manifest.json --dry-run --json
   ```
3. Apply the verified transactional refresh (`--expected-version t04-baseline-v1.1` optional guard):
   ```powershell
   python -B -m backend.app.db.corpus_refresh --db $env:IPSAKTI_DB_PATH --manifest data/corpus/corpus_manifest.json --expected-version t04-baseline-v1.1 --json
   ```
4. Review the JSON report (`unchanged_*`, `preserved_approved_passages`, `changed_*`, `staged_*`, `quarantined_*`, `withdrawn_*`, `rejected_ids`):
   - **Startup vs. operator boundaries:** Manifest refresh verifies canonical UTF-8 LF (`\n`) SHA-256 checksums for every entry in `artifact_sha256` before writing, preserves existing approval and `activated = 1` state on materially unchanged records (e.g. `PASS-002`, `PASS-003`, `PASS-004`), stages new or materially changed records at `activated = 0`, forces `activated = 0` on quarantined records, marks removed corpus records `withdrawn` (`activated = 0`), and rolls back atomically on any digest, count, URL, status, or FTS5 integrity failure without activating unknown records.
   - To keep H-02 pilot activation on a freshly staged or upgraded DB, run `python -B -m backend.app.db.activate_h02 --db $env:IPSAKTI_DB_PATH --upgrade` before restarting the API. New or changed passages remain withheld until reviewed and approved.

### 4.7 H-03 hybrid provision lookup and evidence gate

`POST /api/v1/provisions/lookup` defaults to exact lookup. To discover possible provisions from an English paraphrase, pass `"mode":"hybrid"` with the same `jurisdiction` and `phrase` fields. The backend tries the existing exact phrase search first and uses local sentence embeddings only when it finds no exact match. A semantic suggestion returns `clarify` with candidate passage IDs in the limitations and empty claims and evidence. Request a passage ID to inspect its reviewed text. Unknown passage IDs never fall through to semantic search.

The exact path copies the approved paraphrase and builds the citation from the same database snapshot. Pending, stale, superseded, synthetic, inactive, mismatched-URL and wrong-jurisdiction records are ineligible. If the caller reports `missing_facts: true`, the endpoint asks for clarification. If it reports `conflicting_facts: true` or different approved records disagree at the same source and locator, the endpoint refers for review. These intake flags let the caller signal its assessment. The lookup does not infer the facts of a product case.

#### Run the offline comparison

Install the optional embedding runtime and download the pinned model once. The tested Windows laptop supports AVX2. Use the same model directory when starting the API.

```powershell
python -m pip install 'onnxruntime==1.29.0' 'tokenizers==0.23.2' 'numpy==2.4.3' huggingface-hub
$modelDir = Join-Path ([IO.Path]::GetTempPath()) 'sahayak-h03-minilm'
python -B -c "import sys; from huggingface_hub import snapshot_download; snapshot_download('sentence-transformers/all-MiniLM-L6-v2', revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41', local_dir=sys.argv[1], allow_patterns=['tokenizer.json','onnx/model_quint8_avx2.onnx'], token=False)" $modelDir
python -B scripts/compare_h03_retrieval.py --model-dir $modelDir
$env:IPSAKTI_EMBEDDER_DIR = $modelDir
python -B -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Hybrid requests return HTTP 503 if the local model is unavailable. Exact lookup works without the optional packages. The model files stay outside the repository. [Pinned Apache-2.0 MiniLM checkpoint](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41)

#### Observed comparison

Ran the exact baseline before implementing semantic lookup and then ran both modes on the same eight English smoke queries against the three H-02 approved passages. The script prints each query, intended passage, candidates, similarity where applicable, and final response behavior. This small pilot uses hand-written lookup questions and does not use the project holdout set.

| Query group | Exact result | Hybrid result |
|---|---|---|
| Three literal requests | 3 of 3 intended passages first | 3 of 3 intended passages first |
| Three paraphrased requests | 0 of 3 intended passages found | 3 of 3 intended passages first, all clarified with zero claims |
| Unrelated query and international query | Both abstained | Both abstained |

The semantic cutoff of 0.35 is a discovery setting. It does not measure whether a passage supports an answer. The pilot does not establish ranking quality on a wider corpus, cross-language retrieval quality, or legal claim support. General answer API integration remains under Su-02.

### 4.8 Su-03 referral export, validation, and staff RBAC

- **Jurisdiction-isolated referral export (`POST /api/v1/referral/export`, `POST /api/v1/referral/export/text`):**
  Emits a v1 exchange-contract `ReferralPacket` (`contract_version`, `request_id`, `jurisdiction: "India" | "international_overview"`, `language`, `question`, `route` with `"unknown"`, `assumptions`, `evidence_ids`, `unresolved_issues`) and accepts both `"International"` and `"international_overview"` on `Intake`. Resolves strictly route-matched, approved, non-synthetic passages (returning `evidence_ids: []` and explicitly labeled provisional pointers when no passage matches), and keeps Indian statutory classifications and advisories out of International `/classify`, JSON referral, and `.txt` referral outputs.
- **Sanitized server-side validation (`schemas.py`, `main.py`):**
  Rejects whitespace-only formulation titles/queries/ingredients, unknown `intended_use` values, and oversized ingredient arrays with HTTP 422 while stripping raw `input` echoes from validation responses so secrets and formulations are never echoed or logged.
- **Staff authentication & corpus RBAC (`POST /api/v1/auth/{login,logout}`, `GET /api/v1/auth/me`, `/api/v1/admin/*`):**
  Uses `bcrypt` password hashes (`staff_users`) and revocable SHA-256 session tokens with server-side expiration (`staff_sessions`). Anonymous visitors receive `401 Unauthorized` on staff/admin endpoints; `reviewer` accounts can read staged (`activated = 0`) corpus rows and record/inspect content-digest-pinned passage reviews (`GET/POST /api/v1/admin/passages/{passage_id}/reviews`) while receiving `403 Forbidden` on activation mutations or audit inspection; `admin` activation transitions (`PATCH /api/v1/admin/passages/{passage_id}/review`) require an independent recorded review matching the exact current SHA-256 content digest alongside approved, non-synthetic, HTTPS, and active-parent invariants.

Opt-in local staff account provisioning (credentials are never committed to source control):

```powershell
$env:IPSAKTI_STAFF_USERNAME = "<staff-username>"
$env:IPSAKTI_STAFF_PASSWORD = "<min-8-char-password>"
python -B -m backend.app.auth --role admin
```

---

## 5. Security & Privacy Safeguards

1. **Zero-Knowledge Formulation Logging:**
   The `audit_events` table only persists:
   - `request_id`, `timestamp`, `route`, `jurisdiction`, `evidence_ids`, `versions`, `status`.
   Raw questions, formulation titles, and ingredient lists are strictly excluded from routine logs.
2. **Persistent User Case Storage Disabled:**
   `ENABLE_PERSISTENT_CASE_STORAGE` defaults to `False`. No user case or formulation is permanently stored.
3. **Visibly Synthetic Fixtures:**
   All mock fixtures have explicit `is_synthetic: true` flags, synthetic IDs (`SYNTH-SRC-001`, `SYNTH-PASS-001`), and warning notices to prevent confusion with real verified legal evidence.

---

## 6. Operations Runbook, Retention, Install & Restore (Su-04)

See [docs/operations-runbook.md](../docs/operations-runbook.md) and [backend/.env.example](.env.example) for full operational instructions.

Quick commands (from repository root):

```bash
# 1. Check prerequisites & privacy defaults (ENABLE_PERSISTENT_CASE_STORAGE=false)
python -B scripts/install_local.py --check --json

# 2. Initialize local DB cleanly without modifying existing audit_events
python -B scripts/install_local.py --skip-install --json

# 3. Inspect or purge expired audit_events & stale/revoked staff_sessions
python -B -m backend.app.db.retention status --json
python -B -m backend.app.db.retention purge --dry-run --json

# 4. Create, verify, or atomically restore an online SQLite backup
python -B -m backend.app.db.backup_restore backup --output backups/ipsakti_backup.db --json
python -B -m backend.app.db.backup_restore verify --backup backups/ipsakti_backup.db --json

# 5. Run the isolated temporary restore & retention rehearsal
python -B scripts/rehearse_su04_restore.py --json
```

Authenticated `admin` staff can also trigger bounded retention cleanup over HTTP via `POST /api/v1/admin/retention/purge`.
