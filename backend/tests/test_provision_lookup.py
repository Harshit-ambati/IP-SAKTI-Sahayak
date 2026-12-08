"""Exercise the H-02 lookup with staged corpus data and isolated test records."""

import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.database import get_db, get_db_connection
from app.main import app
from backend.app.db.activate_h02 import activate_h02
from backend.app.db.init_db import seed_fixtures, seed_real_corpus_if_available
from backend.app.provision_lookup import bind_claim, lookup, retrieve_provisions


ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "backend/app/db/schema.sql"


def test_staged_corpus_abstains_through_cli(tmp_path):
    database = tmp_path / "staged corpus.sqlite"
    with closing(sqlite3.connect(database)) as conn:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        seed_fixtures(conn)
        seed_real_corpus_if_available(conn)
        assert conn.execute(
            "SELECT is_synthetic, activated FROM passages WHERE passage_id = 'PASS-002'"
        ).fetchone() == (0, 0)
    run = subprocess.run(
        [sys.executable, "-B", "-m", "backend.app.provision_lookup", "--db",
         str(database), "--jurisdiction", "India", "PASS-002"],
        cwd=ROOT, capture_output=True, check=True, text=True,
    )
    result = json.loads(run.stdout)
    assert result["status"] == "abstained"
    assert result["claims"] == result["evidence"] == []
    assert "No approved, active evidence" in result["limitations"][0]


def test_lookup_keeps_provision_locator_and_excludes_ineligible_records():
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        conn.executemany(
            """
            INSERT INTO sources (
                source_id, topic, authority, title, official_url, verification_status, activated, is_synthetic
            ) VALUES (?, 'test', 'Test only', 'Fixture', 'https://example.invalid/fixture', 'fixture', ?, ?)
            """,
            [("ACTIVE", 1, 0), ("INACTIVE", 0, 0), ("SYNTHETIC", 1, 1)],
        )
        conn.executemany(
            """
            INSERT INTO passages (
                passage_id, source_id, jurisdiction, authority, document_title, locator,
                paraphrased_content, source_url, review_status, activated, is_synthetic
            ) VALUES (?, ?, ?, 'Test only', 'Fixture', 'Clause 7',
                      'The library opens at nine.', 'https://example.invalid/fixture', ?, ?, ?)
            """,
            [
                ("PASS-901", "ACTIVE", "India", "approved", 1, 0),
                ("PASS-902", "ACTIVE", "International", "approved", 1, 0),
                ("PASS-903", "ACTIVE", "India", "pending", 1, 0),
                ("PASS-904", "ACTIVE", "India", "approved", 0, 0),
                ("PASS-905", "INACTIVE", "India", "approved", 1, 0),
                ("PASS-906", "SYNTHETIC", "India", "approved", 1, 0),
                ("PASS-907", "ACTIVE", "India", "approved", 1, 1),
            ],
        )

        response = lookup(conn, "India", "library opens")
        assert response["status"] == "answered"
        assert response["claims"] == [
            {"text": "The library opens at nine.", "evidence_ids": ["PASS-901"]}
        ]
        evidence, = response["evidence"]
        assert evidence["passage_id"] == "PASS-901"
        assert evidence["locator"] == "Clause 7"
        assert evidence["source_url"] == "https://example.invalid/fixture"
        assert evidence["corpus_version"] == response["corpus_version"]
        assert lookup(conn, "international_overview", "library opens")["claims"][0][
            "evidence_ids"
        ] == ["PASS-902"]
        assert lookup(conn, "India", "PASS-902")["status"] == "abstained"
        assert lookup(conn, "India", 'unrelated" OR "library')["status"] == "abstained"

        conn.execute("UPDATE passages SET review_status = 'approved' WHERE passage_id = 'PASS-903'")
        assert lookup(conn, "India", "library opens")["status"] == "clarify"
        assert lookup(conn, "India", "pass-901")["status"] == "answered"


def test_reviewed_corpus_activation_and_http_citation_round_trip(tmp_path, monkeypatch):
    database = tmp_path / "h02.sqlite"
    with closing(sqlite3.connect(database)) as conn:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        seed_real_corpus_if_available(conn)

    def db_override():
        with closing(get_db_connection(database)) as conn:
            yield conn

    monkeypatch.setitem(app.dependency_overrides, get_db, db_override)
    with closing(TestClient(app)) as client:
        def post(phrase, jurisdiction="India"):
            response = client.post(
                "/api/v1/provisions/lookup", json={"jurisdiction": jurisdiction, "phrase": phrase}
            )
            assert response.status_code == 200
            return response.json()

        assert post("PASS-002")["status"] == "abstained"
        assert client.get("/api/v1/passages/PASS-002").status_code == 404
        assert client.post(
            "/api/v1/provisions/lookup", json={"jurisdiction": "India", "phrase": "   "}
        ).status_code == 422

        subprocess.run(
            [sys.executable, "-B", "-m", "backend.app.db.activate_h02", "--db", str(database)],
            cwd=ROOT, capture_output=True, check=True,
        )

        for phrase, passage_id, locator in [
            ("traditional knowledge", "PASS-002", "Section 3(p)"),
            ("Schedule A", "PASS-003", "Regulation 2(b) & Regulation 3(4)"),
            ("prevent, treat or cure", "PASS-004", "Regulation 8 & Regulation 13(a)"),
        ]:
            result = post(phrase)
            assert result == {**post(passage_id), "request_id": result["request_id"]}
            assert result["status"] == "answered"
            assert result["claims"][0]["evidence_ids"] == [passage_id]
            citation, = result["evidence"]
            assert citation["locator"] == locator
            passage = client.get(f"/api/v1/passages/{passage_id}")
            assert passage.status_code == 200
            assert passage.json()["source_url"] == citation["source_url"]
            assert passage.json()["locator"] == locator
            source = client.get(f"/api/v1/sources/{citation['source_id']}")
            assert source.status_code == 200
            assert source.json()["official_url"] == citation["source_url"]

        assert post("PASS-015")["status"] == "abstained"
        assert post("PASS-002", "international_overview")["status"] == "abstained"
        assert client.get("/api/v1/passages/PASS-003").json()["review_status"] == "approved"
        assert client.get("/api/v1/passages/PASS-024").status_code == 404


def test_activation_rolls_back_if_reviewed_record_changes():
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        seed_real_corpus_if_available(conn)
        with conn:
            conn.execute("UPDATE passages SET locator = 'changed' WHERE passage_id = 'PASS-004'")

        with pytest.raises(ValueError, match="PASS-004 differs from the reviewed"):
            activate_h02(conn)

        assert conn.execute("SELECT count(*) FROM passages WHERE activated = 1").fetchone() == (0,)
        assert conn.execute("SELECT count(*) FROM sources WHERE activated = 1").fetchone() == (0,)


def test_h03_semantic_suggestions_cannot_become_claims(monkeypatch, tmp_path):
    from app.api.routes import provisions

    class TestEncoder:
        def encode(self, texts):
            return [(1.0, 0.0)] * len(texts)

        def encode_passages(self, texts):
            return self.encode(texts)

    path = tmp_path / "h03.sqlite"
    with closing(get_db_connection(path)) as conn:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        seed_real_corpus_if_available(conn)
        activate_h02(conn)
        with conn:
            conn.execute("UPDATE passages SET review_status = 'stale' WHERE passage_id = 'PASS-003'")
            conn.execute("UPDATE sources SET verification_status = 'superseded' WHERE source_id = 'REAL-001'")

        eligible, matches, _ = retrieve_provisions(conn, "India", "PASS-004")
        text = matches[0]["paraphrased_content"]
        assert [row["passage_id"] for row in eligible] == ["PASS-004"]
        assert bind_claim("A product is guaranteed approval.", "PASS-004", matches, "India", "test") is None
        assert bind_claim(text, "PASS-999", matches, "India", "test") is None
        assert bind_claim(text, "PASS-004", matches, "international_overview", "test") is None

    def db_override():
        with closing(get_db_connection(path)) as conn:
            yield conn

    monkeypatch.setitem(app.dependency_overrides, get_db, db_override)
    monkeypatch.setenv("IPSAKTI_EMBEDDER_DIR", str(tmp_path))
    monkeypatch.setattr(provisions, "load_encoder", lambda _: TestEncoder())
    with closing(TestClient(app)) as client:
        def post(phrase, jurisdiction="India", **options):
            response = client.post(
                "/api/v1/provisions/lookup",
                json={"jurisdiction": jurisdiction, "phrase": phrase, "mode": "hybrid", **options},
            )
            assert response.status_code == 200
            return response.json()

        suggestion = post("restrictions on saying food can cure an illness")
        assert suggestion["status"] == "clarify"
        assert "PASS-004" in suggestion["limitations"][0]
        assert "PASS-002" not in suggestion["limitations"][0]
        assert "PASS-003" not in suggestion["limitations"][0]
        assert suggestion["claims"] == suggestion["evidence"] == []
        assert post("PASS-999")["status"] == "abstained"
        assert post("PASS-004", "international_overview")["status"] == "abstained"
        assert post("PASS-004", missing_facts=True)["status"] == "clarify"
        assert post("PASS-004", conflicting_facts=True)["status"] == "referral"
        assert post("PASS-004")["status"] == "answered"

        with closing(get_db_connection(path)) as conn, conn:
            conn.execute(
                """
                INSERT INTO passages (
                    passage_id, source_id, jurisdiction, authority, document_title, locator,
                    paraphrased_content, source_url, review_status, activated
                )
                SELECT 'PASS-904', source_id, jurisdiction, authority, document_title, locator,
                       'Fixture text for a conflicting provision record.', source_url, 'approved', 1
                FROM passages WHERE passage_id = 'PASS-004'
                """
            )
        conflict = post("PASS-004")
        assert conflict["status"] == "referral"
        assert conflict["claims"] == conflict["evidence"] == []
