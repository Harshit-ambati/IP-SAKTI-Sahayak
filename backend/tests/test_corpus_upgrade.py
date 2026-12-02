"""Verify a staged database can pick up the reviewed H-02 corrections in place."""

import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from backend.app.db.activate_h02 import LEGACY_URLS, activate_h02
from backend.app.db.init_db import seed_real_corpus_if_available
from backend.app.provision_lookup import lookup


ROOT = Path(__file__).resolve().parents[2]


def stage_legacy_corpus(conn):
    conn.executescript((ROOT / "backend/app/db/schema.sql").read_text(encoding="utf-8"))
    seed_real_corpus_if_available(conn)
    with conn:
        for source_id, url in LEGACY_URLS.items():
            conn.execute("UPDATE sources SET official_url = ? WHERE source_id = ?", (url, source_id))
            conn.execute("UPDATE passages SET source_url = ? WHERE source_id = ?", (url, source_id))
        conn.execute(
            """
            UPDATE passages SET paraphrased_content = replace(paraphrased_content,
                'requires the Schedule E logo on the front of the pack.',
                'mandates front-of-pack display of the official Ayurveda Aahara logo on the principal display panel.')
            WHERE passage_id = 'PASS-004'
            """
        )
        conn.execute("UPDATE sources SET activated = 1 WHERE source_id = 'REAL-003'")
        conn.execute("UPDATE passages SET activated = 1, review_status = 'approved' WHERE passage_id = 'PASS-004'")
        conn.execute("""
            INSERT INTO audit_events VALUES (
                'audit-old', 'request-old', '2026-11-27T00:00:00Z', 'direct_query',
                'India', '[]', '{}', 'abstained'
            )
            """)


def test_cli_upgrades_known_legacy_database_without_reseeding(tmp_path):
    path = tmp_path / "existing corpus.sqlite"
    with closing(sqlite3.connect(path)) as conn:
        stage_legacy_corpus(conn)
        with pytest.raises(ValueError, match="differs from the reviewed"):
            activate_h02(conn)
        audit_before = conn.execute("SELECT * FROM audit_events").fetchall()
        unrelated_before = conn.execute("SELECT * FROM passages WHERE passage_id = 'PASS-015'").fetchone()

    command = [
        sys.executable, "-B", "-m", "backend.app.db.activate_h02",
        "--db", str(path), "--upgrade",
    ]
    for _ in range(2):
        subprocess.run(command, cwd=ROOT, capture_output=True, check=True)

    with closing(sqlite3.connect(path)) as conn:
        assert conn.execute("SELECT * FROM audit_events").fetchall() == audit_before
        assert conn.execute("SELECT * FROM passages WHERE passage_id = 'PASS-015'").fetchone() == unrelated_before
        assert conn.execute(
            "SELECT passage_id FROM passages WHERE activated = 1 AND is_synthetic = 0 ORDER BY passage_id"
        ).fetchall() == [("PASS-002",), ("PASS-003",), ("PASS-004",)]
        assert conn.execute(
            "SELECT p.activated, p.review_status, p.source_url = s.official_url "
            "FROM passages p JOIN sources s USING (source_id) WHERE p.passage_id = 'PASS-037'"
        ).fetchone() == (0, "reviewed_t03_pending_activation", 1)
        result = lookup(conn, "India", "Schedule E logo")
        assert result["status"] == "answered"
        assert result["claims"][0]["evidence_ids"] == ["PASS-004"]
        assert "principal display panel" not in result["claims"][0]["text"]
        assert result["evidence"][0]["source_url"] not in LEGACY_URLS.values()


def test_upgrade_rolls_back_when_a_legacy_passage_was_edited():
    with closing(sqlite3.connect(":memory:")) as conn:
        stage_legacy_corpus(conn)
        with conn:
            conn.execute("UPDATE passages SET locator = 'Local edit' WHERE passage_id = 'PASS-004'")
        before = conn.execute("SELECT * FROM passages ORDER BY passage_id").fetchall()
        with pytest.raises(ValueError, match="PASS-004.*known H-02 versions"):
            activate_h02(conn, upgrade=True)
        assert conn.execute("SELECT * FROM passages ORDER BY passage_id").fetchall() == before
        assert conn.execute(
            "SELECT official_url FROM sources WHERE source_id = 'REAL-001'"
        ).fetchone() == (LEGACY_URLS["REAL-001"],)
