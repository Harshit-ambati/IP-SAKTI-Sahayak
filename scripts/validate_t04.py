#!/usr/bin/env python3
"""
Task T-04 Baseline Corpus, Coverage Map, Quarantine, Benchmark Labels & Index-Gate Suite

Verifies:
1. Presence and structural integrity of T-04 deliverables:
   - data/corpus/topic_coverage_map.csv (16 topics TOP-01..TOP-16)
   - data/corpus/quarantine_registry.csv
   - data/benchmark/reviews/benchmark_evidence_labels.csv (20 Sa-01 cases SYN-CASE-001..020)
   - data/corpus/corpus_manifest.json (t04-baseline-v1.1)
   - data/corpus/RETRIEVAL_INSTRUCTIONS.md & data/corpus/CHANGELOG.md
   - docs/work-plan/modules/thulasi-t04-baseline-corpus.md
2. Exact SHA-256 parity for all versioned CSV/JSON artifacts in corpus_manifest.json
   using canonical UTF-8 LF (\n) byte normalization (cross-platform reproducible on
   Windows working trees, Linux CI, and git archive snapshots), plus recorded
   byte-for-byte SHA-256 format checks on verified official source documents.
3. Sa-01 expected source_id and provision_locator mapping integrity selected by ID
   (SYN-CASE-001..020) with exact coverage and uniqueness, allowing Sa-02 PR #22
   to expand canonical_scenarios.csv in either merge order.
4. Live SQLite sample extraction & answer-index gate checks confirming:
   - Preliminary/staged rows (activated=0) never appear in SQLiteFTS5QueryAdapter,
     provision_lookup.lookup, or /api/v1/sources & /api/v1/passages.
   - After activate_h02, only PASS-002, PASS-003, and PASS-004 enter the India answer index;
     quarantined/superseded/unverified/unactivated rows (PASS-001, PASS-029, PASS-032,
     PASS-034, PASS-015, PASS-038, PASS-039) and International records (PASS-007)
     remain isolated and blocked.
5. Zero trailing whitespace / EOF blank lines across T-04 documentation and JSON.
"""

import csv
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "backend"))

from backend.app.adapters.query_adapter import SQLiteFTS5QueryAdapter
from backend.app.db.activate_h02 import activate_h02
from backend.app.db.init_db import seed_real_corpus_if_available
from backend.app.models.schemas import JurisdictionEnum
from backend.app.provision_lookup import lookup

CORPUS_DIR = REPO_ROOT / "data" / "corpus"
MANIFEST_PATH = CORPUS_DIR / "corpus_manifest.json"
COVERAGE_PATH = CORPUS_DIR / "topic_coverage_map.csv"
QUARANTINE_PATH = CORPUS_DIR / "quarantine_registry.csv"
LABELS_PATH = REPO_ROOT / "data" / "benchmark" / "reviews" / "benchmark_evidence_labels.csv"
DOCS_PATH = CORPUS_DIR / "documents.csv"
REG_PATH = CORPUS_DIR / "source_register.csv"
PASS_PATH = CORPUS_DIR / "passages.csv"
SA01_PATH = REPO_ROOT / "data" / "benchmark" / "canonical_scenarios.csv"
SCHEMA_SQL = REPO_ROOT / "backend" / "app" / "db" / "schema.sql"

EXPECTED_SA01_IDS = [f"SYN-CASE-{i:03d}" for i in range(1, 21)]


def sha256_canonical_text(path: Path) -> str:
    """Hash versioned CSV/JSON artifacts using canonical UTF-8 LF bytes."""
    normalized = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check_whitespace(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    trailing = [i + 1 for i, l in enumerate(lines) if l.rstrip("\r\n").endswith((" ", "\t"))]
    assert not trailing, f"{path.name}: trailing whitespace on lines {trailing}"
    assert not text.endswith("\n\n") and not text.endswith("\r\n\r\n"), f"{path.name}: blank line at EOF"


def main() -> int:
    print("=" * 72)
    print("IP-SAKTI Sahayak: Task T-04 Baseline Corpus & Index-Gate Validation")
    print("=" * 72)

    docs = {r["source_id"]: r for r in load_csv(DOCS_PATH)}
    reg = {r["source_id"]: r for r in load_csv(REG_PATH)}
    passages = {r["passage_id"]: r for r in load_csv(PASS_PATH)}
    assert set(docs) == set(reg) == {f"REAL-{i:03d}" for i in range(1, 22)}
    assert {f"PASS-{i:03d}" for i in range(1, 40)}.issubset(set(passages))

    # Load canonical scenarios by ID so Sa-02 expansion (60+ rows) stays compatible
    scen_rows = load_csv(SA01_PATH)
    scen_ids = [r["case_id"] for r in scen_rows]
    assert len(scen_ids) == len(set(scen_ids)), "Duplicate case_id found in canonical_scenarios.csv"
    sa_all = {r["case_id"]: r for r in scen_rows}
    missing_sa01 = [cid for cid in EXPECTED_SA01_IDS if cid not in sa_all]
    assert not missing_sa01, f"Missing expected Sa-01 IDs in canonical_scenarios.csv: {missing_sa01}"
    sa01 = {cid: sa_all[cid] for cid in EXPECTED_SA01_IDS}

    # 1. Coverage Map, Quarantine Registry & Checksum Format
    print("[1/5] Checking topic coverage map, quarantine registry & source checksums...")
    coverage_rows = load_csv(COVERAGE_PATH)
    assert len(coverage_rows) == 16, f"Expected 16 topics, got {len(coverage_rows)}"
    for row in coverage_rows:
        for sid in [s for s in row["reviewed_staged_sources"].split(";") if s and s != "none"]:
            assert sid in docs, f"{row['topic_id']} unknown source {sid}"
        for pid in [p for p in row["reviewed_staged_passages"].split(";") if p and p != "none"]:
            assert pid in passages, f"{row['topic_id']} unknown passage {pid}"

    quarantine_rows = load_csv(QUARANTINE_PATH)
    q_ids = {r["record_id"]: r for r in quarantine_rows}
    for required in (
        "REAL-015", "PASS-029",
        "REAL-017", "PASS-032",
        "REAL-019", "PASS-034",
        "REAL-006", "REAL-007", "PASS-001",
        "REAL-013", "PASS-026",
    ):
        assert required in q_ids, f"Missing quarantine/bounded record {required}"
    assert reg["REAL-015"]["activation_status"] == "omitted_superseded_gsr360e"
    assert reg["REAL-017"]["activation_status"] == "superseded_quarantined_2014_abs"
    assert passages["PASS-032"]["review_status"] == "superseded_quarantined_2014_abs"
    assert reg["REAL-019"]["activation_status"] == "unverified_source_url_404"
    assert passages["PASS-034"]["review_status"] == "unverified_source_url_404"
    assert reg["REAL-021"]["activation_status"] in {"reviewed_t04_pending_activation", "reviewed_t05_pending_activation"}
    assert passages["PASS-038"]["review_status"] in {"reviewed_t04_pending_activation", "reviewed_t05_pending_activation"}
    p38_text = passages["PASS-038"]["paraphrased_content"].lower()
    assert "4(4)" in passages["PASS-038"]["locator"] and "5(8)" in passages["PASS-038"]["locator"], (
        f"PASS-038 locator must include Regs 4(4) and 5(8): {passages['PASS-038']['locator']}"
    )
    for required_term in ("red sanders", "section 38", "5 percent", "20 percent", "refer"):
        assert required_term in p38_text, f"PASS-038 missing special-resource exception '{required_term}'"
    assert passages["PASS-039"]["review_status"] == "reviewed_t04_pending_activation"

    for sid, r in reg.items():
        cs = r["checksum_status"]
        if sid in ("REAL-017", "REAL-019") and cs == "unavailable_official_url_404":
            assert cs == "unavailable_official_url_404", f"{sid}: unexpected checksum_status {cs}"
        else:
            assert re.fullmatch(r"(?:html_)?sha256:[0-9a-f]{64}", cs), f"{sid}: invalid checksum_status {cs}"
    print(f"      16 topics, {len(quarantine_rows)} quarantine/bounded records, and 21 source checksums verified (OK)")

    # 2. Manifest & Artifact SHA-256 Verification (canonical UTF-8 LF)
    print("\n[2/5] Verifying corpus_manifest.json & artifact SHA-256 hashes (UTF-8 LF)...")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["corpus_version"] in {"t04-baseline-v1.1", "t05-rc-v1.0", "t06-handover-v1.0", "t06-handover-v1.1"}
    assert manifest["artifact_byte_normalization"] == "utf-8-lf"
    if manifest["corpus_version"] == "t04-baseline-v1.1":
        assert manifest["prior_merged_phase"]["merge_commit"] == "13a7673e47626ffe1f76fc9e187b9a39b5265e3f"
    elif manifest["corpus_version"] == "t05-rc-v1.0":
        assert manifest["prior_merged_phase"]["merge_commit"] == "c7bb99b3580a252cfa64fc2e30ca9ddc55d71a53"
    else:
        assert manifest["prior_merged_phase"]["merge_commit"] == "e8cd8411cc19d64a2a016c5cc373cb5aa52ecc57"
    assert not any(rel.startswith("data/benchmark/") for rel in manifest["artifact_sha256"]), "Benchmark review artifacts must stay outside the corpus manifest"
    assert not (CORPUS_DIR / "benchmark_evidence_labels.csv").exists(), "Benchmark labels belong under data/benchmark/reviews/"
    for rel, expected_hash in manifest["artifact_sha256"].items():
        actual_hash = sha256_canonical_text(REPO_ROOT / rel)
        assert actual_hash == expected_hash, f"SHA-256 mismatch for {rel}: {actual_hash} != {expected_hash}"
    print(f"      Verified {len(manifest['artifact_sha256'])} manifest artifact SHA-256 digests (OK)")

    # 3. Benchmark Evidence Labels (Sa-01 selected by ID)
    print("\n[3/5] Checking Sa-01 benchmark evidence labels (SYN-CASE-001..020 by ID)...")
    label_rows = load_csv(LABELS_PATH)
    label_ids = [r["case_id"] for r in label_rows]
    assert len(label_rows) == 20, f"Expected 20 Sa-01 label rows, got {len(label_rows)}"
    assert len(label_ids) == len(set(label_ids)), "Duplicate case_id in benchmark_evidence_labels.csv"
    assert set(label_ids) == set(EXPECTED_SA01_IDS), (
        f"Exact Sa-01 label coverage mismatch: {set(label_ids) ^ set(EXPECTED_SA01_IDS)}"
    )
    for row in label_rows:
        cid = row["case_id"]
        assert row["legal_outcome_claimed"] == "false", f"{cid}: legal_outcome_claimed must be false"
        scen = sa01[cid]
        assert row["jurisdiction_requested"] == scen["jurisdiction_requested"]
        assert row["provisional_route"] == scen["provisional_route"]
        assert row["expected_behavior"] == scen["expected_behavior"]
        sids = [s for s in row["expected_source_ids"].split(";") if s and s != "none"]
        locs = [l for l in row["expected_provision_locators"].split(";") if l and l != "none"]
        pids = [p for p in row["candidate_passage_ids"].split(";") if p and p != "none"]
        if scen["expected_behavior"] == "abstained":
            assert not sids and not locs and not pids, f"{cid} abstained case must have no positive citations"
        else:
            assert sids and locs and pids, f"{cid} non-abstained case must have expected sources/locators/passages"
            for pid in pids:
                p = passages[pid]
                assert p["source_id"] in sids, f"{cid}: {pid} source {p['source_id']} missing from expected_source_ids"
                assert p["locator"] in locs, f"{cid}: {pid} locator '{p['locator']}' missing from expected_provision_locators"
                assert p["jurisdiction"] == scen["jurisdiction_requested"], f"{cid}: jurisdiction mismatch on {pid}"
    print("      All 20 Sa-01 cases (SYN-CASE-001..020) verified against documents.csv & passages.csv (OK)")

    # 4. Live SQLite Sample Extraction & Answer-Index Gate Confirmation
    print("\n[4/5] Running SQLite sample extraction & answer-index gate checks...")
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))
        seed_real_corpus_if_available(conn)

        staged_sources = conn.execute("SELECT count(*) FROM sources WHERE is_synthetic = 0 AND activated = 1").fetchone()[0]
        staged_passages = conn.execute("SELECT count(*) FROM passages WHERE is_synthetic = 0 AND activated = 1").fetchone()[0]
        assert staged_sources == 0 and staged_passages == 0, "Staged real rows must start unactivated"

        adapter = SQLiteFTS5QueryAdapter(conn)
        assert adapter.search_passages("traditional knowledge", JurisdictionEnum.INDIA, require_approved_evidence=True) == []
        assert lookup(conn, "India", "PASS-002")["status"] == "abstained"
        assert lookup(conn, "India", "PASS-029")["status"] == "abstained"
        assert lookup(conn, "India", "PASS-032")["status"] == "abstained"
        assert lookup(conn, "India", "PASS-034")["status"] == "abstained"
        assert lookup(conn, "India", "PASS-038")["status"] == "abstained"

        activated_ids = activate_h02(conn)
        assert activated_ids == ("PASS-002", "PASS-003", "PASS-004")

        active_passages = [
            r[0] for r in conn.execute("SELECT passage_id FROM passages WHERE activated = 1 ORDER BY passage_id").fetchall()
        ]
        assert active_passages == ["PASS-002", "PASS-003", "PASS-004"], f"Unexpected active set: {active_passages}"

        # Positive extraction checks on approved H-02 batch
        res_p2 = lookup(conn, "India", "traditional knowledge")
        assert res_p2["status"] == "answered" and res_p2["evidence"][0]["locator"] == "Section 3(p)"
        res_p3 = lookup(conn, "India", "Schedule A")
        assert res_p3["status"] == "answered" and "Regulation 3(4)" in res_p3["evidence"][0]["locator"]
        res_p4 = lookup(conn, "India", "Schedule E logo")
        assert res_p4["status"] == "answered" and res_p4["evidence"][0]["locator"] == "Regulation 8 & Regulation 13(a)"

        # Negative / quarantine / unverified / jurisdiction isolation checks
        for blocked_phrase in (
            "PASS-001", "PASS-015", "PASS-029", "PASS-032", "PASS-034",
            "PASS-038", "PASS-039", "Rule 170", "benefit sharing", "chromatographic",
        ):
            blocked = lookup(conn, "India", blocked_phrase)
            assert blocked["status"] == "abstained" and blocked["claims"] == [], f"{blocked_phrase} leaked: {blocked}"
        assert lookup(conn, "international_overview", "PASS-002")["status"] == "abstained"
        assert adapter.search_passages("Rule 170", JurisdictionEnum.INDIA, require_approved_evidence=True) == []
        assert adapter.search_passages("traditional knowledge", JurisdictionEnum.INTERNATIONAL, require_approved_evidence=True) == []
    print("      Confirmed only approved H-02 rows enter answer index; quarantined/staged/wrong-jurisdiction blocked (OK)")

    # 5. Whitespace & EOF checks
    print("\n[5/5] Checking markdown & JSON formatting...")
    for doc in (
        CORPUS_DIR / "RETRIEVAL_INSTRUCTIONS.md",
        CORPUS_DIR / "CHANGELOG.md",
        REPO_ROOT / "docs" / "work-plan" / "modules" / "thulasi-t04-baseline-corpus.md",
        REPO_ROOT / "docs" / "work-plan" / "modules" / "02-thulasi.md",
        MANIFEST_PATH,
    ):
        check_whitespace(doc)
    print("      0 trailing whitespace / EOF blank lines across all T-04 docs & manifest (OK)")

    print("\n" + "=" * 72)
    print("SUCCESS: All Task T-04 validation & index-gate checks passed cleanly.")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
