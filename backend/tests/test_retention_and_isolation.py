"""
Tests for Su-04 privacy defaults, audit metadata sanitization, retention/deletion controls,
and cross-request/session isolation.
"""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app import config
from app.audit import record_audit_event
from app.auth import authenticate_staff, create_staff_user, revoke_staff_session, verify_staff_token
from app.db.database import get_db_connection, init_database
from app.db.init_db import seed_fixtures
from app.db.retention import (
    cleanup_staff_sessions,
    delete_audit_events,
    inspect_retention_status,
    parse_utc_timestamp,
    purge_expired_records,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _seed_isolated_db(db_path: Path) -> None:
    init_database(db_path)
    with closing(get_db_connection(db_path)) as conn:
        seed_fixtures(conn)


def test_privacy_defaults_and_fail_closed_persistent_storage_guard(monkeypatch: pytest.MonkeyPatch):
    assert config.ENABLE_PERSISTENT_CASE_STORAGE is False
    assert config.ALLOW_SYNTHETIC_DEMO is False
    assert config.AUDIT_RETENTION_DAYS >= 1
    assert config.EXPIRED_SESSION_RETENTION_DAYS >= 0
    config.validate_privacy_posture()

    summary = config.privacy_configuration_summary()
    assert summary["persistent_case_storage_enabled"] is False
    assert summary["synthetic_demo_enabled"] is False

    monkeypatch.setattr("app.config.ENABLE_PERSISTENT_CASE_STORAGE", True)
    with pytest.raises(RuntimeError, match="ENABLE_PERSISTENT_CASE_STORAGE"):
        config.validate_privacy_posture()


def test_audit_metadata_sanitization_preserves_structure_and_drops_control_chars(tmp_path: Path):
    db_path = tmp_path / "audit_sanitize.db"
    _seed_isolated_db(db_path)
    with closing(get_db_connection(db_path)) as conn:
        audit_id = record_audit_event(
            conn,
            request_id="req-clean\r\n-1",
            route="direct\nquery",
            jurisdiction="India",
            evidence_ids=[["PASS-002\n", "PASS-003"], None],
            versions={"corpus\n": "t06\r\n-v1"},
            status="answered\x00",
        )
        assert audit_id is not None
        row = conn.execute(
            "SELECT request_id, route, evidence_ids, versions, status FROM audit_events WHERE audit_id = ?",
            (audit_id,),
        ).fetchone()
        assert row["request_id"] == "req-clean -1"
        assert row["route"] == "direct query"
        assert row["status"] == "answered"
        assert json.loads(row["evidence_ids"]) == [["PASS-002", "PASS-003"]]
        assert json.loads(row["versions"]) == {"corpus": "t06 -v1"}


def test_retention_purge_dry_run_and_transactional_cleanup(tmp_path: Path):
    db_path = tmp_path / "retention.db"
    _seed_isolated_db(db_path)
    now_dt = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
    old_z_ts = (now_dt - timedelta(days=45)).isoformat().replace("+00:00", "Z")
    recent_ts = (now_dt - timedelta(days=2)).isoformat()

    with closing(get_db_connection(db_path)) as conn:
        user_id = create_staff_user(conn, username="ret_admin", password="StrongPassword!1", role="admin")
        record_audit_event(
            conn,
            request_id="REQ-OLD",
            route="direct_query",
            jurisdiction="India",
            evidence_ids=["PASS-002"],
            versions={"corpus": "v1"},
            status="abstained",
            timestamp=old_z_ts,
        )
        record_audit_event(
            conn,
            request_id="REQ-NEW",
            route="referral_export",
            jurisdiction="India",
            evidence_ids=["PASS-002"],
            versions={"corpus": "v1"},
            status="exported",
            timestamp=recent_ts,
        )
        # Insert 1 active unexpired session, 1 old expired, 1 old revoked, 1 recent revoked
        conn.execute(
            "INSERT INTO staff_sessions VALUES (?, ?, ?, ?, ?, ?, NULL)",
            (
                "SESS-ACTIVE",
                user_id,
                "hash-active",
                "admin",
                (now_dt - timedelta(minutes=10)).isoformat(),
                (now_dt + timedelta(minutes=50)).isoformat(),
            ),
        )
        conn.execute(
            "INSERT INTO staff_sessions VALUES (?, ?, ?, ?, ?, ?, NULL)",
            (
                "SESS-EXPIRED-OLD",
                user_id,
                "hash-exp-old",
                "admin",
                (now_dt - timedelta(days=12)).isoformat(),
                (now_dt - timedelta(days=11)).isoformat().replace("+00:00", "Z"),
            ),
        )
        conn.execute(
            "INSERT INTO staff_sessions VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                "SESS-REVOKED-OLD",
                user_id,
                "hash-rev-old",
                "admin",
                (now_dt - timedelta(days=10)).isoformat(),
                (now_dt - timedelta(days=9)).isoformat(),
                (now_dt - timedelta(days=10)).isoformat(),
            ),
        )
        conn.execute(
            "INSERT INTO staff_sessions VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                "SESS-REVOKED-RECENT",
                user_id,
                "hash-rev-new",
                "admin",
                (now_dt - timedelta(days=2)).isoformat(),
                (now_dt - timedelta(days=1)).isoformat(),
                (now_dt - timedelta(days=2)).isoformat(),
            ),
        )
        conn.commit()

        status_before = inspect_retention_status(
            conn, audit_retention_days=30, session_retention_days=7, now=now_dt
        )
        assert status_before["audit_events_total"] == 2
        assert status_before["audit_events_eligible_for_purge"] == 1
        assert status_before["staff_sessions_total"] == 4
        assert status_before["staff_sessions_active"] == 1
        assert status_before["staff_sessions_eligible_for_purge"] == 2

        dry_report = purge_expired_records(
            conn, audit_retention_days=30, session_retention_days=7, now=now_dt, dry_run=True
        )
        assert dry_report.dry_run is True
        assert dry_report.audit_events_deleted == 1
        assert dry_report.staff_sessions_deleted == 2
        assert conn.execute("SELECT count(*) FROM audit_events").fetchone()[0] == 2
        assert conn.execute("SELECT count(*) FROM staff_sessions").fetchone()[0] == 4

        live_report = purge_expired_records(
            conn, audit_retention_days=30, session_retention_days=7, now=now_dt, dry_run=False
        )
        assert live_report.audit_events_deleted == 1
        assert live_report.audit_events_remaining == 1
        assert live_report.staff_sessions_deleted == 2
        assert live_report.staff_sessions_remaining == 2
        remaining_audits = {r["request_id"] for r in conn.execute("SELECT request_id FROM audit_events").fetchall()}
        remaining_sessions = {r["session_id"] for r in conn.execute("SELECT session_id FROM staff_sessions").fetchall()}
        assert remaining_audits == {"REQ-NEW"}
        assert remaining_sessions == {"SESS-ACTIVE", "SESS-REVOKED-RECENT"}
        # Synthetic sources remain untouched
        assert conn.execute("SELECT count(*) FROM sources").fetchone()[0] > 0


def test_parse_utc_timestamp_rejects_invalid_and_cli_deletion_guards(tmp_path: Path):
    with pytest.raises(ValueError):
        parse_utc_timestamp("not-a-timestamp")
    assert parse_utc_timestamp("2026-12-01T05:30:00+05:30") == datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)

    db_path = tmp_path / "cli retention.db"
    _seed_isolated_db(db_path)
    with closing(get_db_connection(db_path)) as conn:
        uid = create_staff_user(conn, username="cli_rev", password="CliPassword!99", role="reviewer")
        auth_res = authenticate_staff(conn, username="cli_rev", password="CliPassword!99")
        assert auth_res is not None
        raw_token, ctx = auth_res
        record_audit_event(
            conn,
            request_id="REQ-CLI-TARGET",
            route="direct_query",
            jurisdiction="India",
            evidence_ids=[],
            versions={"corpus": "v1"},
            status="abstained",
        )
        record_audit_event(
            conn,
            request_id="REQ-CLI-KEEP",
            route="direct_query",
            jurisdiction="India",
            evidence_ids=[],
            versions={"corpus": "v1"},
            status="abstained",
        )

    # Missing --yes must abort destructive --all
    bad_cli = subprocess.run(
        [sys.executable, "-B", "-m", "backend.app.db.retention", "delete-audit", "--db", str(db_path), "--all"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert bad_cli.returncode == 2

    del_one = subprocess.run(
        [
            sys.executable, "-B", "-m", "backend.app.db.retention",
            "delete-audit", "--db", str(db_path), "--request-id", "REQ-CLI-TARGET", "--json",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(del_one.stdout)["deleted"] == 1

    del_sess = subprocess.run(
        [
            sys.executable, "-B", "-m", "backend.app.db.retention",
            "delete-sessions", "--db", str(db_path), "--user-id", uid, "--json",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(del_sess.stdout)["deleted"] == 1

    with closing(get_db_connection(db_path)) as conn:
        assert verify_staff_token(conn, raw_token) is None
        assert [r["request_id"] for r in conn.execute("SELECT request_id FROM audit_events").fetchall()] == ["REQ-CLI-KEEP"]
        assert cleanup_staff_sessions(conn, delete_all=True, dry_run=True)["total_before"] == 0
        assert delete_audit_events(conn, delete_all=True, dry_run=False)["deleted"] == 1


def test_admin_retention_purge_rbac_and_audit_trail(client: TestClient, test_db_path: Path):
    conn = get_db_connection(test_db_path)
    try:
        create_staff_user(conn, username="su04_reviewer", password="ReviewerPass!4", role="reviewer")
        create_staff_user(conn, username="su04_admin", password="AdminPass!4", role="admin")
        record_audit_event(
            conn,
            request_id="REQ-ADMIN-AGED",
            route="direct_query",
            jurisdiction="India",
            evidence_ids=[],
            versions={"corpus": "v1"},
            status="abstained",
            timestamp=(datetime.now(timezone.utc) - timedelta(days=90)).isoformat(),
        )
    finally:
        conn.close()

    # Anonymous rejected (401)
    assert client.post("/api/v1/admin/retention/purge", json={"dry_run": True}).status_code == 401

    rev_tok = client.post(
        "/api/v1/auth/login", json={"username": "su04_reviewer", "password": "ReviewerPass!4"}
    ).json()["access_token"]
    adm_tok = client.post(
        "/api/v1/auth/login", json={"username": "su04_admin", "password": "AdminPass!4"}
    ).json()["access_token"]

    # Reviewer rejected (403)
    assert client.post(
        "/api/v1/admin/retention/purge",
        headers={"Authorization": f"Bearer {rev_tok}"},
        json={"audit_retention_days": 30, "dry_run": True},
    ).status_code == 403

    dry_resp = client.post(
        "/api/v1/admin/retention/purge",
        headers={"Authorization": f"Bearer {adm_tok}"},
        json={"audit_retention_days": 30, "dry_run": True},
    )
    assert dry_resp.status_code == 200
    assert dry_resp.json()["audit_events_deleted"] >= 1
    assert dry_resp.json()["dry_run"] is True

    apply_resp = client.post(
        "/api/v1/admin/retention/purge",
        headers={"Authorization": f"Bearer {adm_tok}"},
        json={"audit_retention_days": 30, "dry_run": False},
    )
    assert apply_resp.status_code == 200
    body = apply_resp.json()
    assert body["dry_run"] is False
    assert body["audit_events_deleted"] >= 1
    assert body["executed_by_role"] == "admin"

    conn = get_db_connection(test_db_path)
    try:
        assert conn.execute(
            "SELECT count(*) FROM audit_events WHERE request_id = 'REQ-ADMIN-AGED'"
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT count(*) FROM audit_events WHERE route = 'admin_retention_purge'"
        ).fetchone()[0] >= 1
    finally:
        conn.close()


def test_cross_request_and_staff_session_isolation(client: TestClient, test_db_path: Path):
    secret_a = "ConfidentialFormulaAlphaSecret987"
    secret_ing_a = "SecretExcipientBeta"
    secret_pw = "StaffSessionIsolationPass!88"

    # Session A: sensitive India classify + 422 + referral
    r_cls = client.post(
        "/api/v1/classify",
        json={
            "formulation_title": secret_a,
            "ingredients": [secret_ing_a],
            "intended_use": "medicinal",
            "is_proprietary_branded": True,
            "jurisdiction": "India",
            "language": "en",
        },
    )
    assert r_cls.status_code == 200
    r_422 = client.post(
        "/api/v1/answer",
        json={"query": "x", "jurisdiction": "India", "language": "en"},
    )
    assert r_422.status_code == 422

    # Session B: International request must not leak Session A context or Indian provisions
    r_intl = client.post(
        "/api/v1/referral/export",
        json={
            "formulation_title": "International Export Sample",
            "ingredients": ["Withania somnifera"],
            "intended_use": "medicinal",
            "jurisdiction": "International",
            "language": "en",
        },
    )
    assert r_intl.status_code == 200
    intl_body = r_intl.json()
    assert intl_body["jurisdiction"] == "international_overview"
    assert secret_a not in str(intl_body)
    assert secret_ing_a not in str(intl_body)

    conn = get_db_connection(test_db_path)
    try:
        all_audits = str(conn.execute("SELECT * FROM audit_events").fetchall())
        assert secret_a not in all_audits
        assert secret_ing_a not in all_audits

        # Two separate staff sessions: revoking A leaves B intact
        create_staff_user(conn, username="iso_staff_a", password=secret_pw, role="reviewer")
        create_staff_user(conn, username="iso_staff_b", password=secret_pw, role="admin")
    finally:
        conn.close()

    tok_a = client.post("/api/v1/auth/login", json={"username": "iso_staff_a", "password": secret_pw}).json()["access_token"]
    tok_b = client.post("/api/v1/auth/login", json={"username": "iso_staff_b", "password": secret_pw}).json()["access_token"]

    assert client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {tok_a}"}).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok_a}"}).status_code == 401
    me_b = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok_b}"})
    assert me_b.status_code == 200
    assert me_b.json()["username"] == "iso_staff_b"

    # Cleanup token B via helper check
    conn = get_db_connection(test_db_path)
    try:
        assert revoke_staff_session(conn, tok_b) is True
    finally:
        conn.close()
