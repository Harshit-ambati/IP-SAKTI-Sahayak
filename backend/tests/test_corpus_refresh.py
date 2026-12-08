"""
Tests for versioned, manifest-driven SQLite corpus refresh/migration (Issue #35).

Covers:
- Preserving unchanged approved+activated evidence (`activate_h02 --upgrade` + H-02 batch)
- Staging new and materially changed records (`activated=0`, withheld until reviewed)
- Explicit quarantine & withdrawal handling without deleting audit/FK history
- Atomic transaction rollback on SHA-256 mismatch, version mismatch, invalid CSV status/URL
- FTS5 search index consistency and live provision_lookup / QueryAdapter visibility
"""

import csv
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from backend.app.adapters.query_adapter import SQLiteFTS5QueryAdapter
from backend.app.db.activate_h02 import LEGACY_URLS, REVIEWED_FIELDS, _digest, activate_h02
from backend.app.db.corpus_refresh import (
    CorpusRefreshError,
    refresh_corpus_from_manifest,
    sha256_canonical_text,
)
from backend.app.db.init_db import seed_fixtures, seed_real_corpus_if_available
from backend.app.models.schemas import AnswerRequest, AnswerStatusEnum, JurisdictionEnum, LanguageEnum
from backend.app.provision_lookup import lookup

ROOT = Path(__file__).resolve().parents[2]
DOC_HEADERS = [
    "source_id", "topic", "authority", "title", "official_url",
    "format", "role", "priority", "verification_status", "review_note",
]
PASSAGE_HEADERS = [
    "passage_id", "source_id", "jurisdiction", "authority", "document_title",
    "locator", "paraphrased_content", "source_url", "source_type",
    "review_status", "review_note",
]


def _write_csv(path: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in headers})


def _build_manifest_bundle(
    bundle_dir: Path,
    *,
    corpus_version: str,
    docs: list[dict[str, str]],
    passages: list[dict[str, str]],
    quarantine_rows: list[dict[str, str]] = (),
    include_h02_digests: bool = True,
) -> Path:
    corpus_dir = bundle_dir / "data" / "corpus"
    docs_path = corpus_dir / "documents.csv"
    passages_path = corpus_dir / "passages.csv"
    _write_csv(docs_path, DOC_HEADERS, docs)
    _write_csv(passages_path, PASSAGE_HEADERS, passages)

    artifacts = {
        "data/corpus/documents.csv": sha256_canonical_text(docs_path),
        "data/corpus/passages.csv": sha256_canonical_text(passages_path),
    }

    if quarantine_rows:
        q_path = corpus_dir / "quarantine_registry.csv"
        _write_csv(
            q_path,
            ["record_id", "record_type", "source_id", "answer_index_policy"],
            list(quarantine_rows),
        )
        artifacts["data/corpus/quarantine_registry.csv"] = sha256_canonical_text(q_path)

    manifest: dict = {
        "corpus_version": corpus_version,
        "artifact_byte_normalization": "utf-8-lf",
        "counts": {
            "total_sources": len(docs),
            "total_passages": len(passages),
        },
        "artifact_sha256": artifacts,
        "sources": [
            {
                "source_id": d["source_id"],
                "jurisdiction": "International" if d["topic"] == "international_treaty" else "India",
                "activation_status": d["verification_status"],
                "official_url": d["official_url"],
            }
            for d in docs
        ],
    }

    if include_h02_digests:
        by_pid = {p["passage_id"]: p for p in passages}
        h02_map = {}
        for pid in ("PASS-002", "PASS-003", "PASS-004"):
            if pid in by_pid:
                h02_map[pid] = _digest(by_pid[pid][f] for f in REVIEWED_FIELDS)
        if h02_map:
            manifest["h02_approved_passage_record_digests"] = h02_map

    manifest_path = corpus_dir / "corpus_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest_path


def _load_current_repo_docs_and_passages() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    with (ROOT / "data" / "corpus" / "documents.csv").open(encoding="utf-8", newline="") as f:
        docs = list(csv.DictReader(f))
    with (ROOT / "data" / "corpus" / "passages.csv").open(encoding="utf-8", newline="") as f:
        passages = list(csv.DictReader(f))
    return docs, passages


def _stage_existing_h02_database(db_path: Path) -> None:
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript((ROOT / "backend" / "app" / "db" / "schema.sql").read_text(encoding="utf-8"))
        seed_fixtures(conn)
        seed_real_corpus_if_available(conn)
        activate_h02(conn, upgrade=False)
        with conn:
            # Pre-existing audit record and unrelated custom source must survive refresh untouched
            conn.execute(
                """
                INSERT INTO audit_events VALUES (
                    'audit-keep-1', 'req-keep-1', '2026-12-01T00:00:00Z',
                    'direct_query', 'India', '["PASS-002"]', '{}', 'answered'
                )
                """
            )
            # Simulate a previously approved sibling passage whose text changes in next manifest
            conn.execute(
                "UPDATE passages SET activated = 1, review_status = 'approved' WHERE passage_id = 'PASS-015'"
            )
            conn.execute(
                "UPDATE sources SET activated = 1 WHERE source_id = 'REAL-008'"
            )
            conn.execute(
                """
                INSERT INTO sources (
                    source_id, topic, authority, title, official_url,
                    verification_status, review_note, is_synthetic, activated
                ) VALUES (
                    'CUSTOM-SRC-1', 'patents', 'Internal Review', 'Unrelated Local Source',
                    'https://example.org/custom', 'verified', 'Unrelated local row', 0, 1
                )
                """
            )
            conn.execute(
                """
                INSERT INTO passages (
                    passage_id, source_id, jurisdiction, authority, document_title, locator,
                    paraphrased_content, source_url, source_type, review_status, review_note,
                    is_synthetic, activated
                ) VALUES (
                    'CUSTOM-PASS-1', 'CUSTOM-SRC-1', 'India', 'Internal Review',
                    'Unrelated Local Source', 'Note 1', 'Local unrelated text.',
                    'https://example.org/custom', 'statute', 'approved', 'Unrelated', 0, 1
                )
                """
            )
            # Simulate an older corpus row later withdrawn in the refreshed manifest
            conn.execute(
                """
                INSERT INTO sources (
                    source_id, topic, authority, title, official_url,
                    verification_status, review_note, is_synthetic, activated
                ) VALUES (
                    'REAL-099', 'biodiversity', 'NBA', 'Deprecated Legacy Order',
                    'https://nbaindia.nic.in/legacy.pdf', 'verified', 'Legacy active', 0, 1
                )
                """
            )
            conn.execute(
                """
                INSERT INTO passages (
                    passage_id, source_id, jurisdiction, authority, document_title, locator,
                    paraphrased_content, source_url, source_type, review_status, review_note,
                    is_synthetic, activated
                ) VALUES (
                    'PASS-099', 'REAL-099', 'India', 'NBA', 'Deprecated Legacy Order', 'Section 99',
                    'Legacy withdrawn biodiversity rule.', 'https://nbaindia.nic.in/legacy.pdf',
                    'statute', 'approved', 'Old approved text', 0, 1
                )
                """
            )


def test_corpus_refresh_preserves_unchanged_stages_changed_withdraws_removed_and_keeps_fts5(tmp_path: Path):
    db_path = tmp_path / "existing.sqlite"
    _stage_existing_h02_database(db_path)

    docs, passages = _load_current_repo_docs_and_passages()
    for d in docs:
        d["verification_status"] = "reviewed_t04_pending_activation"
        if d["source_id"] in ("REAL-001", "REAL-003"):
            d["review_note"] = "Re-verified HTTP 200 SHA-256 recorded 2026-12-02"
        elif d["source_id"] == "REAL-002":
            d["official_url"] = "https://cdsco.gov.in/verified-dc-act-1940.pdf"
        elif d["source_id"] == "REAL-015":
            d["verification_status"] = "omitted_superseded_gsr360e"

    # Append a brand-new source and passage not yet in data/corpus/
    docs.append({
        "source_id": "REAL-901",
        "topic": "biodiversity",
        "authority": "National Biodiversity Authority",
        "title": "Synthetic 2026 Biodiversity Supplement",
        "official_url": "https://nbaindia.nic.in/sites/default/files/2026-07/GNABSREG_2025.pdf",
        "format": "pdf",
        "role": "primary",
        "priority": "required",
        "verification_status": "reviewed_t04_pending_activation",
        "review_note": "New staged supplement source",
    })

    for p in passages:
        if p["source_id"] == "REAL-002":
            p["source_url"] = "https://cdsco.gov.in/verified-dc-act-1940.pdf"
        if p["passage_id"] == "PASS-015":
            p["paraphrased_content"] = "Updated Section 6(1) Form 7 biological approval rule."
            p["review_status"] = "reviewed_t04_pending_activation"
        elif p["passage_id"] == "PASS-029":
            p["review_status"] = "omitted_superseded_gsr360e"
        elif p["passage_id"] == "PASS-001":
            p["review_status"] = "preliminary_out_of_scope_for_formulation"
        elif p["passage_id"] not in ("PASS-002", "PASS-003", "PASS-004"):
            p["review_status"] = "reviewed_t04_pending_activation"

    passages.append({
        "passage_id": "PASS-901",
        "source_id": "REAL-901",
        "jurisdiction": "India",
        "authority": "National Biodiversity Authority",
        "document_title": "Synthetic 2026 Biodiversity Supplement",
        "locator": "Supplement Clause 4(1)",
        "paraphrased_content": "Synthetic 2026 Biodiversity Supplement turnover thresholds await formal review.",
        "source_url": "https://nbaindia.nic.in/sites/default/files/2026-07/GNABSREG_2025.pdf",
        "source_type": "regulation",
        "review_status": "reviewed_t04_pending_activation",
        "review_note": "New staged supplement passage",
    })

    manifest_path = _build_manifest_bundle(
        tmp_path / "bundle",
        corpus_version="t04-baseline-v1.1",
        docs=docs,
        passages=passages,
        quarantine_rows=[
            {
                "record_id": "PASS-029",
                "record_type": "passage",
                "source_id": "REAL-015",
                "answer_index_policy": "exclude_from_active_index_pending_verification",
            }
        ],
    )

    # Dry-run leaves DB untouched
    dry_cmd = [
        sys.executable, "-B", "-m", "backend.app.db.corpus_refresh",
        "--db", str(db_path), "--manifest", str(manifest_path), "--dry-run", "--json",
    ]
    dry_out = json.loads(subprocess.run(dry_cmd, cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    assert dry_out["dry_run"] is True
    assert "PASS-002" in dry_out["preserved_approved_passages"]
    assert "PASS-015" in dry_out["changed_passages"]
    assert "PASS-901" in dry_out["staged_passages"]
    assert "PASS-099" in dry_out["withdrawn_passages"]
    with closing(sqlite3.connect(db_path)) as conn:
        assert conn.execute("SELECT activated FROM passages WHERE passage_id = 'PASS-099'").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM passages WHERE passage_id = 'PASS-901'").fetchone()[0] == 0

    # Real run is repeatable (run twice via CLI)
    apply_cmd = [
        sys.executable, "-B", "-m", "backend.app.db.corpus_refresh",
        "--db", str(db_path), "--manifest", str(manifest_path),
        "--expected-version", "t04-baseline-v1.1", "--json",
    ]
    run1 = json.loads(subprocess.run(apply_cmd, cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    run2 = json.loads(subprocess.run(apply_cmd, cwd=ROOT, capture_output=True, text=True, check=True).stdout)

    assert set(run1["preserved_approved_passages"]) == {"PASS-002", "PASS-003", "PASS-004"}
    assert "PASS-015" in run1["changed_passages"]
    assert "PASS-901" in run1["staged_passages"]
    assert "REAL-099" in run1["withdrawn_sources"]
    assert "PASS-099" in run1["withdrawn_passages"]
    assert "PASS-029" in run1["quarantined_passages"]
    assert run1["rejected_ids"] == []

    # Repeatability: second run detects unchanged state cleanly
    assert run2["previous_version"] == "t04-baseline-v1.1"
    assert run2["changed_passages"] == []
    assert run2["withdrawn_sources"] == []
    assert run2["withdrawn_passages"] == []
    assert set(run2["preserved_approved_passages"]) == {"PASS-002", "PASS-003", "PASS-004"}

    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        # Audit log, synthetic fixtures, and unrelated non-corpus rows preserved untouched
        assert conn.execute("SELECT count(*) FROM audit_events WHERE audit_id = 'audit-keep-1'").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM passages WHERE is_synthetic = 1 AND activated = 1").fetchone()[0] > 0
        assert conn.execute("SELECT activated, review_status FROM passages WHERE passage_id = 'CUSTOM-PASS-1'").fetchone()[:] == (1, "approved")

        # Unchanged approved H-02 passages remain visible in both lookup and QueryAdapter
        lookup_ok = lookup(conn, "India", "PASS-002")
        assert lookup_ok["status"] == "answered"
        assert lookup_ok["claims"][0]["evidence_ids"] == ["PASS-002"]

        adapter = SQLiteFTS5QueryAdapter(conn)
        ans_ok = adapter.generate_answer(
            AnswerRequest(
                query="Is traditional knowledge patentable under Section 3(p)?",
                jurisdiction=JurisdictionEnum.INDIA,
                language=LanguageEnum.EN,
            ),
            require_approved_evidence=True,
        )
        assert ans_ok.status == AnswerStatusEnum.ANSWERED
        assert any(p.passage_id == "PASS-002" for p in ans_ok.evidence)

        # Changed PASS-015, new PASS-901, quarantined PASS-029, and withdrawn PASS-099 are withheld!
        for pid in ("PASS-015", "PASS-901", "PASS-029", "PASS-099"):
            row = conn.execute("SELECT activated, review_status FROM passages WHERE passage_id = ?", (pid,)).fetchone()
            assert row["activated"] == 0
            assert lookup(conn, "India", pid)["status"] == "abstained"
        assert conn.execute("SELECT review_status FROM passages WHERE passage_id = 'PASS-099'").fetchone()[0] == "withdrawn"

        # FTS5 index consistency: after explicitly approving new PASS-901, it resolves immediately via FTS5
        with conn:
            conn.execute("UPDATE sources SET activated = 1 WHERE source_id = 'REAL-901'")
            conn.execute(
                "UPDATE passages SET activated = 1, review_status = 'approved' WHERE passage_id = 'PASS-901'"
            )
        ans_new = lookup(conn, "India", "2026 Biodiversity Supplement")
        assert ans_new["status"] == "answered"
        assert ans_new["claims"][0]["evidence_ids"] == ["PASS-901"]


def test_corpus_refresh_rolls_back_on_digest_mismatch_or_rejected_records(tmp_path: Path):
    db_path = tmp_path / "existing.sqlite"
    _stage_existing_h02_database(db_path)

    docs, passages = _load_current_repo_docs_and_passages()
    manifest_path = _build_manifest_bundle(
        tmp_path / "bundle_bad_sha",
        corpus_version="t04-baseline-v1.1",
        docs=docs,
        passages=passages,
    )
    # Tamper with passages.csv after manifest checksum generation
    passages_file = tmp_path / "bundle_bad_sha" / "data" / "corpus" / "passages.csv"
    passages_file.write_text(passages_file.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    with closing(sqlite3.connect(db_path)) as conn:
        before = conn.execute("SELECT * FROM passages ORDER BY passage_id").fetchall()
        with pytest.raises(CorpusRefreshError) as exc_info:
            refresh_corpus_from_manifest(conn, manifest_path)
        assert "data/corpus/passages.csv" in exc_info.value.rejected_ids
        assert conn.execute("SELECT * FROM passages ORDER BY passage_id").fetchall() == before

    # Attempt to inject direct 'approved' review_status or non-HTTPS URL for staged passage in CSV -> rejected & rolled back
    bad_docs = list(docs) + [{
        "source_id": "REAL-900",
        "topic": "patents",
        "authority": "IP India",
        "title": "Suspicious Unreviewed Source",
        "official_url": "http://insecure.example.invalid/doc.pdf",
        "verification_status": "pending",
    }]
    bad_passages = list(passages) + [{
        "passage_id": "PASS-900",
        "source_id": "REAL-900",
        "jurisdiction": "India",
        "authority": "IP India",
        "document_title": "Suspicious Unreviewed Source",
        "locator": "Section 900",
        "paraphrased_content": "Unreviewed claim trying to bypass activation.",
        "source_url": "http://insecure.example.invalid/doc.pdf",
        "source_type": "statute",
        "review_status": "approved",
    }]
    bad_manifest = _build_manifest_bundle(
        tmp_path / "bundle_bad_status",
        corpus_version="t04-baseline-v1.2",
        docs=bad_docs,
        passages=bad_passages,
    )
    with closing(sqlite3.connect(db_path)) as conn:
        before = conn.execute("SELECT * FROM passages ORDER BY passage_id").fetchall()
        with pytest.raises(CorpusRefreshError) as exc_info:
            refresh_corpus_from_manifest(conn, bad_manifest)
        assert "REAL-900" in exc_info.value.rejected_ids
        assert "PASS-900" in exc_info.value.rejected_ids
        assert conn.execute("SELECT * FROM passages ORDER BY passage_id").fetchall() == before
        assert conn.execute("SELECT count(*) FROM passages WHERE passage_id = 'PASS-900'").fetchone()[0] == 0


def test_corpus_refresh_demotes_children_when_parent_source_materially_changes(tmp_path: Path):
    db_path = tmp_path / "existing.sqlite"
    _stage_existing_h02_database(db_path)

    docs, passages = _load_current_repo_docs_and_passages()
    for d in docs:
        d["verification_status"] = "reviewed_t04_pending_activation"
        if d["source_id"] == "REAL-001":
            d["title"] = "The Patents Act 1970 (Amended Edition)"
    for p in passages:
        p["review_status"] = "reviewed_t04_pending_activation"

    manifest_path = _build_manifest_bundle(
        tmp_path / "bundle_parent_change",
        corpus_version="t04-baseline-v1.2",
        docs=docs,
        passages=passages,
        include_h02_digests=False,
    )
    with closing(sqlite3.connect(db_path)) as conn:
        report = refresh_corpus_from_manifest(conn, manifest_path)
        assert "REAL-001" in report.changed_sources
        assert "PASS-002" in report.changed_passages
        assert "PASS-002" not in report.preserved_approved_passages
        # PASS-003/004 under untouched REAL-003 and PASS-015 under REAL-008 stay approved
        assert set(report.preserved_approved_passages) == {"PASS-003", "PASS-004", "PASS-015"}
        assert conn.execute("SELECT activated FROM passages WHERE passage_id = 'PASS-002'").fetchone()[0] == 0
        assert lookup(conn, "India", "PASS-002")["status"] == "abstained"


def test_corpus_refresh_interoperates_with_legacy_h02_upgrade_and_version_check(tmp_path: Path):
    from backend.tests.test_corpus_upgrade import stage_legacy_corpus

    db_path = tmp_path / "legacy_then_manifest.sqlite"
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        stage_legacy_corpus(conn)
        activate_h02(conn, upgrade=True)

    docs, passages = _load_current_repo_docs_and_passages()
    for d in docs:
        d["verification_status"] = "reviewed_t04_pending_activation"
    for p in passages:
        p["review_status"] = "reviewed_t04_pending_activation"
    manifest_path = _build_manifest_bundle(
        tmp_path / "bundle_v11",
        corpus_version="t04-baseline-v1.1",
        docs=docs,
        passages=passages,
    )

    with closing(sqlite3.connect(db_path)) as conn:
        with pytest.raises(CorpusRefreshError, match="does not match expected"):
            refresh_corpus_from_manifest(conn, manifest_path, expected_corpus_version="t04-baseline-v9.9")

        report = refresh_corpus_from_manifest(conn, manifest_path, expected_corpus_version="t04-baseline-v1.1")
        assert set(report.preserved_approved_passages) == {"PASS-002", "PASS-003", "PASS-004"}
        assert conn.execute(
            "SELECT passage_id FROM passages WHERE activated = 1 AND is_synthetic = 0 ORDER BY passage_id"
        ).fetchall() == [("PASS-002",), ("PASS-003",), ("PASS-004",)]
        assert conn.execute(
            "SELECT activated FROM passages WHERE passage_id = 'PASS-037'"
        ).fetchone()[0] == 0
        assert lookup(conn, "India", "Schedule E logo")["status"] == "answered"


def test_corpus_refresh_deactivates_custom_children_under_changed_and_quarantined_parents(tmp_path: Path):
    from fastapi.testclient import TestClient
    from app.db.database import get_db, get_db_connection
    from app.main import app

    db_path = tmp_path / "custom_children.sqlite"
    _stage_existing_h02_database(db_path)

    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        with conn:
            # 1) Custom active child added under REAL-001 (whose title changes in incoming bundle)
            conn.execute(
                """
                INSERT INTO passages (
                    passage_id, source_id, jurisdiction, authority, document_title, locator,
                    paraphrased_content, source_url, source_type, review_status, review_note,
                    is_synthetic, activated
                ) VALUES (
                    'CUSTOM-CHILD', 'REAL-001', 'India', 'IP India',
                    'Patents Act section 3', 'Section 3(p) Note',
                    'Custom local child guidance referencing xyzcustomtoken phrasing.',
                    'https://www.ipindia.gov.in/frontend/pdf/patents/1_113_1_The_Patents_Act__1970___incorporating_all_amendments_till_1-08-2024.pdf',
                    'statute', 'approved', 'Local expert annotation', 0, 1
                )
                """
            )
            # 2) Custom active child added under REAL-015 (which is quarantined in incoming bundle)
            conn.execute("UPDATE sources SET activated = 1, verification_status = 'verified' WHERE source_id = 'REAL-015'")
            conn.execute(
                """
                INSERT INTO passages (
                    passage_id, source_id, jurisdiction, authority, document_title, locator,
                    paraphrased_content, source_url, source_type, review_status, review_note,
                    is_synthetic, activated
                ) VALUES (
                    'CUSTOM-Q-CHILD', 'REAL-015', 'India', 'Ministry of Ayush',
                    'Drugs Rules Rule 170', 'Rule 170 Note',
                    'Custom quarantined parent child referencing qcustomrule phrasing.',
                    'https://ayush.gov.in/rule170.pdf',
                    'statutory_rule', 'approved', 'Pre-quarantine custom child', 0, 1
                )
                """
            )

    def override_get_db():
        conn = get_db_connection(db_path)
        try:
            yield conn
        finally:
            conn.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            assert client.get("/api/v1/passages/CUSTOM-CHILD").status_code == 200
            assert client.get("/api/v1/passages/CUSTOM-Q-CHILD").status_code == 200
            assert client.get("/api/v1/passages/CUSTOM-PASS-1").status_code == 200

            docs, passages = _load_current_repo_docs_and_passages()
            for d in docs:
                if d["source_id"] == "REAL-001":
                    d["title"] = "The Patents Act 1970 (Amended Edition)"
                    d["verification_status"] = "reviewed_t04_pending_activation"
                elif d["source_id"] == "REAL-015":
                    d["verification_status"] = "omitted_superseded_gsr360e"
                else:
                    d["verification_status"] = "reviewed_t04_pending_activation"

            for p in passages:
                if p["passage_id"] == "PASS-029":
                    p["review_status"] = "omitted_superseded_gsr360e"
                else:
                    p["review_status"] = "reviewed_t04_pending_activation"

            manifest_path = _build_manifest_bundle(
                tmp_path / "bundle_custom_children",
                corpus_version="t04-baseline-v1.2",
                docs=docs,
                passages=passages,
                quarantine_rows=[
                    {
                        "record_id": "REAL-015",
                        "record_type": "source",
                        "source_id": "REAL-015",
                        "answer_index_policy": "exclude_from_active_index_pending_verification",
                    },
                    {
                        "record_id": "PASS-029",
                        "record_type": "passage",
                        "source_id": "REAL-015",
                        "answer_index_policy": "exclude_from_active_index_pending_verification",
                    },
                ],
                include_h02_digests=False,
            )

            with closing(sqlite3.connect(db_path)) as conn:
                conn.execute("PRAGMA foreign_keys = ON;")
                report = refresh_corpus_from_manifest(conn, manifest_path)
                assert "REAL-001" in report.changed_sources
                assert "REAL-015" in report.quarantined_sources
                assert "CUSTOM-CHILD" in report.changed_passages
                assert "CUSTOM-CHILD" in report.staged_passages
                assert "CUSTOM-Q-CHILD" in report.quarantined_passages
                assert "CUSTOM-Q-CHILD" in report.changed_passages
                assert "PASS-002" in report.changed_passages

                # Local content and audit log remain preserved, while activation & approval are revoked
                c_row = conn.execute(
                    "SELECT activated, review_status, locator, paraphrased_content FROM passages WHERE passage_id = 'CUSTOM-CHILD'"
                ).fetchone()
                assert c_row == (
                    0,
                    "stale",
                    "Section 3(p) Note",
                    "Custom local child guidance referencing xyzcustomtoken phrasing.",
                )
                q_row = conn.execute(
                    "SELECT activated, review_status, paraphrased_content FROM passages WHERE passage_id = 'CUSTOM-Q-CHILD'"
                ).fetchone()
                assert q_row == (
                    0,
                    "stale",
                    "Custom quarantined parent child referencing qcustomrule phrasing.",
                )
                assert conn.execute("SELECT count(*) FROM audit_events WHERE audit_id = 'audit-keep-1'").fetchone()[0] == 1

                # Repeatable run produces zero new changes
                repeat_report = refresh_corpus_from_manifest(conn, manifest_path)
                assert repeat_report.changed_passages == ()
                assert "CUSTOM-Q-CHILD" in repeat_report.quarantined_passages

                # Retrieval adapters withhold both deactivated custom children
                conn.row_factory = sqlite3.Row
                assert lookup(conn, "India", "xyzcustomtoken")["status"] == "abstained"
                assert lookup(conn, "India", "qcustomrule")["status"] == "abstained"
                adapter = SQLiteFTS5QueryAdapter(conn)
                for q in ("Does xyzcustomtoken apply in India?", "Does qcustomrule apply in India?"):
                    ans = adapter.generate_answer(
                        AnswerRequest(query=q, jurisdiction=JurisdictionEnum.INDIA, language=LanguageEnum.EN),
                        require_approved_evidence=True,
                    )
                    assert ans.status == AnswerStatusEnum.ABSTAINED

            # Public /passages endpoints withhold all children beneath changed/quarantined parents
            assert client.get("/api/v1/passages/CUSTOM-CHILD").status_code == 404
            assert client.get("/api/v1/passages/CUSTOM-Q-CHILD").status_code == 404
            assert client.get("/api/v1/passages/PASS-002").status_code == 404
            assert client.get("/api/v1/passages/CUSTOM-PASS-1").status_code == 200

            all_public_ids = {item["passage_id"] for item in client.get("/api/v1/passages?limit=100").json()["items"]}
            assert "CUSTOM-CHILD" not in all_public_ids
            assert "CUSTOM-Q-CHILD" not in all_public_ids
            assert "PASS-002" not in all_public_ids
            assert "CUSTOM-PASS-1" in all_public_ids
            assert client.get("/api/v1/passages?source_id=REAL-001").json()["items"] == []
            assert client.get("/api/v1/passages?source_id=REAL-015").json()["items"] == []
    finally:
        app.dependency_overrides.clear()
