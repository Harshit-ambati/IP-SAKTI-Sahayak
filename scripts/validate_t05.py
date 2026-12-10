#!/usr/bin/env python3
"""
Task T-05 Claim Review, Legal Conflict Resolution & Release Candidate Manifest Suite

Verifies:
1. Release candidate manifest t05-rc-v1.0:
   - Prior merged phase T-04 PR #33 (c7bb99b3580a252cfa64fc2e30ca9ddc55d71a53)
   - 21 sources (REAL-001..REAL-021), 40 passages (PASS-001..PASS-040)
   - Preserved H-02 approved passage record digests (PASS-002, PASS-003, PASS-004)
   - Canonical UTF-8 LF SHA-256 parity across all 6 core corpus/rule artifacts
   - Benchmark audit artifacts remain under data/benchmark/reviews/ (outside corpus_manifest)
2. Substantive T-05 proviso & rule integrity:
   - PASS-040 (REAL-008, Section 7(1) Proviso) bounds sustenance/livelihood exemption to s.7
     and preserves non-waiver of Section 6(1)/(1A)/(1B) IPR duties
   - PASS-038 (REAL-021) includes Regs 4(4)/5(8) AND Regs 5(1)/5(7) cultivated/notified provisos
   - RULE-ABS-01 & TOP-11 reference PASS-040 alongside PASS-038/039
3. Claim & 120-scenario domain audit deliverables:
   - data/benchmark/reviews/t05_representative_claims_audit.json (27 rows, legal_outcome_claimed=false)
   - data/benchmark/reviews/t05_domain_evidence_audit.csv (exact SYN-CASE-001..120 coverage,
     PASS-040 reconciled on SYN-CASE-042, quarantined PASS-029/PASS-034 excluded from active paths,
     SYN-CASE-043 historical-only, legal_outcome_claimed=false)
   - data/benchmark/reviews/t05_claim_support_summary.json matching counts and disclosing H-04 block
4. Live SQLite gate, /api/v1/answer, provision_lookup, & transactional corpus_refresh compatibility:
   - Preliminary/staged PASS-040 & T-04/T-05 passages never leak before review activation
   - H-02 PASS-002..004 work via POST /api/v1/answer & lookup; quarantined/India/International isolated
   - backend.app.db.corpus_refresh dry-run and apply cleanly verify t05-rc-v1.0
5. Zero trailing whitespace / EOF blank lines across T-05 markdown & JSON docs.
"""

import csv
import hashlib
import json
import sqlite3
import sys
import importlib.util
from contextlib import closing
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "backend"))

from backend.app.adapters.query_adapter import SQLiteFTS5QueryAdapter
from backend.app.api.routes.answer import generate_answer as answer_route_handler
from backend.app.db.activate_h02 import APPROVED_DIGESTS, REVIEWED_FIELDS, _digest, activate_h02
from backend.app.db.corpus_refresh import refresh_corpus_from_manifest
from backend.app.db.database import get_db
from backend.app.db.init_db import seed_real_corpus_if_available
from backend.app.main import app
from backend.app.models.schemas import AnswerRequest, JurisdictionEnum, LanguageEnum
from backend.app.provision_lookup import lookup

CORPUS_DIR = REPO_ROOT / "data" / "corpus"
MANIFEST_PATH = CORPUS_DIR / "corpus_manifest.json"
DOCS_PATH = CORPUS_DIR / "documents.csv"
REG_PATH = CORPUS_DIR / "source_register.csv"
PASS_PATH = CORPUS_DIR / "passages.csv"
COVERAGE_PATH = CORPUS_DIR / "topic_coverage_map.csv"
RULES_PATH = REPO_ROOT / "data" / "rules" / "decision_rules.json"
SCENARIOS_PATH = REPO_ROOT / "data" / "benchmark" / "canonical_scenarios.csv"
REVIEWS_DIR = REPO_ROOT / "data" / "benchmark" / "reviews"
REP_AUDIT_PATH = REVIEWS_DIR / "t05_representative_claims_audit.json"
DOM_AUDIT_PATH = REVIEWS_DIR / "t05_domain_evidence_audit.csv"
SUMMARY_PATH = REVIEWS_DIR / "t05_claim_support_summary.json"
SCHEMA_SQL = REPO_ROOT / "backend" / "app" / "db" / "schema.sql"


def sha256_canonical_text(path: Path) -> str:
    """Compute SHA-256 of UTF-8 text normalized to LF line endings."""
    normalized = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check_whitespace(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    trailing = [i + 1 for i, ln in enumerate(lines) if ln.rstrip("\r\n").endswith((" ", "\t"))]
    assert not trailing, f"{path.name}: trailing whitespace on lines {trailing}"
    assert not text.endswith("\n\n") and not text.endswith("\r\n\r\n"), f"{path.name}: blank line at EOF"


def main() -> int:
    print("=" * 72)
    print("IP-SAKTI Sahayak: Task T-05 Claim Review & RC Manifest Freeze Validation")
    print("=" * 72)

    docs = {r["source_id"]: r for r in load_csv(DOCS_PATH)}
    reg = {r["source_id"]: r for r in load_csv(REG_PATH)}
    passages = {r["passage_id"]: r for r in load_csv(PASS_PATH)}

    # 1. Manifest & Digest Integrity
    print("[1/5] Checking t05-rc-v1.0 manifest, 40 passages & H-02 pinned digests...")
    assert set(docs) == set(reg) == {f"REAL-{i:03d}" for i in range(1, 22)}
    assert set(passages) == {f"PASS-{i:03d}" for i in range(1, 41)}

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["corpus_version"] == "t05-rc-v1.0"
    assert manifest["phase_task_id"] == "T-05"
    assert manifest["artifact_byte_normalization"] == "utf-8-lf"
    assert manifest["prior_merged_phase"]["task_id"] == "T-04"
    assert manifest["prior_merged_phase"]["merge_commit"] == "c7bb99b3580a252cfa64fc2e30ca9ddc55d71a53"
    assert manifest["counts"]["total_sources"] == 21
    assert manifest["counts"]["total_passages"] == 40
    assert manifest["counts"]["coverage_topics"] == 16
    assert not any(rel.startswith("data/benchmark/") for rel in manifest["artifact_sha256"])

    for pid, expected_h02 in APPROVED_DIGESTS.items():
        assert manifest["h02_approved_passage_record_digests"][pid] == expected_h02
        actual_h02 = _digest(passages[pid][field] for field in REVIEWED_FIELDS)
        assert actual_h02 == expected_h02, f"H-02 pinned digest mutated on {pid}!"

    for rel, expected_hash in manifest["artifact_sha256"].items():
        actual_hash = sha256_canonical_text(REPO_ROOT / rel)
        assert actual_hash == expected_hash, f"SHA-256 mismatch for {rel}: {actual_hash} != {expected_hash}"
    print("      t05-rc-v1.0 manifest, 6 UTF-8 LF hashes, and H-02 pinned digests verified (OK)")

    # 2. Substantive T-05 Proviso, Coverage & Rule Checks
    print("\n[2/5] Checking PASS-040 s.7(1) proviso, PASS-038 Reg 5(1)/5(7) provisos & RULE-ABS-01...")
    p40 = passages["PASS-040"]
    assert p40["source_id"] == "REAL-008"
    assert p40["locator"] == "Section 7(1) Proviso"
    assert p40["review_status"] == "reviewed_t05_pending_activation"
    p40_text = p40["paraphrased_content"].lower()
    for term in ("sustenance and livelihood", "vaids", "hakims", "section 6(1)/(1a)/(1b)", "section 7"):
        assert term in p40_text, f"PASS-040 missing '{term}'"

    p38 = passages["PASS-038"]
    assert p38["review_status"] == "reviewed_t05_pending_activation"
    assert "5(1)" in p38["locator"] and "5(7)" in p38["locator"] and "4(4)" in p38["locator"] and "5(8)" in p38["locator"]
    p38_text = p38["paraphrased_content"].lower()
    for term in ("section 40", "moefcc", "regulation 5(1)", "regulation 5(7)", "red sanders", "section 38"):
        assert term in p38_text, f"PASS-038 missing '{term}'"

    cov = {r["topic_id"]: r for r in load_csv(COVERAGE_PATH)}
    assert "PASS-040" in cov["TOP-11"]["reviewed_staged_passages"].split(";")

    rules_data = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    rules = {r["rule_id"]: r for r in rules_data["rules"]}
    assert "PASS-040" in rules["RULE-ABS-01"]["outcome"]["passage_locators"]
    assert "Section 7(1) Proviso" in rules["RULE-ABS-01"]["outcome"]["legal_basis"]
    print("      PASS-040, PASS-038, TOP-11, and RULE-ABS-01 statutory bindings verified (OK)")

    # 3. Audit JSON/CSV & Summary JSON
    print("\n[3/5] Checking T-05 claim & 120-scenario domain audit deliverables...")
    rep_payload = json.loads(REP_AUDIT_PATH.read_text(encoding="utf-8"))
    rep_rows = rep_payload["records"]
    assert len(rep_rows) == 27, f"Expected 27 representative claim audit rows, got {len(rep_rows)}"
    assert all(r["legal_outcome_claimed"] == "false" for r in rep_rows)
    rep_by_id = {r["claim_audit_id"]: r for r in rep_rows}
    assert rep_by_id["RCA-025"]["cited_passage_ids"] == "PASS-011"
    assert rep_by_id["RCA-026"]["jurisdiction"] == "international_overview"
    assert rep_by_id["RCA-026"]["cited_source_ids"] == "REAL-006"
    assert rep_by_id["RCA-026"]["cited_passage_ids"] == "PASS-007;PASS-025"
    assert rep_by_id["RCA-027"]["cited_passage_ids"] == "PASS-009"

    scenarios = {r["case_id"]: r for r in load_csv(SCENARIOS_PATH)}
    assert len(scenarios) == 120
    dom_rows = load_csv(DOM_AUDIT_PATH)
    assert len(dom_rows) == 120, f"Expected 120 domain audit rows, got {len(dom_rows)}"
    dom_map = {r["case_id"]: r for r in dom_rows}
    assert set(dom_map) == set(scenarios)
    assert all(r["legal_outcome_claimed"] == "false" for r in dom_rows)
    assert "PASS-040" in dom_map["SYN-CASE-042"]["t05_verified_passage_ids"].split(";")
    assert dom_map["SYN-CASE-043"]["domain_audit_status"] == "quarantined_superseded_2014_abs_historical_only"
    assert "PASS-029" not in dom_map["SYN-CASE-044"]["t05_verified_passage_ids"].split(";")
    for phy_cid in ("SYN-CASE-003", "SYN-CASE-027", "SYN-CASE-028", "SYN-CASE-029", "SYN-CASE-069", "SYN-CASE-070", "SYN-CASE-071", "SYN-CASE-072", "SYN-CASE-098", "SYN-CASE-103"):
        assert "PASS-034" not in dom_map[phy_cid]["t05_verified_passage_ids"].split(";")

    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    assert summary["corpus_version"] == "t05-rc-v1.0"
    assert summary["full_120_case_model_claim_support_evaluation"]["status"] == "BLOCKED_PENDING_H04_ISSUE_48"
    assert summary["representative_claims_audit"]["total_records_audited"] == len(rep_rows)
    assert summary["representative_claims_audit"]["fabricated_authorities_observed"] == 0
    assert summary["canonical_120_case_domain_evidence_audit"]["total_cases_audited"] == 120
    print("      27 representative claim rows, 120 reconciled scenarios, and summary JSON verified (OK)")

    # 4. Live SQLite, /api/v1/answer Gate, and corpus_refresh Migration Compatibility
    print("\n[4/5] Testing SQLite gate, live /api/v1/answer & transactional corpus_refresh on t05-rc-v1.0...")
    with closing(sqlite3.connect(":memory:", check_same_thread=False)) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))
        seed_real_corpus_if_available(conn)
        assert activate_h02(conn) == ("PASS-002", "PASS-003", "PASS-004")

        # Direct route + adapter checks run in all environments (with or without httpx installed)
        adapter = SQLiteFTS5QueryAdapter(conn)
        direct_pos = answer_route_handler(
            AnswerRequest(query="traditional knowledge", jurisdiction=JurisdictionEnum.INDIA, language=LanguageEnum.EN),
            query_adapter=adapter,
            conn=conn,
        )
        assert direct_pos.status.value == "answered"
        assert direct_pos.claims[0].evidence_ids == ["PASS-002"]

        for blocked_query, jur in (
            ("Rule 170", JurisdictionEnum.INDIA),
            ("Section 7(1) Proviso", JurisdictionEnum.INDIA),
            ("WIPO GRATK Treaty", JurisdictionEnum.INTERNATIONAL),
        ):
            direct_blk = answer_route_handler(
                AnswerRequest(query=blocked_query, jurisdiction=jur, language=LanguageEnum.EN),
                query_adapter=adapter,
                conn=conn,
            )
            assert direct_blk.status.value == "abstained" and direct_blk.claims == []

        if importlib.util.find_spec("httpx") is not None:
            from fastapi.testclient import TestClient

            def _override_db():
                yield conn

            app.dependency_overrides[get_db] = _override_db
            try:
                client = TestClient(app)
                ans_pos = client.post(
                    "/api/v1/answer",
                    json={"query": "traditional knowledge", "jurisdiction": "India", "language": "en"},
                )
                assert ans_pos.status_code == 200 and ans_pos.json()["status"] == "answered", ans_pos.json()
                assert ans_pos.json()["claims"][0]["evidence_ids"] == ["PASS-002"]

                for blocked_query, jur in (
                    ("Rule 170", "India"),
                    ("Section 7(1) Proviso", "India"),
                    ("WIPO GRATK Treaty", "International"),
                ):
                    ans_blk = client.post(
                        "/api/v1/answer",
                        json={"query": blocked_query, "jurisdiction": jur, "language": "en"},
                    )
                    assert (
                        ans_blk.status_code == 200
                        and ans_blk.json()["status"] == "abstained"
                        and ans_blk.json()["claims"] == []
                    )
            finally:
                app.dependency_overrides.pop(get_db, None)
        else:
            print("      [info] httpx not installed; verified direct answer route handler without HTTP TestClient")

        dry_report = refresh_corpus_from_manifest(conn, MANIFEST_PATH, bundle_root=REPO_ROOT, dry_run=True)
        assert dry_report.corpus_version == "t05-rc-v1.0"
        assert dry_report.dry_run is True
        assert set(dry_report.preserved_approved_passages) == {"PASS-002", "PASS-003", "PASS-004"}

        apply_report = refresh_corpus_from_manifest(conn, MANIFEST_PATH, bundle_root=REPO_ROOT, dry_run=False)
        assert apply_report.corpus_version == "t05-rc-v1.0"
        assert apply_report.dry_run is False
        assert set(apply_report.preserved_approved_passages) == {"PASS-002", "PASS-003", "PASS-004"}

        active = [
            r[0] for r in conn.execute("SELECT passage_id FROM passages WHERE activated = 1 ORDER BY passage_id").fetchall()
        ]
        assert active == ["PASS-002", "PASS-003", "PASS-004"], f"Unauthorized activation after refresh: {active}"
        assert lookup(conn, "India", "PASS-040")["status"] == "abstained"
        assert lookup(conn, "India", "PASS-038")["status"] == "abstained"
        assert lookup(conn, "India", "PASS-029")["status"] == "abstained"
    print("      Live /api/v1/answer gate and t05-rc-v1.0 corpus_refresh dry-run/apply verified (OK)")

    # 5. Formatting Checks
    print("\n[5/5] Checking markdown & JSON formatting...")
    for path in (
        CORPUS_DIR / "RETRIEVAL_INSTRUCTIONS.md",
        CORPUS_DIR / "CHANGELOG.md",
        REPO_ROOT / "docs" / "work-plan" / "modules" / "thulasi-t05-claim-review-freeze.md",
        REPO_ROOT / "docs" / "work-plan" / "modules" / "02-thulasi.md",
        MANIFEST_PATH,
        REP_AUDIT_PATH,
        SUMMARY_PATH,
        RULES_PATH,
    ):
        check_whitespace(path)
    print("      0 trailing whitespace / EOF blank lines across T-05 artifacts (OK)")

    print("\n" + "=" * 72)
    print("SUCCESS: All Task T-05 validation & RC freeze checks passed cleanly.")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
