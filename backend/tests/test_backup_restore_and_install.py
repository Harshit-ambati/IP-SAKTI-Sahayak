"""
Tests for Su-04 online SQLite backup/verify/restore tooling, restore rehearsal,
and local setup verification scripts.
"""

from contextlib import closing
import json
from pathlib import Path
import subprocess
import sys

import pytest

from app.audit import record_audit_event
from app.auth import authenticate_staff, create_staff_user, verify_staff_token
from app.db.activate_h02 import activate_h02
from app.db.backup_restore import backup_database, restore_database, verify_backup
from app.db.database import check_db_health, get_db_connection, init_database
from app.db.init_db import seed_fixtures, seed_real_corpus_if_available

REPO_ROOT = Path(__file__).resolve().parents[2]


def _build_populated_db(db_path: Path) -> tuple[str, tuple[str, ...]]:
    init_database(db_path)
    with closing(get_db_connection(db_path)) as conn:
        seed_fixtures(conn)
        seed_real_corpus_if_available(conn)
        activated = activate_h02(conn)
        create_staff_user(conn, username="bak_admin", password="BackupStrong!Pass1", role="admin")
        auth = authenticate_staff(conn, username="bak_admin", password="BackupStrong!Pass1")
        assert auth is not None
        raw_token, _ = auth
        record_audit_event(
            conn,
            request_id="SYNTH-BAK-REQ-1",
            route="direct_query",
            jurisdiction="India",
            evidence_ids=["PASS-002"],
            versions={"corpus": "t06"},
            status="answered",
        )
    return raw_token, activated


def test_backup_verify_and_atomic_restore_roundtrip(tmp_path: Path):
    src_db = tmp_path / "source.db"
    bak_db = tmp_path / "backups" / "snap.db"
    raw_token, activated = _build_populated_db(src_db)

    report = backup_database(src_db, bak_db)
    assert report.integrity_check == "ok"
    assert report.activated_real_passages == len(activated)
    manifest_text = Path(report.manifest_path).read_text(encoding="utf-8")
    assert "BackupStrong!Pass1" not in manifest_text
    assert raw_token not in manifest_text

    # Existing backup cannot be silently overwritten without overwrite=True
    with pytest.raises(FileExistsError):
        backup_database(src_db, bak_db)

    verified = verify_backup(bak_db)
    assert verified["verified"] is True
    assert verified["backup_sha256"] == report.backup_sha256

    # Refuses existing target without force=True
    with pytest.raises(FileExistsError):
        restore_database(bak_db, src_db, force=False)

    # Corrupt target DB, then restore atomically
    pre_snap = tmp_path / "backups" / "pre_corrupt.db"
    src_db.write_bytes(b"NOT_A_VALID_SQLITE_DB")
    assert check_db_health(src_db)["status"] == "error"

    restored = restore_database(bak_db, src_db, force=True, pre_backup_path=pre_snap)
    assert restored["restored"] is True
    assert restored["restored_sha256"] == report.backup_sha256
    assert pre_snap.read_bytes() == b"NOT_A_VALID_SQLITE_DB"

    with closing(get_db_connection(src_db)) as conn:
        assert verify_staff_token(conn, raw_token) is not None
        assert conn.execute(
            "SELECT count(*) FROM passages WHERE is_synthetic = 0 AND activated = 1"
        ).fetchone()[0] == 3
        assert conn.execute(
            "SELECT count(*) FROM passages WHERE is_synthetic = 0 AND activated = 0"
        ).fetchone()[0] >= 35
        assert conn.execute(
            "SELECT passage_id FROM passages_fts WHERE passages_fts MATCH 'traditional'"
        ).fetchone() is not None
        assert [r["request_id"] for r in conn.execute("SELECT request_id FROM audit_events").fetchall()] == ["SYNTH-BAK-REQ-1"]


def test_verify_and_restore_reject_tampered_backup_without_touching_target(tmp_path: Path):
    src_db = tmp_path / "live.db"
    bak_db = tmp_path / "bak.db"
    _build_populated_db(src_db)
    backup_database(src_db, bak_db)

    target_bytes_before = src_db.read_bytes()
    bak_db.write_bytes(b"TAMPERED_BYTES")

    with pytest.raises(ValueError, match="SHA-256"):
        verify_backup(bak_db)

    with pytest.raises(ValueError, match="SHA-256"):
        restore_database(bak_db, src_db, force=True)

    assert src_db.read_bytes() == target_bytes_before


def test_backup_restore_cli_roundtrip(tmp_path: Path):
    src_db = tmp_path / "cli_live.db"
    bak_db = tmp_path / "cli_snap.db"
    restored_db = tmp_path / "cli_restored.db"
    _build_populated_db(src_db)

    bak_out = subprocess.run(
        [sys.executable, "-B", "-m", "backend.app.db.backup_restore", "backup", "--db", str(src_db), "--output", str(bak_db), "--json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    bak_json = json.loads(bak_out.stdout)

    ver_out = subprocess.run(
        [sys.executable, "-B", "-m", "backend.app.db.backup_restore", "verify", "--backup", str(bak_db), "--json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(ver_out.stdout)["backup_sha256"] == bak_json["backup_sha256"]

    res_out = subprocess.run(
        [sys.executable, "-B", "-m", "backend.app.db.backup_restore", "restore", "--backup", str(bak_db), "--target", str(restored_db), "--json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    res_json = json.loads(res_out.stdout)
    assert res_json["restored"] is True
    assert res_json["restored_sha256"] == bak_json["backup_sha256"]


def test_install_local_check_and_isolated_db_bootstrap(tmp_path: Path):
    check_res = subprocess.run(
        [sys.executable, "-B", "scripts/install_local.py", "--check", "--json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    check_json = json.loads(check_res.stdout)
    assert check_json["ready"] is True
    assert check_json["fts5_supported"] is True
    assert check_json["privacy_posture"]["persistent_case_storage_enabled"] is False

    target_db = tmp_path / "fresh install.db"
    boot_res = subprocess.run(
        [sys.executable, "-B", "scripts/install_local.py", "--skip-install", "--db", str(target_db), "--json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    boot_json = json.loads(boot_res.stdout)
    assert boot_json["seeded_initial_corpus"] is True
    assert boot_json["activated_real_passages"] == 0
    assert boot_json["sources_total"] >= 25
    assert boot_json["health"]["has_fts_table"] is True


def test_rehearse_su04_restore_script_end_to_end():
    res = subprocess.run(
        [sys.executable, "-B", "scripts/rehearse_su04_restore.py", "--json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(res.stdout)
    assert payload["status"] == "PASS"
    assert payload["isolated_temp_mode"] is True
    assert payload["activated_h02"] == ["PASS-002", "PASS-003", "PASS-004"]
    assert payload["retention_audit_deleted"] == 1
    assert payload["retention_audit_remaining"] == 1
    assert payload["corrupted_health_status"] == "error"
    assert payload["backup_sha256"] == payload["restored_sha256"]
