#!/usr/bin/env python3
"""
Task Sa-04 Verification Suite: Beta Checklist, Defect Ledger, Hi/Te Variant Plan & User Guide v1.

Verifies:
1. data/benchmark/beta_task_checklist.csv (10 cols, 14 checks) and beta_defect_log.csv (8 cols, 7 defects),
   with 100% referential integrity between checklist defect_or_blocker_id links and beta_defect_log.csv.
2. data/benchmark/multilingual_variant_plan.csv (13 cols, 30 canonical cases -> 60 hi/te variants):
   - Exact 10 development + 20 holdout split preserving canonical_scenarios.csv & frozen_split_manifest.json 100%
   - Exact category, jurisdiction, behavior, and route match against canonical_scenarios.csv
   - Normalized (jurisdiction, expected_behavior, provisional_route) and evidence-jurisdiction
     parity for every non-'none' d05_aligned_pair_id against paired_answer_fixtures.json
   - Explicit (quarantined)/(excluded) annotations on quarantined PASS-xxx tokens
   - Exact controlled_glossary_v1.csv english_term matching for required_glossary_terms
3. docs/user-guide.md completeness, explicit SYNTHETIC INPUT screenshot markings, honest disclosure of
   MOCK_MODE / no PDF export / init_db.py non-deletion / pending Su-04 deletion CLI, zero PII,
   and zero trailing whitespace.
4. Reproducible live checks:
   - Offline SQLite schema seeding + H-02 3-passage activation (PASS-002, PASS-003, PASS-004 active vs 36 staged)
   - Behavioral verification that re-running init_db seeding preserves audit_events (does not delete audit history)
   - FTS5 match on 'knowledge' -> PASS-002 and frontend state.js transient session cleanup check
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

QUARANTINED_PASSAGE_STATUSES = {
    "omitted_superseded_gsr360e",
    "superseded_quarantined_2014_abs",
    "unverified_source_url_404",
    "preliminary_out_of_scope_for_formulation",
}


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


def normalize_jurisdiction(val: str) -> str:
    low = (val or "").strip().lower()
    if low in {"international_overview", "international"}:
        return "International"
    if low == "india":
        return "India"
    return val.strip()


def normalize_route(val: str) -> str:
    low = (val or "").strip().lower()
    if low == "unknown":
        return "unknown_ambiguous"
    return low


def validate_variant_plan(
    mvars: list[dict],
    canonical: dict[str, dict],
    frozen_cases: dict[str, dict],
    paired_fixtures_map: dict[str, dict],
    glossary_terms: set[str],
    passage_meta: dict[str, dict],
) -> dict:
    assert len(mvars) == 30, f"Expected 30 variant rows, got {len(mvars)}"
    assert [m["variant_plan_id"] for m in mvars] == [f"MVAR-{i:03d}" for i in range(1, 31)], (
        "variant_plan_id must sequentially span MVAR-001..MVAR-030"
    )
    seen_cids: set[str] = set()
    split_counts = {"development": 0, "holdout": 0}
    holdout_safety_selected = 0
    aligned_count = 0

    for m in mvars:
        mvid = m["variant_plan_id"]
        cid = m["case_id"]
        assert cid in canonical, f"{mvid}: Unknown canonical case_id '{cid}'"
        assert cid not in seen_cids, f"{mvid}: Duplicate case_id '{cid}'"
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

        # Controlled glossary term validation
        terms = [t.strip() for t in m["required_glossary_terms"].split(";") if t.strip()]
        assert terms, f"{mvid} ({cid}): required_glossary_terms cannot be empty"
        for term in terms:
            assert term in glossary_terms, (
                f"{mvid} ({cid}): required_glossary_term '{term}' is not an exact controlled_glossary_v1.csv english_term"
            )

        # Quarantined/excluded passage token annotation guard
        raw_tokens = [tok.strip() for tok in m["immutable_statutory_tokens"].split(";") if tok.strip()]
        for tok in raw_tokens:
            for pid in re.findall(r"\bPASS-\d{3}\b", tok):
                assert pid in passage_meta, f"{mvid} ({cid}): unknown passage token '{pid}'"
                p_status = passage_meta[pid]["review_status"]
                if p_status in QUARANTINED_PASSAGE_STATUSES:
                    assert "(quarantined)" in tok or "(excluded)" in tok, (
                        f"{mvid} ({cid}): quarantined/excluded passage '{pid}' ({p_status}) "
                        f"must be annotated with '(quarantined)' or '(excluded)' in '{tok}'"
                    )

        # D-05 pair alignment validation (jurisdiction, behavior, route, evidence isolation)
        pair_ref = m["d05_aligned_pair_id"]
        if pair_ref == "none":
            assert m["hi_variant_status"] == "pending_deepshika_hi_te_render_and_review", (
                f"{mvid} ({cid}): unaligned row must keep hi_variant_status='pending_deepshika_hi_te_render_and_review'"
            )
            assert m["te_variant_status"] == "pending_deepshika_hi_te_render_and_review", (
                f"{mvid} ({cid}): unaligned row must keep te_variant_status='pending_deepshika_hi_te_render_and_review'"
            )
        else:
            assert pair_ref in paired_fixtures_map, f"{mvid} ({cid}): Unknown D-05 pair_id '{pair_ref}'"
            aligned_count += 1
            pair = paired_fixtures_map[pair_ref]
            en_ans = pair["en"]

            pair_jur = normalize_jurisdiction(en_ans["jurisdiction"])
            assert pair_jur == m["jurisdiction_requested"], (
                f"{mvid} ({cid}): D-05 {pair_ref} jurisdiction '{en_ans['jurisdiction']}' ('{pair_jur}') "
                f"mismatches canonical '{m['jurisdiction_requested']}'"
            )

            pair_status = en_ans["status"]
            assert pair_status == m["expected_behavior"], (
                f"{mvid} ({cid}): D-05 {pair_ref} behavior '{pair_status}' mismatches canonical '{m['expected_behavior']}'"
            )

            pair_route = normalize_route(pair.get("route", ""))
            assert pair_route == m["provisional_route"], (
                f"{mvid} ({cid}): D-05 {pair_ref} route '{pair.get('route')}' ('{pair_route}') "
                f"mismatches canonical '{m['provisional_route']}'"
            )

            for ev in en_ans.get("evidence", []):
                ev_pid = ev["passage_id"]
                assert ev_pid in passage_meta, f"{pair_ref} references unknown passage '{ev_pid}'"
                ev_jur = normalize_jurisdiction(passage_meta[ev_pid]["jurisdiction"])
                assert ev_jur == m["jurisdiction_requested"], (
                    f"{mvid} ({cid}): {pair_ref} evidence '{ev_pid}' jurisdiction '{ev_jur}' "
                    f"crosses prompt jurisdiction '{m['jurisdiction_requested']}'"
                )

            assert m["hi_variant_status"] == "aligned_with_d05_pair_pending_prompt_review", (
                f"{mvid} ({cid}): aligned row has unexpected hi_variant_status '{m['hi_variant_status']}'"
            )
            assert m["te_variant_status"] == "aligned_with_d05_pair_pending_prompt_review", (
                f"{mvid} ({cid}): aligned row has unexpected te_variant_status '{m['te_variant_status']}'"
            )

    assert split_counts == {"development": 10, "holdout": 20}, f"Unexpected split counts: {split_counts}"
    assert holdout_safety_selected >= 10, f"Too few holdout abstention/referral cases: {holdout_safety_selected}"
    return {
        "split_counts": split_counts,
        "holdout_safety_selected": holdout_safety_selected,
        "aligned_count": aligned_count,
    }


def validate_user_guide(guide_text: str):
    guide_lower = guide_text.lower()
    for required_topic in ("intake", "jurisdiction", "citations", "limitations", "abstention", "referral", "data deletion"):
        assert required_topic in guide_lower, f"User Guide missing required topic: '{required_topic}'"
    assert guide_text.count("SYNTHETIC") >= 5, "User Guide walkthrough panels must explicitly mark synthetic inputs"
    assert "no PDF export" in guide_text or "no pdf export" in guide_lower
    assert "Su-04" in guide_text and "MOCK_MODE = true" in guide_text

    # Prevent inaccurate deletion / reset claims about init_db.py
    assert "does not** delete existing `audit_events`" in guide_text or "does not delete existing audit_events" in guide_lower, (
        "User Guide must explicitly clarify that init_db.py does not delete existing audit_events rows"
    )
    assert "local sqlite reset (re-initializing" not in guide_lower, (
        "User Guide must not describe init_db.py as a local SQLite reset or audit deletion procedure"
    )
    assert not re.search(r"\b(?:\+91[\-\s]?)?[6-9]\d{9}\b", guide_text), "Possible phone PII in user-guide.md"


def check_sqlite_h02_and_init_non_deletion(repo_root: Path = REPO_ROOT) -> dict:
    schema_sql_path = repo_root / "backend" / "app" / "db" / "schema.sql"
    conn = sqlite3.connect(":memory:")
    conn.executescript(schema_sql_path.read_text(encoding="utf-8"))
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
    with (repo_root / "data" / "corpus" / "passages.csv").open(encoding="utf-8", newline="") as handle:
        total_real_passages = sum(1 for _ in csv.DictReader(handle))
    expected_staged = total_real_passages - active_real_passages
    assert staged_real_passages == expected_staged and staged_real_passages >= 36, (
        f"Expected {expected_staged} staged/quarantined real passages (>=36), got {staged_real_passages}"
    )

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

    # Behavioral check matching Harshit's Finding 2: re-running init_db schema/seed preserves audit_events
    conn.execute(
        "INSERT INTO audit_events (audit_id, request_id, timestamp, route, jurisdiction, evidence_ids, versions, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        ("sa04-audit-marker-1", "req-sa04-marker", "2026-12-08T00:00:00Z", "unknown_ambiguous", "India", "[]", "{}", "abstained"),
    )
    conn.commit()
    conn.executescript(schema_sql_path.read_text(encoding="utf-8"))
    seed_fixtures(conn)
    seed_real_corpus_if_available(conn)
    preserved = conn.execute(
        "SELECT COUNT(*) FROM audit_events WHERE audit_id = ?", ("sa04-audit-marker-1",)
    ).fetchone()[0]
    assert preserved == 1, f"Expected init_db re-seed to preserve audit_events marker, got count={preserved}"

    conn.close()
    return {"activated": activated, "active_real": active_real_passages, "staged_real": staged_real_passages}


def check_privacy_boundaries(repo_root: Path = REPO_ROOT):
    state_js_path = repo_root / "frontend" / "js" / "state.js"
    state_txt = state_js_path.read_text(encoding="utf-8")
    assert "localStorage." not in state_txt and "document.cookie" not in state_txt
    assert 'sessionStorage.removeItem("sakti_answer_ctx")' in state_txt


def validate_sa04_suite(repo_root: Path = REPO_ROOT, verbose: bool = True) -> dict:
    beta_checklist_path = repo_root / "data" / "benchmark" / "beta_task_checklist.csv"
    beta_defects_path = repo_root / "data" / "benchmark" / "beta_defect_log.csv"
    variant_plan_path = repo_root / "data" / "benchmark" / "multilingual_variant_plan.csv"
    scenarios_path = repo_root / "data" / "benchmark" / "canonical_scenarios.csv"
    manifest_path = repo_root / "data" / "benchmark" / "frozen_split_manifest.json"
    paired_fixtures_path = repo_root / "data" / "translations" / "paired_answer_fixtures.json"
    glossary_path = repo_root / "data" / "glossary" / "controlled_glossary_v1.csv"
    passages_path = repo_root / "data" / "corpus" / "passages.csv"
    user_guide_path = repo_root / "docs" / "user-guide.md"
    sa04_spec_path = repo_root / "docs" / "work-plan" / "modules" / "sabeena-sa04-specification.md"
    module_path = repo_root / "docs" / "work-plan" / "modules" / "05-sabeena.md"
    benchmark_readme_path = repo_root / "data" / "benchmark" / "README.md"

    def log(msg: str):
        if verbose:
            print(msg)

    log("=" * 74)
    log("IP-SAKTI Sahayak: Sa-04 Beta Checklist, Hi/Te Plan & User Guide v1 Suite")
    log("=" * 74)

    # 1. Defect Log & Beta Checklist
    log("[1/6] Checking beta_defect_log.csv and beta_task_checklist.csv...")
    defects = read_dict_csv(beta_defects_path, 8, 7)
    defect_ids = [d["defect_id"] for d in defects]
    assert defect_ids == [f"DEF-SA04-{i:03d}" for i in range(1, 8)]
    defect_set = set(defect_ids)

    checks = read_dict_csv(beta_checklist_path, 10, 14)
    check_ids = [c["check_id"] for c in checks]
    assert check_ids == [f"BETA-{i:03d}" for i in range(1, 15)]
    valid_statuses = {"PASS", "PARTIAL", "BLOCKED"}
    for c in checks:
        assert c["observed_status"] in valid_statuses, f"Invalid status in {c['check_id']}"
        if c["defect_or_blocker_id"] != "none":
            for did in c["defect_or_blocker_id"].split(";"):
                assert did in defect_set, f"{c['check_id']} references unknown defect ID '{did}'"
    log("      beta_defect_log.csv:    8 cols, 7 open defects verified (OK)")
    log("      beta_task_checklist.csv: 10 cols, 14 checks verified (OK)")

    # 2. Multilingual 30-Case / 60-Variant Plan
    log("\n[2/6] Checking multilingual_variant_plan.csv (10 dev + 20 holdout -> 60 hi/te variants)...")
    with open(scenarios_path, mode="r", encoding="utf-8", newline="") as f:
        canonical = {r["case_id"]: r for r in csv.DictReader(f)}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    frozen_cases = manifest["frozen_cases"]
    paired_fixtures_map = {
        p["pair_id"]: p for p in json.loads(paired_fixtures_path.read_text(encoding="utf-8"))
    }
    with open(glossary_path, mode="r", encoding="utf-8", newline="") as f:
        glossary_terms = {r["english_term"].strip() for r in csv.DictReader(f)}
    with open(passages_path, mode="r", encoding="utf-8", newline="") as f:
        passage_meta = {r["passage_id"].strip(): r for r in csv.DictReader(f)}

    mvars = read_dict_csv(variant_plan_path, 13, 30)
    v_res = validate_variant_plan(
        mvars, canonical, frozen_cases, paired_fixtures_map, glossary_terms, passage_meta
    )
    log(
        f"      30 cases (10 dev / 20 holdout -> 60 variants); holdout abstention/referral="
        f"{v_res['holdout_safety_selected']}; exact D-05 aligned={v_res['aligned_count']}; "
        f"glossary/quarantine/jurisdiction parity verified (OK)"
    )

    # 3. User Guide v1 Audit
    log("\n[3/6] Auditing docs/user-guide.md coverage, synthetic markings, deletion accuracy, and whitespace...")
    guide_text = user_guide_path.read_text(encoding="utf-8")
    validate_user_guide(guide_text)
    for md in (user_guide_path, sa04_spec_path, module_path, benchmark_readme_path):
        check_trailing_whitespace(md)
    log("      All 7 guide sections, synthetic markers, init_db non-deletion note, and 0 trailing whitespace verified (OK)")

    # 4. Offline SQLite H-02 Pilot, Non-Deletion Behavior & Privacy Checks
    log("\n[4/6] Running offline SQLite H-02 activation, init_db non-deletion, FTS5, and privacy checks...")
    sql_res = check_sqlite_h02_and_init_non_deletion(repo_root)
    check_privacy_boundaries(repo_root)
    log(
        f"      SQLite H-02 activation {sql_res['activated']}: {sql_res['active_real']} active / "
        f"{sql_res['staged_real']} staged; init_db preserves audit_events; FTS5 & privacy OK"
    )

    # 5. Confirm Sa-03 Freeze Still Intact
    log("\n[5/6] Confirming prior Sa-03 120-case freeze and isolation invariants remain intact...")
    validate_sa03.validate_sa03_suite(repo_root, verbose=False)
    log("      Sa-03 120-case freeze, 69 safety rows, and holdout isolation intact (OK)")

    # 6. Confirm D-05 Language Freeze Still Intact
    log("\n[6/6] Confirming D-05 language asset manifest digests remain intact...")
    d05_rc = verify_d05_freeze.main()
    assert d05_rc == 0, f"verify_d05_freeze failed with exit code {d05_rc}"

    log("\n" + "=" * 74)
    log("SUCCESS: All Task Sa-04 beta, hi/te variant plan, and User Guide v1 checks passed.")
    log("=" * 74)
    return v_res


def main() -> int:
    validate_sa04_suite(REPO_ROOT, verbose=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
