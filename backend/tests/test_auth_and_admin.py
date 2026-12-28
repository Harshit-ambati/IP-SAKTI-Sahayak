"""
Staff authentication (bcrypt), revocable sessions, RBAC access checks,
and protected corpus administration tests (Task Su-03).
"""

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.api.routes.admin import compute_passage_digest
from app.auth import create_staff_user, hash_password, verify_password
from app.db.activate_h02 import APPROVED_DIGESTS
from app.db.database import get_db_connection
from app.db.migrate import run_migrations


def _create_user_and_login(
    client: TestClient,
    db_path: Path,
    *,
    username: str,
    password: str,
    role: str,
) -> str:
    conn = get_db_connection(db_path)
    try:
        create_staff_user(conn, username=username, password=password, role=role)
    finally:
        conn.close()

    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == username
    assert data["user"]["role"] == role
    assert "password_hash" not in str(data)
    return data["access_token"]


def test_password_hashing_uses_bcrypt_and_rejects_weak_inputs():
    pw_hash = hash_password("StrongPass!2026")
    assert pw_hash.startswith("$2")
    assert verify_password("StrongPass!2026", pw_hash) is True
    assert verify_password("WrongPass!2026", pw_hash) is False

    with pytest.raises(ValueError, match="at least 8"):
        hash_password("short")
    with pytest.raises(ValueError, match="72-byte"):
        hash_password("a" * 73)


def test_anonymous_visitors_denied_on_all_staff_and_admin_endpoints(client: TestClient):
    """Anonymous callers cannot inspect staged corpus, audit logs, or change activation."""
    for method, url, body in [
        ("GET", "/api/v1/auth/me", None),
        ("POST", "/api/v1/auth/logout", None),
        ("GET", "/api/v1/admin/sources", None),
        ("GET", "/api/v1/admin/passages", None),
        ("GET", "/api/v1/admin/passages/SYNTH-PASS-001/reviews", None),
        ("POST", "/api/v1/admin/passages/SYNTH-PASS-001/reviews", {"review_status": "approved"}),
        ("GET", "/api/v1/admin/audit-events", None),
        ("PATCH", "/api/v1/admin/sources/SYNTH-SRC-001/activation", {"verification_status": "verified", "activated": False}),
        ("PATCH", "/api/v1/admin/passages/SYNTH-PASS-001/review", {"review_status": "approved", "activated": False}),
    ]:
        resp = client.request(method, url, json=body)
        assert resp.status_code == 401, f"{method} {url} should deny anonymous access with 401"


def test_login_failures_and_revoked_or_expired_sessions_denied(client: TestClient, test_db_path: Path):
    conn = get_db_connection(test_db_path)
    try:
        create_staff_user(conn, username="su03_inactive", password="ValidPass!123", role="reviewer", is_active=False)
    finally:
        conn.close()

    bad_pw = client.post("/api/v1/auth/login", json={"username": "nonexistent_user", "password": "BadPassword!1"})
    assert bad_pw.status_code == 401

    inactive_login = client.post("/api/v1/auth/login", json={"username": "su03_inactive", "password": "ValidPass!123"})
    assert inactive_login.status_code == 401

    token = _create_user_and_login(
        client, test_db_path, username="su03_reviewer_sess", password="ReviewerPass!123", role="reviewer"
    )
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    # Logout must invalidate the token immediately
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.get("/api/v1/admin/sources", headers=headers).status_code == 401

    # Expired token must be rejected
    token2 = _create_user_and_login(
        client, test_db_path, username="su03_reviewer_exp", password="ReviewerPass!123", role="reviewer"
    )
    conn = get_db_connection(test_db_path)
    try:
        expired = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        conn.execute("UPDATE staff_sessions SET expires_at = ? WHERE user_id = (SELECT user_id FROM staff_users WHERE username = 'su03_reviewer_exp')", (expired,))
        conn.commit()
    finally:
        conn.close()
    assert client.get("/api/v1/admin/sources", headers={"Authorization": f"Bearer {token2}"}).status_code == 401


def test_rbac_reviewer_read_allowed_mutations_forbidden_admin_enforces_gates(
    client: TestClient, test_db_path: Path
):
    reviewer_tok = _create_user_and_login(
        client, test_db_path, username="su03_reviewer", password="ReviewerPass!123", role="reviewer"
    )
    admin_tok = _create_user_and_login(
        client, test_db_path, username="su03_admin", password="AdminPass!1234", role="admin"
    )
    rev_headers = {"Authorization": f"Bearer {reviewer_tok}"}
    adm_headers = {"Authorization": f"Bearer {admin_tok}"}

    conn = get_db_connection(test_db_path)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO sources (
                source_id, topic, authority, title, official_url, verification_status, is_synthetic, activated
            ) VALUES ('REAL-RBAC-01', 'patents', 'IP India', 'Patents Act 1970',
                      'https://ipindia.gov.in/patents.pdf', 'reviewed_pending', 0, 0)
            """
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO passages (
                passage_id, source_id, jurisdiction, authority, document_title, locator,
                paraphrased_content, source_url, source_type, review_status, is_synthetic, activated
            ) VALUES ('PASS-RBAC-01', 'REAL-RBAC-01', 'India', 'IP India', 'Patents Act 1970',
                      'Section 3(p)', 'Traditional knowledge exclusion under Section 3(p).',
                      'https://ipindia.gov.in/patents.pdf', 'statute', 'reviewed_t02_pending_activation', 0, 0)
            """
        )
        conn.commit()

        # Reviewer CAN inspect staged (activated=0) rows, while public API hides them
        assert client.get("/api/v1/passages/PASS-RBAC-01").status_code == 404
        staged_view = client.get("/api/v1/admin/passages?activated=false", headers=rev_headers)
        assert staged_view.status_code == 200
        assert any(p["passage_id"] == "PASS-RBAC-01" for p in staged_view.json()["items"])

        # Reviewer CANNOT mutate corpus or inspect audit-events (403 Forbidden)
        assert client.patch(
            "/api/v1/admin/sources/REAL-RBAC-01/activation",
            headers=rev_headers,
            json={"verification_status": "verified", "activated": True},
        ).status_code == 403
        assert client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=rev_headers,
            json={"review_status": "approved", "activated": True},
        ).status_code == 403
        assert client.get("/api/v1/admin/audit-events", headers=rev_headers).status_code == 403

        # Admin CANNOT promote synthetic fixture or unapproved/unactivated-parent passage (422)
        assert client.patch(
            "/api/v1/admin/passages/SYNTH-PASS-001/review",
            headers=adm_headers,
            json={"review_status": "approved", "activated": True},
        ).status_code == 422
        assert client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=adm_headers,
            json={"review_status": "approved", "activated": True},  # parent still activated=0
        ).status_code == 422
        assert client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=adm_headers,
            json={"review_status": "pending", "activated": True},
        ).status_code == 422

        # Admin activates parent source, then single-request activation MUST fail without independent review
        src_act = client.patch(
            "/api/v1/admin/sources/REAL-RBAC-01/activation",
            headers=adm_headers,
            json={"verification_status": "verified", "activated": True},
        )
        assert src_act.status_code == 200
        assert src_act.json()["activated"] is True

        no_review = client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=adm_headers,
            json={"review_status": "approved", "activated": True},
        )
        assert no_review.status_code == 422
        assert client.get("/api/v1/passages/PASS-RBAC-01").status_code == 404

        # Self-approval by the activating admin must still fail 422
        self_rev = client.post(
            "/api/v1/admin/passages/PASS-RBAC-01/reviews",
            headers=adm_headers,
            json={"review_status": "approved", "review_note": "Self review attempt"},
        )
        assert self_rev.status_code == 201
        self_act = client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=adm_headers,
            json={"review_status": "approved", "activated": True},
        )
        assert self_act.status_code == 422

        # Reviewer records independent approval pinned to current digest -> admin activation check still enforces digest & rejection guards
        rev_post = client.post(
            "/api/v1/admin/passages/PASS-RBAC-01/reviews",
            headers=rev_headers,
            json={"review_status": "approved", "review_note": "Verified against IP India statute PDF"},
        )
        assert rev_post.status_code == 201
        rev_digest = rev_post.json()["content_digest"]

        hist_resp = client.get("/api/v1/admin/passages/PASS-RBAC-01/reviews", headers=rev_headers)
        assert hist_resp.status_code == 200
        assert hist_resp.json()["current_digest"] == rev_digest
        assert hist_resp.json()["total"] >= 2

        # Mismatched expected_digest fails 422
        bad_digest_act = client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=adm_headers,
            json={"review_status": "approved", "activated": True, "expected_digest": "0" * 64},
        )
        assert bad_digest_act.status_code == 422

        # Modifying passage content invalidates the prior review digest
        conn.execute(
            "UPDATE passages SET paraphrased_content = ? WHERE passage_id = 'PASS-RBAC-01'",
            ("Modified traditional knowledge exclusion under Section 3(p).",),
        )
        conn.commit()
        stale_act = client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=adm_headers,
            json={"review_status": "approved", "activated": True},
        )
        assert stale_act.status_code == 422

        # Independent reviewer approves the updated content digest; admin activates with matching digest
        rev_post_2 = client.post(
            "/api/v1/admin/passages/PASS-RBAC-01/reviews",
            headers=rev_headers,
            json={"review_status": "approved", "review_note": "Re-verified after wording edit"},
        )
        assert rev_post_2.status_code == 201
        updated_digest = rev_post_2.json()["content_digest"]
        assert updated_digest != rev_digest

        pas_act = client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=adm_headers,
            json={"review_status": "approved", "activated": True, "expected_digest": updated_digest},
        )
        assert pas_act.status_code == 200
        assert pas_act.json()["activated"] is True
        assert client.get("/api/v1/passages/PASS-RBAC-01").status_code == 200

        # Quarantine (rejected) hides passage immediately and blocks reactivation until re-reviewed
        quarantine_resp = client.patch(
            "/api/v1/admin/passages/PASS-RBAC-01/review",
            headers=adm_headers,
            json={"review_status": "rejected", "activated": False, "review_note": "Needs correction"},
        )
        assert quarantine_resp.status_code == 200
        assert client.get("/api/v1/passages/PASS-RBAC-01").status_code == 404
        assert (
            client.patch(
                "/api/v1/admin/passages/PASS-RBAC-01/review",
                headers=adm_headers,
                json={"review_status": "approved", "activated": True},
            ).status_code
            == 422
        )

        # Reviewer re-approves after quarantine -> admin reactivates cleanly; parent deactivation quarantines child
        assert (
            client.post(
                "/api/v1/admin/passages/PASS-RBAC-01/reviews",
                headers=rev_headers,
                json={"review_status": "approved"},
            ).status_code
            == 201
        )
        assert (
            client.patch(
                "/api/v1/admin/passages/PASS-RBAC-01/review",
                headers=adm_headers,
                json={"review_status": "approved", "activated": True},
            ).status_code
            == 200
        )
        assert client.get("/api/v1/passages/PASS-RBAC-01").status_code == 200

        # Deactivating parent source quarantines child passage immediately from public lookup
        src_deact = client.patch(
            "/api/v1/admin/sources/REAL-RBAC-01/activation",
            headers=adm_headers,
            json={"verification_status": "superseded", "activated": False},
        )
        assert src_deact.status_code == 200
        assert client.get("/api/v1/passages/PASS-RBAC-01").status_code == 404

        # Admin can read privacy-preserving audit events cleanly (even with nested answer evidence_ids)
        client.post("/api/v1/answer", json={"query": "Is traditional knowledge patentable in India?", "jurisdiction": "India", "language": "en"})
        audit_resp = client.get("/api/v1/admin/audit-events", headers=adm_headers)
        assert audit_resp.status_code == 200
        assert audit_resp.json()["total"] >= 1
    finally:
        conn.execute("DELETE FROM passage_reviews WHERE passage_id = 'PASS-RBAC-01'")
        conn.execute("DELETE FROM passages WHERE passage_id = 'PASS-RBAC-01'")
        conn.execute("DELETE FROM sources WHERE source_id = 'REAL-RBAC-01'")
        conn.commit()
        conn.close()


def test_compute_passage_digest_matches_h02_approved_digests():
    csv_path = Path(__file__).resolve().parents[2] / "data" / "corpus" / "passages.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows_by_id = {row["passage_id"]: row for row in csv.DictReader(handle)}

    for passage_id, expected in APPROVED_DIGESTS.items():
        row = rows_by_id[passage_id]
        actual = compute_passage_digest(
            row["source_id"],
            row["jurisdiction"],
            row["document_title"],
            row["locator"],
            row["paraphrased_content"],
            row["source_url"],
        )
        assert actual == expected


def test_migration_creates_staff_tables_on_legacy_db(tmp_path: Path):
    legacy = tmp_path / "legacy_pre_su03.db"
    conn = get_db_connection(legacy)
    conn.execute("CREATE TABLE sources (source_id TEXT PRIMARY KEY, is_synthetic INTEGER DEFAULT 0);")
    conn.execute("CREATE TABLE passages (passage_id TEXT PRIMARY KEY, source_id TEXT, is_synthetic INTEGER DEFAULT 0);")
    conn.commit()
    conn.close()

    run_migrations(legacy)
    conn = get_db_connection(legacy)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    conn.close()
    assert "staff_users" in tables
    assert "staff_sessions" in tables
    assert "passage_reviews" in tables
