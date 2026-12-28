# Operations Runbook — IP-SAKTI Sahayak (`Su-04`)

Operational deployment, privacy/retention enforcement, local installation, and SQLite backup/restore guide for IP-SAKTI Sahayak (Phase `Su-04`, Issue `#54`).

---

## 1. Privacy & Security Baseline

1. **Zero Persistent Case Storage (`ENABLE_PERSISTENT_CASE_STORAGE=false`):**
   - `backend/app/config.py` (`validate_privacy_posture()`) and FastAPI `lifespan()` fail closed if `ENABLE_PERSISTENT_CASE_STORAGE` is enabled.
   - Submitted user formulation titles, ingredient descriptions, and user questions are never written to `audit_events` or any case table.
2. **Metadata-Only Audit Schema (`audit_events`):**
   - Preserves the exact 8-column contract: `audit_id`, `request_id`, `timestamp`, `route`, `jurisdiction`, `evidence_ids`, `versions`, `status`.
   - `backend/app/audit.py` strips ASCII control characters and bounds field length before persistence.
3. **Synthetic Demo Gate (`ALLOW_SYNTHETIC_DEMO=false`):**
   - Disabled by default so unapproved synthetic fixtures never leak into production answers.
4. **Validated Input & Error Scrubbing:**
   - Custom `422` validation handler in `backend/app/main.py` strips submitted `"input"` values so credentials or formulations are never echoed back.
5. **Cross-Request & Session Isolation:**
   - `staff_sessions` bearer tokens are HMAC-bound and SHA-256 hashed (`bcrypt` password verification with timing guard in `backend/app/auth.py`).
   - Revoking or expiring a session denies access immediately without affecting other active sessions.

---

## 2. Secret-Free Configuration (`backend/.env.example`)

Never commit `.env` files, database files (`*.db`), bearer tokens, or staff passwords (`.gitignore` excludes `.env`, `backend/.env`, `*.db`, `*.sqlite`).
Inspect `backend/.env.example` for supported environment variables:

- `IPSAKTI_DB_PATH`: SQLite path (defaults to `backend/data/ipsakti_dev.db`).
- `QUERY_ADAPTER_TYPE`: retrieval backend (`fts5`).
- `ENABLE_PERSISTENT_CASE_STORAGE`: must remain `false`.
- `AUDIT_LOG_ENABLED`: `true` or `false` (`true` by default).
- `ALLOW_SYNTHETIC_DEMO`: `false` by default.
- `IPSAKTI_STAFF_SESSION_TTL_MINUTES`: bounded session TTL in minutes (default `60`).
- `IPSAKTI_AUDIT_RETENTION_DAYS`: minimum `1`, default `30`.
- `IPSAKTI_EXPIRED_SESSION_RETENTION_DAYS`: minimum `0`, default `7`.
- `IPSAKTI_EMBEDDER_DIR`: optional outside-git directory for local MiniLM ONNX model files (`H-03`).
- `IPSAKTI_STAFF_USERNAME` / `IPSAKTI_STAFF_PASSWORD`: ephemeral session environment variables used **only** by the CLI `python -B -m backend.app.auth --role admin` (leave unset in files).

---

## 3. Local Installation & Health Checks

Cross-platform wrappers invoke `scripts/install_local.py`:

- **Windows PowerShell:**
  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1 --check --json
  powershell -ExecutionPolicy Bypass -File scripts/install_local.ps1 --venv .venv
  ```
- **Linux / macOS:**
  ```bash
  bash scripts/install_local.sh --check --json
  bash scripts/install_local.sh --venv .venv
  ```
- **Direct Python invocation (preflight vs isolated DB bootstrap):**
  ```bash
  python -B scripts/install_local.py --check --json
  python -B scripts/install_local.py --skip-install --db backend/data/ipsakti_dev.db --json
  ```

Notice:
- Initialization (`init_database`, `seed_fixtures`, `seed_real_corpus_if_available`) never deletes existing `audit_events` rows (`scripts/validate_sa04.py` compatibility) and leaves unreviewed real passages staged with `activated=0` until an `admin` verifies and activates them.
- Start the API and check health endpoints:
  ```bash
  python -B -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
  curl http://127.0.0.1:8000/health
  curl http://127.0.0.1:8000/api/v1/health
  ```
  Both `/health` and `/api/v1/health` verify SQLite connectivity and `fts5_supported=true` + `has_fts_table=true`.

---

## 4. Audit Retention & Explicit Deletion

### 4.1 CLI (`backend.app.db.retention`)

Inspect counts without modifying data:

```bash
python -B -m backend.app.db.retention status --json
```

Preview (`--dry-run`) or execute transactional retention purge (`BEGIN IMMEDIATE`):

```bash
python -B -m backend.app.db.retention purge --audit-days 30 --session-days 7 --dry-run --json
python -B -m backend.app.db.retention purge --audit-days 30 --session-days 7 --json
```

Explicit audit deletion (requires exact single selector; `--all` requires `--yes`):

```bash
python -B -m backend.app.db.retention delete-audit --request-id REQ-EXAMPLE-001 --json
python -B -m backend.app.db.retention delete-audit --before 2026-01-01T00:00:00Z --json
python -B -m backend.app.db.retention delete-audit --all --yes --json
```

Explicit session deletion:

```bash
python -B -m backend.app.db.retention delete-sessions --expired-only --json
python -B -m backend.app.db.retention delete-sessions --user-id USR-123 --json
python -B -m backend.app.db.retention delete-sessions --session-id SESS-123 --json
python -B -m backend.app.db.retention delete-sessions --all --yes --json
```

### 4.2 Admin API (`POST /api/v1/admin/retention/purge`)

Authenticated `admin` staff only (anonymous requests receive `401`; `reviewer` role receives `403`):

```json
{
  "audit_retention_days": 30,
  "session_retention_days": 7,
  "dry_run": false
}
```

When `dry_run=false`, a non-secret `admin_retention_purge` event (`actor_user_id` via `versions`, no tokens/secrets) is appended to `audit_events`.

---

## 5. Crash-Consistent Backup, Verification & Atomic Restore

Uses `sqlite3.Connection.backup()` (online safe even with active readers) paired with a JSON manifest (`.manifest.json`) storing SHA-256 checksums and exact table counts across all 7 tables (`sources`, `passages`, `passages_fts`, `audit_events`, `staff_users`, `staff_sessions`, `passage_reviews`).

1. **Create a verified backup:**
   ```bash
   python -B -m backend.app.db.backup_restore backup --output backups/ipsakti_backup.db --json
   ```
2. **Verify backup integrity (SHA-256 + `PRAGMA integrity_check` + FTS5 match check):**
   ```bash
   python -B -m backend.app.db.backup_restore verify --backup backups/ipsakti_backup.db --json
   ```
3. **Atomic restore (verifies backup first, stages restore, validates FTS5, swaps atomically via `os.replace`):**
   ```bash
   python -B -m backend.app.db.backup_restore restore \
     --backup backups/ipsakti_backup.db \
     --target backend/data/ipsakti_dev.db \
     --pre-backup backups/pre_restore_snapshot.db \
     --force \
     --json
   ```
   Tampered backups or mismatched SHA-256 manifests fail verification before touching `--target`.

---

## 6. Automated Restore Rehearsal (`scripts/rehearse_su04_restore.py`)

Runs a full isolated rehearsal inside a temporary directory: schema bootstrap + fixture/staged corpus load + H-02 pilot activation + ephemeral synthetic admin + retention purge + online backup + SHA-256 verification + simulated corruption + atomic restore + FastAPI HTTP/FTS5 check.

```bash
python -B scripts/rehearse_su04_restore.py --json
```

Observed rehearsal result on `2026-12-28`:

```json
{
  "status": "PASS",
  "isolated_temp_mode": true,
  "activated_h02": ["PASS-002", "PASS-003", "PASS-004"],
  "staged_real_passages_preserved": 37,
  "retention_audit_deleted": 1,
  "retention_audit_remaining": 1,
  "backup_sha256": "fc10457cace78c0678dda9c53a2278ef799adba371718e5b5b5dbf996916c187",
  "corrupted_health_status": "error",
  "restored_sha256": "fc10457cace78c0678dda9c53a2278ef799adba371718e5b5b5dbf996916c187",
  "table_counts": {
    "sources": 25,
    "passages": 44,
    "passages_fts": 44,
    "audit_events": 1,
    "staff_users": 1,
    "staff_sessions": 1,
    "passage_reviews": 0
  },
  "active_session_preserved": true
}
```

---

## 7. Known Operational Limitations

- Single-node local SQLite architecture; periodic backups/purges require scheduling via OS cron, Task Scheduler, or an operator calling `POST /api/v1/admin/retention/purge`.
- `backup_restore` expects backups from the same schema version; run `backend.app.db.migrate` if restoring an older pre-Su-03 snapshot.
- In production (`ALLOW_SYNTHETIC_DEMO=false`), legal answers remain gated strictly on `admin`-activated non-synthetic passages (`is_synthetic = 0 AND activated = 1`).
