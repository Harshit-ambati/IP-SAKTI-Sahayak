#!/usr/bin/env python3
"""
Task T-05 Claim Review, Legal Conflict Resolution & Release Candidate Manifest Suite

Verifies:
1. Release candidate manifest t05-rc-v1.0:
   - Prior merged phase T-04 PR #33 (c7bb99b3580a252cfa64fc2e30ca9ddc55d71a53)
   - 21 sources (REAL-001..REAL-021), 40 passages (PASS-001..PASS-040)
   - Preserved H-02 approved passage record digests (PASS-002, PASS-003, PASS-004)
   - Complete six-artifact freeze set (missing, extra, or malformed SHA-256 digests fail)
   - Canonical UTF-8 LF SHA-256 parity across all 6 core corpus/rule artifacts
   - Benchmark audit artifacts remain under data/benchmark/reviews/ (outside corpus_manifest)
2. Substantive T-05 proviso & rule integrity:
   - PASS-040 (REAL-008, Section 7(1) Proviso) bounds sustenance/livelihood exemption to s.7
     and preserves non-waiver of Section 6(1)/(1A)/(1B) IPR duties
   - PASS-038 (REAL-021) includes Regs 4(4)/5(8) AND Regs 5(1)/5(7) cultivated/notified provisos
   - RULE-ABS-01 & TOP-11 reference PASS-040 alongside PASS-038/039
3. Claim & 120-scenario domain audit deliverables (row-by-row parity & computed summary):
   - data/benchmark/reviews/t05_representative_claims_audit.json (27 rows, legal_outcome_claimed=false)
   - data/benchmark/reviews/t05_domain_evidence_audit.csv (exact SYN-CASE-001..120 coverage,
     row-by-row parity on split/category/jurisdiction/expected_behavior/route/frozen_gold_passage_ids
     against canonical_scenarios.csv & frozen_split_manifest.json, strict passage/source jurisdiction
     and quarantine validation while retaining explicit SYN-CASE-043 historical exception)
   - data/benchmark/reviews/t05_claim_support_summary.json totals derived directly from audit rows
4. Live SQLite gate, /api/v1/answer, provision_lookup, & transactional corpus_refresh compatibility:
   - Preliminary/staged PASS-040 & T-04/T-05 passages never leak before review activation
   - H-02 PASS-002..004 work via direct answer handler (and TestClient when httpx is present)
   - backend.app.db.corpus_refresh dry-run and apply cleanly verify t05-rc-v1.0
5. Zero trailing whitespace / EOF blank lines across T-05 markdown & JSON docs.
"""

import csv
import hashlib
import importlib.util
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
from backend.app.api.routes.answer import generate_answer as answer_route_handler
from backend.app.db.activate_h02 import APPROVED_DIGESTS, REVIEWED_FIELDS, _digest, activate_h02
from backend.app.db.corpus_refresh import refresh_corpus_from_manifest
from backend.app.db.database import get_db
from backend.app.db.init_db import seed_real_corpus_if_available
from backend.app.main import app
from backend.app.models.schemas import AnswerRequest, JurisdictionEnum, LanguageEnum
from backend.app.provision_lookup import lookup

EXPECTED_ARTIFACT_PATHS = frozenset({
    "data/corpus/documents.csv",
    "data/corpus/source_register.csv",
    "data/corpus/passages.csv",
    "data/corpus/topic_coverage_map.csv",
    "data/corpus/quarantine_registry.csv",
    "data/rules/decision_rules.json",
})
QUARANTINED_STATUSES = frozenset({
    "omitted_superseded_gsr360e",
    "superseded_quarantined_2014_abs",
    "unverified_source_url_404",
    "preliminary_out_of_scope_for_formulation",
    "quarantined_out_of_scope",
})
DOMAIN_STATUS_TO_SUMMARY_KEY = {
    "reconciled_verified_exact": "reconciled_exact",
    "reconciled_quarantined_pass029_excluded": "reconciled_quarantine_adjusted",
    "reconciled_quarantined_pass034_excluded": "reconciled_quarantine_adjusted",
    "reconciled_added_pass040_s7_proviso": "reconciled_proviso_added",
    "reconciled_post_t04_locator_updated": "reconciled_post_t04_locator_or_branch",
    "reconciled_nationality_branch_noted": "reconciled_post_t04_locator_or_branch",
    "quarantined_superseded_2014_abs_historical_only": "quarantined_historical_only",
}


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


def _parse_semicolon_tokens(value: str, field_name: str, case_id: str) -> list[str]:
    clean = (value or "").strip()
    if not clean or clean == "none":
        return []
    tokens = [tok.strip() for tok in clean.split(";")]
    assert all(tokens), f"{case_id}: empty token in {field_name}: '{value}'"
    assert len(tokens) == len(set(tokens)), f"{case_id}: duplicate token in {field_name}: '{value}'"
    return tokens


def verify_rc_manifest(
    repo_root: Path,
    docs: dict[str, dict[str, str]],
    reg: dict[str, dict[str, str]],
    passages: dict[str, dict[str, str]],
) -> dict:
    """Verify exact t05-rc-v1.0 manifest schema, six-artifact freeze set, digests & H-02 hashes."""
    manifest_path = repo_root / "data" / "corpus" / "corpus_manifest.json"
    assert set(docs) == set(reg) == {f"REAL-{i:03d}" for i in range(1, 22)}, "Expected REAL-001..REAL-021"
    assert set(passages) == {f"PASS-{i:03d}" for i in range(1, 41)}, "Expected PASS-001..PASS-040"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    version = manifest.get("corpus_version")
    assert version in {"t05-rc-v1.0", "t06-handover-v1.0", "t06-handover-v1.1"}, f"Unexpected corpus_version: {version}"
    assert manifest.get("artifact_byte_normalization") == "utf-8-lf"
    if version == "t05-rc-v1.0":
        assert manifest.get("phase_task_id") == "T-05"
        assert manifest["prior_merged_phase"]["task_id"] == "T-04"
        assert manifest["prior_merged_phase"]["merge_commit"] == "c7bb99b3580a252cfa64fc2e30ca9ddc55d71a53"
    else:
        assert manifest.get("phase_task_id") == "T-06"
        assert manifest["prior_merged_phase"]["task_id"] == "T-05"
        assert manifest["prior_merged_phase"]["merge_commit"] == "e8cd8411cc19d64a2a016c5cc373cb5aa52ecc57"
    assert manifest["counts"]["total_sources"] == 21
    assert manifest["counts"]["total_passages"] == 40
    assert manifest["counts"]["coverage_topics"] == 16

    for pid, expected_h02 in APPROVED_DIGESTS.items():
        assert manifest["h02_approved_passage_record_digests"][pid] == expected_h02
        actual_h02 = _digest(passages[pid][field] for field in REVIEWED_FIELDS)
        assert actual_h02 == expected_h02, f"H-02 pinned digest mutated on {pid}!"

    artifact_hashes = manifest.get("artifact_sha256")
    assert isinstance(artifact_hashes, dict), "artifact_sha256 must be a JSON object"
    assert not any(rel.startswith("data/benchmark/") for rel in artifact_hashes), "Benchmark files forbidden in manifest"
    supplied_paths = set(artifact_hashes.keys())
    missing_paths = sorted(EXPECTED_ARTIFACT_PATHS - supplied_paths)
    extra_paths = sorted(supplied_paths - EXPECTED_ARTIFACT_PATHS)
    assert not missing_paths and not extra_paths, (
        f"RC manifest artifact_sha256 set mismatch (missing={missing_paths}, extra={extra_paths})"
    )

    for rel in sorted(EXPECTED_ARTIFACT_PATHS):
        expected_hash = artifact_hashes[rel]
        assert isinstance(expected_hash, str) and re.fullmatch(r"[0-9a-f]{64}", expected_hash), (
            f"Malformed SHA-256 hex digest for {rel}: {expected_hash!r}"
        )
        artifact_file = repo_root / rel
        assert artifact_file.is_file(), f"Missing frozen artifact file: {rel}"
        actual_hash = sha256_canonical_text(artifact_file)
        assert actual_hash == expected_hash, f"SHA-256 mismatch for {rel}: {actual_hash} != {expected_hash}"

    return manifest


def verify_provisos_and_rules(repo_root: Path, passages: dict[str, dict[str, str]]) -> None:
    """Verify PASS-040 s.7(1) proviso, PASS-038 Regs 5(1)/5(7), TOP-11 & RULE-ABS-01."""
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

    cov = {r["topic_id"]: r for r in load_csv(repo_root / "data" / "corpus" / "topic_coverage_map.csv")}
    assert "PASS-040" in cov["TOP-11"]["reviewed_staged_passages"].split(";")

    rules_data = json.loads((repo_root / "data" / "rules" / "decision_rules.json").read_text(encoding="utf-8"))
    rules = {r["rule_id"]: r for r in rules_data["rules"]}
    assert "PASS-040" in rules["RULE-ABS-01"]["outcome"]["passage_locators"]
    assert "Section 7(1) Proviso" in rules["RULE-ABS-01"]["outcome"]["legal_basis"]


def verify_audit_and_summary(
    repo_root: Path,
    docs: dict[str, dict[str, str]],
    reg: dict[str, dict[str, str]],
    passages: dict[str, dict[str, str]],
) -> dict:
    """Verify representative claims, row-by-row 120-case audit parity, and derived summary counts."""
    reviews_dir = repo_root / "data" / "benchmark" / "reviews"
    rep_audit_path = reviews_dir / "t05_representative_claims_audit.json"
    dom_audit_path = reviews_dir / "t05_domain_evidence_audit.csv"
    summary_path = reviews_dir / "t05_claim_support_summary.json"
    scenarios_path = repo_root / "data" / "benchmark" / "canonical_scenarios.csv"
    frozen_manifest_path = repo_root / "data" / "benchmark" / "frozen_split_manifest.json"

    frozen_manifest = json.loads(frozen_manifest_path.read_text(encoding="utf-8"))
    frozen_scenarios_sha = frozen_manifest["artifact_sha256_lf"]["data/benchmark/canonical_scenarios.csv"]
    assert sha256_canonical_text(scenarios_path) == frozen_scenarios_sha, "canonical_scenarios.csv drifted from frozen manifest"
    frozen_cases = frozen_manifest["frozen_cases"]

    rep_payload = json.loads(rep_audit_path.read_text(encoding="utf-8"))
    rep_rows = rep_payload["records"]
    assert len(rep_rows) == 27, f"Expected 27 representative claim audit rows, got {len(rep_rows)}"
    assert all(r["legal_outcome_claimed"] == "false" for r in rep_rows)
    rep_by_id = {r["claim_audit_id"]: r for r in rep_rows}
    assert len(rep_by_id) == len(rep_rows), "Duplicate claim_audit_id in representative claims audit"
    assert rep_by_id["RCA-025"]["cited_passage_ids"] == "PASS-011"
    assert rep_by_id["RCA-026"]["jurisdiction"] == "international_overview"
    assert rep_by_id["RCA-026"]["cited_source_ids"] == "REAL-006"
    assert rep_by_id["RCA-026"]["cited_passage_ids"] == "PASS-007;PASS-025"
    assert rep_by_id["RCA-027"]["cited_passage_ids"] == "PASS-009"

    scenario_list = load_csv(scenarios_path)
    assert len(scenario_list) == 120
    scenarios = {r["case_id"]: r for r in scenario_list}
    dom_rows = load_csv(dom_audit_path)
    assert len(dom_rows) == 120, f"Expected 120 domain audit rows, got {len(dom_rows)}"
    dom_map: dict[str, dict[str, str]] = {}
    for row in dom_rows:
        cid = row["case_id"]
        assert cid not in dom_map, f"Duplicate case_id in t05_domain_evidence_audit.csv: {cid}"
        dom_map[cid] = row
    assert set(dom_map) == set(scenarios) == set(frozen_cases), "Audit CSV case_id set mismatch vs frozen scenarios"

    computed_dom_counts = {
        "total_cases_audited": 0,
        "development_split_cases": 0,
        "holdout_split_cases": 0,
        "reconciled_exact": 0,
        "reconciled_quarantine_adjusted": 0,
        "reconciled_proviso_added": 0,
        "reconciled_post_t04_locator_or_branch": 0,
        "quarantined_historical_only": 0,
    }

    for row in dom_rows:
        cid = row["case_id"]
        sc = scenarios[cid]
        fc = frozen_cases[cid]
        computed_dom_counts["total_cases_audited"] += 1

        # Exact parity against both canonical_scenarios.csv and frozen_split_manifest.json
        for field in ("split", "category", "jurisdiction_requested", "expected_behavior", "provisional_route"):
            assert row[field] == sc[field] == fc[field], (
                f"{cid}: audit {field}='{row[field]}' drifted from frozen sc='{sc[field]}' / fc='{fc[field]}'"
            )
        if row["split"] == "development":
            computed_dom_counts["development_split_cases"] += 1
        elif row["split"] == "holdout":
            computed_dom_counts["holdout_split_cases"] += 1
        else:
            raise AssertionError(f"{cid}: unexpected split '{row['split']}'")

        raw_gold = _parse_semicolon_tokens(sc["gold_passage_ids"], "canonical.gold_passage_ids", cid)
        norm_expected_gold = ";".join(raw_gold) if raw_gold else "none"
        assert row["frozen_gold_passage_ids"] == norm_expected_gold, (
            f"{cid}: frozen_gold_passage_ids='{row['frozen_gold_passage_ids']}' != normalized '{norm_expected_gold}'"
        )
        assert row["legal_outcome_claimed"] == "false", f"{cid}: legal_outcome_claimed must be false"

        status = row["domain_audit_status"]
        summary_key = DOMAIN_STATUS_TO_SUMMARY_KEY.get(status)
        assert summary_key is not None, f"{cid}: unknown domain_audit_status '{status}'"
        computed_dom_counts[summary_key] += 1

        ver_pids = _parse_semicolon_tokens(row["t05_verified_passage_ids"], "t05_verified_passage_ids", cid)
        ver_sids = _parse_semicolon_tokens(row["verified_source_ids"], "verified_source_ids", cid)
        ver_locs = _parse_semicolon_tokens(row["verified_provision_locators"], "verified_provision_locators", cid)

        if row["expected_behavior"] == "abstained":
            assert not ver_pids and not ver_sids and not ver_locs, (
                f"{cid}: abstained scenario must not carry verified passage/source citations"
            )
        else:
            expected_retained_gold = [p for p in raw_gold if p not in {"PASS-029", "PASS-034"}]
            if cid == "SYN-CASE-042":
                assert status == "reconciled_added_pass040_s7_proviso", (
                    f"{cid}: unexpected domain_audit_status '{status}' (expected reconciled_added_pass040_s7_proviso)"
                )
                assert ver_pids == expected_retained_gold + ["PASS-040"], (
                    f"{cid}: expected {expected_retained_gold + ['PASS-040']}, got {ver_pids}"
                )
            elif cid == "SYN-CASE-043":
                assert status == "quarantined_superseded_2014_abs_historical_only", (
                    f"{cid}: unexpected domain_audit_status '{status}' (expected quarantined_superseded_2014_abs_historical_only)"
                )
                assert ver_pids == ["PASS-032"], f"{cid}: expected ['PASS-032'], got {ver_pids}"
            else:
                assert ver_pids == expected_retained_gold, (
                    f"{cid}: verified passages {ver_pids} incompatible with retained frozen gold {expected_retained_gold}"
                )

        expected_sids: list[str] = []
        expected_locs: list[str] = []
        for pid in ver_pids:
            assert pid in passages, f"{cid}: unknown passage '{pid}'"
            p_row = passages[pid]
            sid = p_row["source_id"]
            assert sid in docs and sid in reg, f"{cid}: {pid} references unknown source '{sid}'"
            assert p_row["jurisdiction"] == row["jurisdiction_requested"], (
                f"{cid}: passage {pid} jurisdiction '{p_row['jurisdiction']}' != case '{row['jurisdiction_requested']}'"
            )
            if cid == "SYN-CASE-043":
                assert pid == "PASS-032" and sid == "REAL-017"
                assert p_row["review_status"] == "superseded_quarantined_2014_abs"
            else:
                assert p_row["review_status"] not in QUARANTINED_STATUSES, (
                    f"{cid}: quarantined/excluded passage {pid} ({p_row['review_status']}) invalid in active audit row"
                )
                assert reg[sid]["activation_status"] not in QUARANTINED_STATUSES, (
                    f"{cid}: quarantined/excluded source {sid} ({reg[sid]['activation_status']}) invalid in active row"
                )
            if sid not in expected_sids:
                expected_sids.append(sid)
            if p_row["locator"] not in expected_locs:
                expected_locs.append(p_row["locator"])

        assert ver_sids == expected_sids, f"{cid}: verified_source_ids {ver_sids} != derived {expected_sids}"
        assert ver_locs == expected_locs, f"{cid}: verified_provision_locators {ver_locs} != derived {expected_locs}"

    assert "PASS-029" not in _parse_semicolon_tokens(dom_map["SYN-CASE-044"]["t05_verified_passage_ids"], "v", "SYN-CASE-044")
    for phy_cid in ("SYN-CASE-003", "SYN-CASE-027", "SYN-CASE-028", "SYN-CASE-029", "SYN-CASE-069", "SYN-CASE-070", "SYN-CASE-071", "SYN-CASE-072", "SYN-CASE-098", "SYN-CASE-103"):
        assert "PASS-034" not in _parse_semicolon_tokens(dom_map[phy_cid]["t05_verified_passage_ids"], "v", phy_cid)

    # Derive summary counts directly from audit rows and verify exact match
    computed_rep_counts: dict[str, int] = {}
    for r in rep_rows:
        st = r["official_verification_result"]
        computed_rep_counts[st] = computed_rep_counts.get(st, 0) + 1

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["corpus_version"] == "t05-rc-v1.0"
    assert summary["full_120_case_model_claim_support_evaluation"]["status"] == "BLOCKED_PENDING_H04_ISSUE_48"

    rep_summary = summary["representative_claims_audit"]
    assert rep_summary["total_records_audited"] == len(rep_rows)
    assert rep_summary["verification_result_counts"] == computed_rep_counts, (
        f"Representative verification counts drifted: {rep_summary['verification_result_counts']} != {computed_rep_counts}"
    )
    assert rep_summary["fabricated_authorities_observed"] == 0
    assert rep_summary["legal_outcome_claims_emitted"] == sum(1 for r in rep_rows if r["legal_outcome_claimed"] != "false")

    dom_summary = summary["canonical_120_case_domain_evidence_audit"]
    for k, computed_val in computed_dom_counts.items():
        assert dom_summary.get(k) == computed_val, f"Domain summary '{k}'={dom_summary.get(k)!r} != computed {computed_val}"
    assert dom_summary["all_legal_outcome_claimed_false"] is all(r["legal_outcome_claimed"] == "false" for r in dom_rows)

    return {"representative_rows": len(rep_rows), **computed_dom_counts}


def verify_sqlite_and_refresh(repo_root: Path) -> None:
    """Verify isolated SQLite gate, /api/v1/answer, lookup, and t05-rc-v1.0 corpus_refresh."""
    schema_sql = repo_root / "backend" / "app" / "db" / "schema.sql"
    corpus_dir = repo_root / "data" / "corpus"
    manifest_path = corpus_dir / "corpus_manifest.json"

    with closing(sqlite3.connect(":memory:", check_same_thread=False)) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript(schema_sql.read_text(encoding="utf-8"))
        seed_real_corpus_if_available(conn)
        assert activate_h02(conn) == ("PASS-002", "PASS-003", "PASS-004")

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

        dry_report = refresh_corpus_from_manifest(conn, manifest_path, bundle_root=repo_root, dry_run=True)
        assert dry_report.corpus_version in {"t05-rc-v1.0", "t06-handover-v1.0", "t06-handover-v1.1"}
        assert dry_report.dry_run is True
        assert set(dry_report.preserved_approved_passages) == {"PASS-002", "PASS-003", "PASS-004"}

        apply_report = refresh_corpus_from_manifest(conn, manifest_path, bundle_root=repo_root, dry_run=False)
        assert apply_report.corpus_version == dry_report.corpus_version
        assert apply_report.dry_run is False
        assert set(apply_report.preserved_approved_passages) == {"PASS-002", "PASS-003", "PASS-004"}

        active = [
            r[0] for r in conn.execute("SELECT passage_id FROM passages WHERE activated = 1 ORDER BY passage_id").fetchall()
        ]
        assert active == ["PASS-002", "PASS-003", "PASS-004"], f"Unauthorized activation after refresh: {active}"
        assert lookup(conn, "India", "PASS-040")["status"] == "abstained"
        assert lookup(conn, "India", "PASS-038")["status"] == "abstained"
        assert lookup(conn, "India", "PASS-029")["status"] == "abstained"


def verify_formatting(repo_root: Path) -> None:
    """Ensure zero trailing whitespace / blank lines at EOF across T-05 docs & JSON."""
    for path in (
        repo_root / "data" / "corpus" / "RETRIEVAL_INSTRUCTIONS.md",
        repo_root / "data" / "corpus" / "CHANGELOG.md",
        repo_root / "docs" / "work-plan" / "modules" / "thulasi-t05-claim-review-freeze.md",
        repo_root / "docs" / "work-plan" / "modules" / "02-thulasi.md",
        repo_root / "data" / "corpus" / "corpus_manifest.json",
        repo_root / "data" / "benchmark" / "reviews" / "t05_representative_claims_audit.json",
        repo_root / "data" / "benchmark" / "reviews" / "t05_claim_support_summary.json",
        repo_root / "data" / "rules" / "decision_rules.json",
    ):
        check_whitespace(path)


def validate_t05_suite(repo_root: Path = REPO_ROOT, verbose: bool = True) -> dict:
    def log(msg: str) -> None:
        if verbose:
            print(msg)

    log("=" * 72)
    log("IP-SAKTI Sahayak: Task T-05 Claim Review & RC Manifest Freeze Validation")
    log("=" * 72)

    corpus_dir = repo_root / "data" / "corpus"
    docs = {r["source_id"]: r for r in load_csv(corpus_dir / "documents.csv")}
    reg = {r["source_id"]: r for r in load_csv(corpus_dir / "source_register.csv")}
    passages = {r["passage_id"]: r for r in load_csv(corpus_dir / "passages.csv")}

    log("[1/5] Checking t05-rc-v1.0 manifest, six-artifact freeze set & H-02 pinned digests...")
    verify_rc_manifest(repo_root, docs, reg, passages)
    log("      t05-rc-v1.0 manifest, 6 UTF-8 LF hashes, and H-02 pinned digests verified (OK)")

    log("\n[2/5] Checking PASS-040 s.7(1) proviso, PASS-038 Reg 5(1)/5(7) provisos & RULE-ABS-01...")
    verify_provisos_and_rules(repo_root, passages)
    log("      PASS-040, PASS-038, TOP-11, and RULE-ABS-01 statutory bindings verified (OK)")

    log("\n[3/5] Checking T-05 claim, row-by-row 120-scenario parity & computed summary totals...")
    audit_stats = verify_audit_and_summary(repo_root, docs, reg, passages)
    log("      27 representative claim rows, 120 row-verified scenarios, and computed summary verified (OK)")

    log("\n[4/5] Testing SQLite gate, live /api/v1/answer & transactional corpus_refresh on t05-rc-v1.0...")
    verify_sqlite_and_refresh(repo_root)
    log("      Live /api/v1/answer gate and t05-rc-v1.0 corpus_refresh dry-run/apply verified (OK)")

    log("\n[5/5] Checking markdown & JSON formatting...")
    verify_formatting(repo_root)
    log("      0 trailing whitespace / EOF blank lines across T-05 artifacts (OK)")

    log("\n" + "=" * 72)
    log("SUCCESS: All Task T-05 validation & RC freeze checks passed cleanly.")
    log("=" * 72)
    return audit_stats


def main() -> int:
    validate_t05_suite(REPO_ROOT, verbose=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
