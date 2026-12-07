#!/usr/bin/env python3
"""
Task Sa-04 Verification Suite: Beta Checklist, Defect Ledger, Hi/Te Variant Plan & User Guide v1.

Verifies:
1. data/benchmark/beta_task_checklist.csv (10 cols, 14 checks) and beta_defect_log.csv (8 cols, 7 defects),
   with 100% referential integrity between checklist defect_or_blocker_id links and beta_defect_log.csv.
2. data/benchmark/multilingual_variant_plan.csv (13 cols, 30 canonical cases -> 60 hi/te variants):
   - Exact 10 development + 20 holdout split preserving canonical_scenarios.csv & frozen_split_manifest.json 100%
   - Exact category, jurisdiction, behavior, and route match against canonical_scenarios.csv
   - Valid D-05 PAIR-xxx alignment against data/translations/paired_answer_fixtures.json
3. docs/user-guide.md completeness, explicit SYNTHETIC INPUT screenshot markings, honest disclosure of
   MOCK_MODE / no PDF export / pending Su-04 deletion CLI, and zero PII / zero trailing whitespace.
4. Reproducible live checks:
   - Offline SQLite schema seeding + H-02 3-passage activation (PASS-002, PASS-003, PASS-004 active vs 36 staged)
   - FTS5 match on 'knowledge' -> PASS-002 and audit_events zero-knowledge schema check
   - Frontend transient session cleanup check (state.js sakti_answer_ctx + no localStorage persistence)
   - Intact Sa-03 freeze (validate_sa03.py) and D-05 freeze (verify_d05_freeze.py).

Usage:
    python scripts/validate_sa04.py
"""

import csv
import json
import re
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from backend.app.db.activate_h02 import activate_h02  # noqa: E402
from backend.app.db.init_db import seed_fixtures, seed_real_corpus_if_available  # noqa: E402
import validate_sa03  # noqa: E402
import verify_d05_freeze  # noqa: E402

BETA_CHECKLIST_PATH = REPO_ROOT / "data" / "benchmark" / "beta_task_checklist.csv"
BETA_DEFECTS_PATH = REPO_ROOT / "data" / "benchmark" / "beta_defect_log.csv"
VARIANT_PLAN_PATH = REPO_ROOT / "data" / "benchmark" / "multilingual_variant_plan.csv"
SCENARIOS_PATH = REPO_ROOT / "data" / "benchmark" / "canonical_scenarios.csv"
MANIFEST_PATH = REPO_ROOT / "data" / "benchmark" / "frozen_split_manifest.json"
PAIRED_FIXTURES_PATH = REPO_ROOT / "data" / "translations" / "paired_answer_fixtures.json"
USER_GUIDE_PATH = REPO_ROOT / "docs" / "user-guide.md"
SA04_SPEC_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "sabeena-sa04-specification.md"
MODULE_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "05-sabeena.md"
BENCHMARK_README_PATH = REPO_ROOT / "data" / "benchmark" / "README.md"
STATE_JS_PATH = REPO_ROOT / "frontend" / "js" / "state.js"
SCHEMA_SQL_PATH = REPO_ROOT / "backend" / "app" / "db" / "schema.sql"


def read_dict_csv(path: Path, expected_cols: int, expected_rows: int) -> list[dict]:
    with open(path, mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames and len(reader.fieldnames) == expected_cols, (
            f"{path.name}: expected {expected_cols} columns, got {len(reader.fieldnames or [])}"
        )
        rows = list(reader)
        assert len(rows) == expected_rows, f"{path.name}: expected {expected_rows} rows, got {len(rows)}"
        for i, row in enumerate(rows, start=1):
            for k, v in row.items():
                assert v is not None and v.strip() != "", f"{path.name} row {i} empty column '{k}'"
        return rows


def check_trailing_whitespace(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    bad = [idx + 1 for idx, ln in enumerate(lines) if ln.endswith(" ") or ln.endswith("\t")]
    assert not bad, f"{path.name}: trailing whitespace on lines {bad}"


def check_sqlite_h02_activation() -> dict:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA_SQL_PATH.read_text(encoding="utf-8"))
    seed_fixtures(conn)
    seed_real_corpus_if_available(conn)
    activated = activate_h02(conn)
    assert activated == ("PASS-002", "PASS-003", "PASS-004"), f"Unexpected H-02 activation: {activated}"

    active_real_passages = conn.execute(
        "SELECT COUNT(*) FROM passages WHERE is_synthetic = 0 AND activated = 1"
    ).fetchone()[0]
    staged_real_passages = conn.execute(
        "SELECT COUNT(*) FROM passages WHERE is_synthetic = 0 AND activated = 0"
    ).fetchone()[0]
    assert active_real_passages == 3, f"Expected 3 active real passages, got {active_real_passages}"
    assert staged_real_passages == 36, f"Expected 36 staged/quarantined real passages, got {staged_real_passages}"

    fts_hits = conn.execute(
        "SELECT p.passage_id FROM passages_fts f JOIN passages p ON p.rowid = f.rowid "
        "WHERE passages_fts MATCH ? AND p.activated = 1 AND p.is_synthetic = 0",
        ("knowledge",),
    ).fetchall()
    assert [r[0] for r in fts_hits] == ["PASS-002"], f"Unexpected FTS5 match: {fts_hits}"

    audit_cols = [r[1] for r in conn.execute("PRAGMA table_info(audit_events)").fetchall()]
    assert audit_cols == [
        "audit_id", "request_id", "timestamp", "route", "jurisdiction", "evidence_ids", "versions", "status"
    ], f"Unexpected audit_events columns: {audit_cols}"
    conn.close()
    return {"activated": activated, "active_real": active_real_passages, "staged_real": staged_real_passages}


def check_privacy_boundaries():
    state_txt = STATE_JS_PATH.read_text(encoding="utf-8")
    assert "localStorage." not in state_txt and "document.cookie" not in state_txt
    assert 'sessionStorage.removeItem("sakti_answer_ctx")' in state_txt


def main() -> int:
    print("=" * 74)
    print("IP-SAKTI Sahayak: Sa-04 Beta Checklist, Hi/Te Plan & User Guide v1 Suite")
    print("=" * 74)

    # 1. Defect Log & Beta Checklist
    print("[1/6] Checking beta_defect_log.csv and beta_task_checklist.csv...")
    defects = read_dict_csv(BETA_DEFECTS_PATH, 8, 7)
    defect_ids = [d["defect_id"] for d in defects]
    assert defect_ids == [f"DEF-SA04-{i:03d}" for i in range(1, 8)]
    defect_set = set(defect_ids)

    checks = read_dict_csv(BETA_CHECKLIST_PATH, 10, 14)
    check_ids = [c["check_id"] for c in checks]
    assert check_ids == [f"BETA-{i:03d}" for i in range(1, 15)]
    valid_statuses = {"PASS", "PARTIAL", "BLOCKED"}
    for c in checks:
        assert c["observed_status"] in valid_statuses, f"Invalid status in {c['check_id']}"
        if c["defect_or_blocker_id"] != "none":
            for did in c["defect_or_blocker_id"].split(";"):
                assert did in defect_set, f"{c['check_id']} references unknown defect ID '{did}'"
    print("      beta_defect_log.csv:    8 cols, 7 open defects verified (OK)")
    print("      beta_task_checklist.csv: 10 cols, 14 checks verified (OK)")

    # 2. Multilingual 30-Case / 60-Variant Plan
    print("\n[2/6] Checking multilingual_variant_plan.csv (10 dev + 20 holdout -> 60 hi/te variants)...")
    with open(SCENARIOS_PATH, mode="r", encoding="utf-8", newline="") as f:
        canonical = {r["case_id"]: r for r in csv.DictReader(f)}
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    frozen_cases = manifest["frozen_cases"]
    paired_ids = {p["pair_id"] for p in json.loads(PAIRED_FIXTURES_PATH.read_text(encoding="utf-8"))}

    mvars = read_dict_csv(VARIANT_PLAN_PATH, 13, 30)
    assert [m["variant_plan_id"] for m in mvars] == [f"MVAR-{i:03d}" for i in range(1, 31)]
    seen_cids = set()
    split_counts = {"development": 0, "holdout": 0}
    holdout_safety_selected = 0

    for m in mvars:
        cid = m["case_id"]
        assert cid in canonical, f"Unknown canonical case_id: {cid}"
        assert cid not in seen_cids, f"Duplicate case_id in multilingual_variant_plan.csv: {cid}"
        seen_cids.add(cid)

        sc = canonical[cid]
        fc = frozen_cases[cid]
        assert m["frozen_split"] == sc["split"] == fc["split"], f"{cid}: frozen split altered!"
        assert m["category"] == sc["category"] == fc["category"]
        assert m["jurisdiction_requested"] == sc["jurisdiction_requested"] == fc["jurisdiction_requested"]
        assert m["expected_behavior"] == sc["expected_behavior"] == fc["expected_behavior"]
        assert m["provisional_route"] == sc["provisional_route"] == fc["provisional_route"]

        split_counts[m["frozen_split"]] += 1
        if m["frozen_split"] == "holdout" and m["expected_behavior"] in {"abstained", "referral"}:
            holdout_safety_selected += 1

        pair_ref = m["d05_aligned_pair_id"]
        assert pair_ref == "none" or pair_ref in paired_ids, f"Unknown D-05 pair_id: {pair_ref}"

    assert split_counts == {"development": 10, "holdout": 20}, f"Unexpected split counts: {split_counts}"
    assert holdout_safety_selected >= 10, f"Too few holdout abstention/referral cases: {holdout_safety_selected}"
    print(f"      30 cases (10 dev / 20 holdout -> 60 variants); holdout abstention/referral={holdout_safety_selected}; 0 split drift (OK)")

    # 3. User Guide v1 Audit
    print("\n[3/6] Auditing docs/user-guide.md coverage, synthetic markings, and whitespace...")
    guide_text = USER_GUIDE_PATH.read_text(encoding="utf-8")
    guide_lower = guide_text.lower()
    for required_topic in ("intake", "jurisdiction", "citations", "limitations", "abstention", "referral", "data deletion"):
        assert required_topic in guide_lower, f"User Guide missing required topic: '{required_topic}'"
    assert guide_text.count("SYNTHETIC") >= 5, "User Guide walkthrough panels must explicitly mark synthetic inputs"
    assert "no PDF export" in guide_text or "no pdf export" in guide_lower
    assert "Su-04" in guide_text and "MOCK_MODE = true" in guide_text
    assert not re.search(r"\b(?:\+91[\-\s]?)?[6-9]\d{9}\b", guide_text), "Possible phone PII in user-guide.md"
    for md in (USER_GUIDE_PATH, SA04_SPEC_PATH, MODULE_PATH, BENCHMARK_README_PATH):
        check_trailing_whitespace(md)
    print("      All 7 core guide sections, synthetic markers, and 0 trailing whitespace verified (OK)")

    # 4. Offline SQLite H-02 Pilot & Privacy Checks
    print("\n[4/6] Running offline SQLite H-02 activation, FTS5, and privacy boundary checks...")
    sql_res = check_sqlite_h02_activation()
    check_privacy_boundaries()
    print(f"      SQLite H-02 activation {sql_res['activated']}: {sql_res['active_real']} active / {sql_res['staged_real']} staged; FTS5 & privacy OK")

    # 5. Confirm Sa-03 Freeze Still Intact
    print("\n[5/6] Confirming prior Sa-03 120-case freeze and isolation invariants remain intact...")
    validate_sa03.validate_sa03_suite(REPO_ROOT, verbose=False)
    print("      Sa-03 120-case freeze, 69 safety rows, and holdout isolation intact (OK)")

    # 6. Confirm D-05 Language Freeze Still Intact
    print("\n[6/6] Confirming D-05 language asset manifest digests remain intact...")
    d05_rc = verify_d05_freeze.main()
    assert d05_rc == 0, f"verify_d05_freeze failed with exit code {d05_rc}"

    print("\n" + "=" * 74)
    print("SUCCESS: All Task Sa-04 beta, hi/te variant plan, and User Guide v1 checks passed.")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    sys.exit(main())
