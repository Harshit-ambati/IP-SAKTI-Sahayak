"""
Isolated Backup, Retention & Restore Rehearsal Runner for IP-SAKTI Sahayak (Task Su-04).

Executes a full end-to-end operational rehearsal inside a fresh temporary directory using
synthetic fixtures, staged preliminary corpus records, and an isolated temporary staff account:
  1. Initializes SQLite schema + synthetic fixtures + staged preliminary corpus (activated=0)
     and activates the 3 verified H-02 provisions (PASS-002, PASS-003, PASS-004).
  2. Records non-secret synthetic audit telemetry (aged + current) and exercises retention purge
     (dry-run + transactional purge) while confirming active sessions and recent audits remain.
  3. Takes an online SQLite backup + SHA-256 manifest via backend.app.db.backup_restore.
  4. Simulates database corruption on the target path, confirms failure, then performs atomic restore.
  5. Verifies SHA-256 integrity, FTS5 search, activated/staged boundary, and FastAPI HTTP endpoints.
"""

from __future__ import annotations

import argparse
from contextlib import closing, redirect_stdout
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import uuid

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app import config  # noqa: E402
from backend.app.audit import record_audit_event  # noqa: E402
from backend.app.auth import authenticate_staff, create_staff_user, verify_staff_token  # noqa: E402
from backend.app.db.activate_h02 import activate_h02  # noqa: E402
from backend.app.db.backup_restore import backup_database, restore_database, verify_backup  # noqa: E402
from backend.app.db.database import check_db_health, get_db, get_db_connection, init_database  # noqa: E402
from backend.app.db.init_db import seed_fixtures, seed_real_corpus_if_available  # noqa: E402
from backend.app.db.retention import purge_expired_records  # noqa: E402
from backend.app.main import app  # noqa: E402


def run_restore_rehearsal() -> dict[str, object]:
    """Run isolated synthetic/test retention + backup + corruption + atomic restore rehearsal."""
    config.validate_privacy_posture()

    with tempfile.TemporaryDirectory(prefix="su04-restore-rehearsal-") as temp_dir:
        base = Path(temp_dir)
        live_db = base / "ipsakti_rehearsal.db"
        backup_db = base / "backups" / "ipsakti_rehearsal.bak.db"
        pre_bak = base / "backups" / "corrupted_pre_restore.db"

        # 1. Bootstrap isolated database and H-02 pilot subset
        with redirect_stdout(sys.stderr):
            init_database(live_db)
        with closing(get_db_connection(live_db)) as conn:
            with redirect_stdout(sys.stderr):
                seed_fixtures(conn)
                seed_real_corpus_if_available(conn)
                activated = activate_h02(conn)

            # Synthetic staff user & active session (ephemeral random secret for rehearsal only)
            rehearsal_secret = f"Rehearsal!{uuid.uuid4().hex[:12]}"
            user_id = create_staff_user(
                conn,
                username="synthetic_rehearsal_admin",
                password=rehearsal_secret,
                role="admin",
            )
            auth_res = authenticate_staff(conn, username="synthetic_rehearsal_admin", password=rehearsal_secret)
            assert auth_res is not None
            raw_token, active_ctx = auth_res

            # Insert 1 expired audit row (>45d) and 1 current audit row
            old_ts = (datetime.now(timezone.utc) - timedelta(days=45)).isoformat()
            new_ts = datetime.now(timezone.utc).isoformat()
            record_audit_event(
                conn,
                request_id="SYNTH-REQ-EXPIRED-001",
                route="direct_query",
                jurisdiction="India",
                evidence_ids=["PASS-002"],
                versions={"corpus": "rehearsal-test"},
                status="abstained",
                timestamp=old_ts,
            )
            record_audit_event(
                conn,
                request_id="SYNTH-REQ-CURRENT-001",
                route="referral_export",
                jurisdiction="India",
                evidence_ids=["PASS-002"],
                versions={"corpus": "rehearsal-test"},
                status="exported",
                timestamp=new_ts,
            )

            dry = purge_expired_records(conn, audit_retention_days=30, session_retention_days=7, dry_run=True)
            assert dry.audit_events_deleted == 1
            purged = purge_expired_records(conn, audit_retention_days=30, session_retention_days=7, dry_run=False)
            assert purged.audit_events_deleted == 1
            assert purged.audit_events_remaining == 1
            assert verify_staff_token(conn, raw_token) is not None

        # 2. Online snapshot backup & SHA-256 verification
        backup_report = backup_database(live_db, backup_db)
        verified_report = verify_backup(backup_db)
        assert verified_report["backup_sha256"] == backup_report.backup_sha256

        # 3. Simulate fatal database corruption
        live_db.write_bytes(b"CORRUPTED_NON_SQLITE_BYTES_SU04_REHEARSAL")
        corrupted_health = check_db_health(live_db)
        assert corrupted_health["status"] == "error"

        # 4. Atomic restore from verified backup
        restore_report = restore_database(
            backup_db,
            live_db,
            force=True,
            pre_backup_path=pre_bak,
        )
        assert restore_report["restored"] is True
        assert restore_report["restored_sha256"] == backup_report.backup_sha256
        assert restore_report["table_counts"] == backup_report.table_counts

        # 5. Post-restore boundary, FTS5, session, and HTTP endpoint verification
        with closing(get_db_connection(live_db)) as conn:
            assert verify_staff_token(conn, raw_token) is not None
            assert verify_staff_token(conn, raw_token).user_id == user_id
            staged_count = conn.execute(
                "SELECT count(*) FROM passages WHERE is_synthetic = 0 AND activated = 0"
            ).fetchone()[0]
            active_real_count = conn.execute(
                "SELECT count(*) FROM passages WHERE is_synthetic = 0 AND activated = 1"
            ).fetchone()[0]
            assert active_real_count == len(activated)
            assert staged_count >= 35
            fts_hits = conn.execute(
                "SELECT passage_id FROM passages_fts WHERE passages_fts MATCH 'traditional'"
            ).fetchall()
            assert any(r["passage_id"] == "PASS-002" for r in fts_hits)

        def _override_db():
            conn = get_db_connection(live_db)
            try:
                yield conn
            finally:
                conn.close()

        app.dependency_overrides[get_db] = _override_db
        try:
            with TestClient(app) as client:
                health_resp = client.get("/api/v1/health")
                assert health_resp.status_code == 200
                assert health_resp.json()["fts5_supported"] is True

                lookup_resp = client.post(
                    "/api/v1/provisions/lookup",
                    json={"jurisdiction": "India", "phrase": "PASS-002"},
                )
                assert lookup_resp.status_code == 200
                assert lookup_resp.json()["status"] == "answered"

                me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {raw_token}"})
                assert me_resp.status_code == 200
                me_data = me_resp.json()
                assert me_data["username"] == "synthetic_rehearsal_admin"
                assert me_data["role"] == "admin"
        finally:
            app.dependency_overrides.clear()

        return {
            "status": "PASS",
            "isolated_temp_mode": True,
            "activated_h02": list(activated),
            "staged_real_passages_preserved": staged_count,
            "retention_audit_deleted": purged.audit_events_deleted,
            "retention_audit_remaining": purged.audit_events_remaining,
            "backup_sha256": backup_report.backup_sha256,
            "corrupted_health_status": corrupted_health["status"],
            "restored_sha256": restore_report["restored_sha256"],
            "table_counts": restore_report["table_counts"],
            "active_session_preserved": bool(active_ctx.session_id),
        }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit JSON rehearsal summary.")
    args = parser.parse_args(argv)
    summary = run_restore_rehearsal()
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"[PASS] Su-04 isolated restore rehearsal succeeded: {json.dumps(summary)}")


if __name__ == "__main__":
    main()
