#!/usr/bin/env python3
"""
Task T-06 Final Freshness Recheck, Exclusions Ledger & Handover Validation Suite

Verifies:
1. Handover manifest t06-handover-v1.1:
   - Prior merged phase T-05 PR #50 (e8cd8411cc19d64a2a016c5cc373cb5aa52ecc57)
   - Complete six-artifact freeze set & canonical UTF-8 LF SHA-256 digests
   - Preserved H-02 approved passage record digests (PASS-002, PASS-003, PASS-004)
2. 21-Source Freshness Recheck (2026-12-13):
   - All 21 source_register.csv rows and corpus_manifest.json sources carry capture_date /
     last_freshness_check == "2026-12-13"
   - 17 PDF source links (including one superseded archive) hold HTTP 200 and matching 64-hex sha256 digests across register & manifest
   - 4 HTML pages (including a discovery portal, not the missing 2018 document) (REAL-006, REAL-007, REAL-015, REAL-019) hold HTTP 200 and matching html_sha256 digests
   - 2 quarantined sources (REAL-017, REAL-019) have working access links and retain
     strict quarantine activation statuses
3. Anti-inflation & Quarantine Integrity:
   - Zero raw CSV passages hold 'approved' bypass status
   - Transactional corpus_refresh dry-run/apply against t06-handover-v1.1 preserves PASS-002..004
     and leaves all 37 staged/quarantined rows unactivated (activated=0)
4. Handover deliverables & formatting:
   - T06_SOURCE_FRESHNESS_AND_HANDOVER.md, thulasi-t06-handover.md, RETRIEVAL_INSTRUCTIONS.md,
     CHANGELOG.md, 02-thulasi.md, and corpus_manifest.json have 0 trailing whitespace / EOF blank lines
"""

import csv
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from backend.app.db.activate_h02 import APPROVED_DIGESTS, REVIEWED_FIELDS, _digest, activate_h02
from backend.app.db.corpus_refresh import refresh_corpus_from_manifest
from backend.app.db.init_db import seed_real_corpus_if_available
from backend.app.provision_lookup import lookup
import validate_t05 as v5  # noqa: E402

FRESHNESS_DATE = "2026-12-13"
HTML_SOURCE_IDS = frozenset({"REAL-006", "REAL-007", "REAL-015", "REAL-019"})
QUARANTINED_SOURCE_IDS = frozenset({"REAL-017", "REAL-019"})
EXPECTED_CORPUS_CSV_WIDTHS = {
    "documents.csv": 10,
    "source_register.csv": 16,
    "passages.csv": 11,
    "topic_coverage_map.csv": 11,
    "quarantine_registry.csv": 9,
}


def verify_corpus_csv_row_widths(repo_root: Path) -> None:
    """Enforce exact column counts on every corpus CSV row to catch unquoted commas/truncation."""
    corpus_dir = repo_root / "data" / "corpus"
    for filename, expected_cols in EXPECTED_CORPUS_CSV_WIDTHS.items():
        path = corpus_dir / filename
        with path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        assert rows, f"{filename}: empty CSV file"
        header = rows[0]
        assert len(header) == expected_cols, (
            f"{filename}: expected {expected_cols} header columns, got {len(header)}"
        )
        for line_no, raw_row in enumerate(rows[1:], start=2):
            assert len(raw_row) == len(header), (
                f"{filename}:{line_no}: expected {len(header)} CSV fields, got {len(raw_row)} "
                f"(possible unquoted comma or malformed quoting)"
            )


def verify_t06_manifest_and_freshness(
    repo_root: Path,
    docs: dict[str, dict[str, str]],
    reg: dict[str, dict[str, str]],
    passages: dict[str, dict[str, str]],
) -> dict:
    """Enforce t06-handover-v1.1 freeze, 2026-12-13 freshness checks, and checksum parity."""
    assert set(docs) == set(reg) == {f"REAL-{i:03d}" for i in range(1, 22)}, "Expected REAL-001..REAL-021"
    assert set(passages) == {f"PASS-{i:03d}" for i in range(1, 41)}, "Expected PASS-001..PASS-040"

    manifest_path = repo_root / "data" / "corpus" / "corpus_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest.get("corpus_version") == "t06-handover-v1.1", f"Unexpected corpus_version: {manifest.get('corpus_version')}"
    assert manifest.get("phase_task_id") == "T-06"
    assert manifest.get("freshness_recheck_date") == FRESHNESS_DATE
    assert manifest["prior_merged_phase"]["task_id"] == "T-05"
    assert manifest["prior_merged_phase"]["pr_url"] == "https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/50"
    assert manifest["prior_merged_phase"]["merge_commit"] == "e8cd8411cc19d64a2a016c5cc373cb5aa52ecc57"
    assert manifest["artifact_byte_normalization"] == "utf-8-lf"

    artifact_hashes = manifest.get("artifact_sha256")
    assert isinstance(artifact_hashes, dict)
    assert set(artifact_hashes.keys()) == v5.EXPECTED_ARTIFACT_PATHS, (
        f"Artifact set mismatch: {set(artifact_hashes.keys()) ^ v5.EXPECTED_ARTIFACT_PATHS}"
    )
    for rel in sorted(v5.EXPECTED_ARTIFACT_PATHS):
        expected_hex = artifact_hashes[rel]
        assert isinstance(expected_hex, str) and re.fullmatch(r"[0-9a-f]{64}", expected_hex), f"Invalid hash on {rel}"
        assert v5.sha256_canonical_text(repo_root / rel) == expected_hex, f"LF SHA-256 mismatch for {rel}"

    for pid, expected_h02 in APPROVED_DIGESTS.items():
        assert manifest["h02_approved_passage_record_digests"][pid] == expected_h02
        assert _digest(passages[pid][field] for field in REVIEWED_FIELDS) == expected_h02

    # Ensure zero raw CSV shortcut approvals ('approved' directly in CSV)
    for pid, p_row in passages.items():
        assert p_row["review_status"].strip().lower() != "approved", (
            f"{pid}: raw CSV must never label unactivated passages 'approved'"
        )

    src_entries = {s["source_id"]: s for s in manifest.get("sources", [])}
    assert set(src_entries) == set(reg), "Manifest sources mismatch vs source_register.csv"

    pdf_count = 0
    html_count = 0
    quarantined_sources_count = 0
    for sid, r_row in sorted(reg.items()):
        m_row = src_entries[sid]
        assert r_row["capture_date"] == FRESHNESS_DATE, f"{sid}: stale capture_date {r_row['capture_date']!r}"
        assert m_row.get("last_freshness_check") == FRESHNESS_DATE, f"{sid}: stale manifest last_freshness_check"
        assert r_row["checksum_status"] == m_row.get("checksum_status"), (
            f"{sid}: checksum mismatch register vs manifest"
        )
        assert r_row["activation_status"] == m_row.get("activation_status"), (
            f"{sid}: activation_status mismatch register vs manifest"
        )

        if sid in QUARANTINED_SOURCE_IDS:
            quarantined_sources_count += 1
            expected_status = "superseded_quarantined_2014_abs" if sid == "REAL-017" else "unverified_source_url_404"
            assert r_row["activation_status"] == expected_status, f"{sid}: invalid activation_status"
            assert m_row.get("original_document_unavailable_url_status") == 404
            expected_role = "historical_archive_pdf" if sid == "REAL-017" else "official_discovery_portal_not_original_document"
            assert m_row.get("link_role") == expected_role, f"{sid}: invalid link_role"
            assert m_row.get("link_history_path") == "data/corpus/SOURCE_LINK_REPAIR_HISTORY.md"
            assert (repo_root / m_row["link_history_path"]).is_file()
        assert m_row.get("live_http_status") == 200, f"{sid}: operational link must have HTTP 200 evidence"
        assert r_row["official_url"] == m_row["official_url"] == docs[sid]["official_url"], f"{sid}: source URL drift"
        if sid in HTML_SOURCE_IDS:
            html_count += 1
            assert m_row.get("live_http_status") == 200, f"{sid}: expected live_http_status 200"
            assert re.fullmatch(r"html_sha256:[0-9a-f]{64}", r_row["checksum_status"])
            assert m_row.get("source_html_snapshot_sha256") == r_row["checksum_status"].split(":", 1)[1]
            if sid == "REAL-015":
                assert r_row["activation_status"] == "omitted_superseded_gsr360e"
        else:
            pdf_count += 1
            assert m_row.get("live_http_status") == 200, f"{sid}: expected live_http_status 200"
            assert re.fullmatch(r"sha256:[0-9a-f]{64}", r_row["checksum_status"])
            assert m_row.get("source_file_sha256") == r_row["checksum_status"].split(":", 1)[1]

    return {
        "sources": len(reg),
        "passages": len(passages),
        "pdf_verified_200": pdf_count,
        "html_verified_200": html_count,
        "quarantined_sources": quarantined_sources_count,
    }


def verify_t06_refresh_and_docs(repo_root: Path) -> None:
    """Verify transactional corpus_refresh on t06-handover-v1.1 and clean handover docs."""
    schema_sql = repo_root / "backend" / "app" / "db" / "schema.sql"
    manifest_path = repo_root / "data" / "corpus" / "corpus_manifest.json"
    with closing(sqlite3.connect(":memory:", check_same_thread=False)) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript(schema_sql.read_text(encoding="utf-8"))
        seed_real_corpus_if_available(conn)
        assert activate_h02(conn) == ("PASS-002", "PASS-003", "PASS-004")

        dry = refresh_corpus_from_manifest(conn, manifest_path, bundle_root=repo_root, dry_run=True)
        assert dry.corpus_version == "t06-handover-v1.1" and dry.dry_run is True
        apply = refresh_corpus_from_manifest(conn, manifest_path, bundle_root=repo_root, dry_run=False)
        assert apply.corpus_version == "t06-handover-v1.1" and apply.dry_run is False

        active = [
            r[0] for r in conn.execute("SELECT passage_id FROM passages WHERE activated = 1 ORDER BY passage_id").fetchall()
        ]
        assert active == ["PASS-002", "PASS-003", "PASS-004"]
        for blocked in ("PASS-029", "PASS-032", "PASS-034", "PASS-038", "PASS-040"):
            assert lookup(conn, "India", blocked)["status"] == "abstained"

    handover_doc = (repo_root / "data" / "corpus" / "T06_SOURCE_FRESHNESS_AND_HANDOVER.md").read_text(encoding="utf-8")
    q_reg_text = (repo_root / "data" / "corpus" / "quarantine_registry.csv").read_text(encoding="utf-8")
    for text in (handover_doc, q_reg_text):
        assert "superseded—replacement available" in text, "Missing REAL-017 disposition label"
        assert "official copy unavailable—quarantined" in text, "Missing REAL-019 disposition label"

    for doc in (
        repo_root / "data" / "corpus" / "T06_SOURCE_FRESHNESS_AND_HANDOVER.md",
        repo_root / "docs" / "work-plan" / "modules" / "thulasi-t06-handover.md",
        repo_root / "docs" / "work-plan" / "modules" / "02-thulasi.md",
        repo_root / "data" / "corpus" / "RETRIEVAL_INSTRUCTIONS.md",
        repo_root / "data" / "corpus" / "CHANGELOG.md",
        manifest_path,
    ):
        assert doc.is_file(), f"Missing T-06 handover artifact: {doc}"
        v5.check_whitespace(doc)


def validate_t06_suite(repo_root: Path = REPO_ROOT, verbose: bool = True) -> dict:
    def log(msg: str) -> None:
        if verbose:
            print(msg)

    log("=" * 72)
    log("IP-SAKTI Sahayak: Task T-06 Final Freshness & Handover Validation")
    log("=" * 72)

    corpus_dir = repo_root / "data" / "corpus"
    verify_corpus_csv_row_widths(repo_root)
    docs = {r["source_id"]: r for r in v5.load_csv(corpus_dir / "documents.csv")}
    reg = {r["source_id"]: r for r in v5.load_csv(corpus_dir / "source_register.csv")}
    passages = {r["passage_id"]: r for r in v5.load_csv(corpus_dir / "passages.csv")}

    log("[1/3] Checking t06-handover-v1.1 manifest, T-05 gate & 2026-12-13 source freshness...")
    stats = verify_t06_manifest_and_freshness(repo_root, docs, reg, passages)
    log(
        f"      Verified {stats['sources']} sources ({stats['pdf_verified_200']} PDFs exact + "
        f"{stats['html_verified_200']} HTML refreshed + {stats['quarantined_sources']} sources still quarantined) (OK)"
    )

    log("\n[2/3] Verifying corpus_refresh on t06-handover-v1.1 & handover doc formatting...")
    verify_t06_refresh_and_docs(repo_root)
    log("      t06-handover-v1.1 SQLite refresh & 0 trailing whitespace verified (OK)")

    log("\n[3/3] Reconfirming T-05 claim/domain audit & proviso invariants...")
    v5.verify_provisos_and_rules(repo_root, passages)
    v5.verify_audit_and_summary(repo_root, docs, reg, passages)
    log("      T-05 provisos, 27 claim checks, and 120-scenario audit parity confirmed (OK)")

    log("\n" + "=" * 72)
    log("SUCCESS: All Task T-06 freshness & handover checks passed cleanly.")
    log("=" * 72)
    return stats


def main() -> int:
    validate_t06_suite(REPO_ROOT, verbose=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
