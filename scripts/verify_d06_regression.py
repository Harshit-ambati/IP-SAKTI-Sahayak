#!/usr/bin/env python3
"""
Task D-06 Verification Suite: Trilingual Translation Regression,
Post-T-04 Corpus Synchronization, Semantic Parity, Freeze Manifest,
and Final Language-Asset Truth Checks.

Usage:
    python -B scripts/verify_d06_regression.py
"""

import csv
import io
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
elif sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import verify_citation_parity as citation_suite  # noqa: E402
import verify_d05_freeze as freeze_suite  # noqa: E402

TRANS_DIR = REPO_ROOT / "data" / "translations"
CORPUS_PASSAGES = REPO_ROOT / "data" / "corpus" / "passages.csv"
FIXTURES_PATH = TRANS_DIR / "paired_answer_fixtures.json"
SCORES_PATH = TRANS_DIR / "multilingual_fidelity_scores.json"
SPEC_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "deepshika-d06-specification.md"
MODULE_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "03-deepshika.md"


def normalize_jur(val: str) -> str:
    s = str(val or "").strip()
    return "international_overview" if s.lower() == "international" else s


def check_no_trailing_whitespace(path: Path) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    bad = [i + 1 for i, line in enumerate(lines) if line != line.rstrip()]
    assert not bad, f"{path.relative_to(REPO_ROOT)}: trailing whitespace on lines {bad[:5]}"


def main() -> int:
    print("=" * 72)
    print("IP-SAKTI Sahayak: Task D-06 Final Trilingual Regression Verification")
    print("=" * 72)

    # 1. Re-run citation parity & schema compliance across EN/HI/TE (PAIR-001..PAIR-007)
    assert citation_suite.run_checks(), "verify_citation_parity.py failed"

    # 2. Verify exact post-T-04/T-05 corpus synchronization in paired_answer_fixtures.json
    with CORPUS_PASSAGES.open(encoding="utf-8", newline="") as f:
        corpus_rows = {row["passage_id"]: row for row in csv.DictReader(f)}
    assert len(corpus_rows) >= 39, f"Expected >= 39 corpus passages, found {len(corpus_rows)}"

    fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    assert len(fixtures) == 7, f"Expected 7 paired scenario sets, found {len(fixtures)}"

    synced_evidence_count = 0
    for pair in fixtures:
        pair_id = pair["pair_id"]
        id_tuples = {}
        for lang in ("en", "hi", "te"):
            evs = pair[lang].get("evidence", [])
            id_tuples[lang] = [(ev["passage_id"], ev["source_id"], ev["locator"]) for ev in evs]
            for ev in evs:
                pid = ev["passage_id"]
                assert pid in corpus_rows, f"{pair_id} ({lang}): unknown passage_id {pid}"
                crow = corpus_rows[pid]
                assert ev["source_id"] == crow["source_id"], (
                    f"{pair_id} ({lang}) {pid}: source_id drift {ev['source_id']} != {crow['source_id']}"
                )
                assert ev["jurisdiction"] == normalize_jur(crow["jurisdiction"]), (
                    f"{pair_id} ({lang}) {pid}: jurisdiction drift"
                )
                assert ev["source_title"] == crow["document_title"], (
                    f"{pair_id} ({lang}) {pid}: source_title drift"
                )
                assert ev["locator"] == crow["locator"], (
                    f"{pair_id} ({lang}) {pid}: locator drift {ev['locator']} != {crow['locator']}"
                )
                assert ev["source_url"] == crow["source_url"], (
                    f"{pair_id} ({lang}) {pid}: source_url drift"
                )
                assert ev["text"] == crow["paraphrased_content"], (
                    f"{pair_id} ({lang}) {pid}: evidence text drift against T-04 passages.csv"
                )
                synced_evidence_count += 1
        assert id_tuples["en"] == id_tuples["hi"] == id_tuples["te"], (
            f"{pair_id}: source/passage/locator parity mismatch across languages: {id_tuples}"
        )

    # Confirm updated RCA-023 (PAIR-003 Claim 2 -> PASS-022 Schedule Y Appendix I B) & RCA-024 (PAIR-004 PASS-019)
    pair3 = next(p for p in fixtures if p["pair_id"] == "PAIR-003")
    for lang in ("en", "hi", "te"):
        assert pair3[lang]["claims"][1]["evidence_ids"] == ["PASS-022"], (
            f"PAIR-003 ({lang}) claim[1] must cite PASS-022 (RCA-023), not PASS-018"
        )
        assert "Schedule Y Appendix I B" in pair3[lang]["claims"][1]["text"]

    pair4 = next(p for p in fixtures if p["pair_id"] == "PAIR-004")
    for lang in ("en", "hi", "te"):
        claim_text = pair4[lang]["claims"][2]["text"]
        assert "Paragraph 14 (Guiding Principles 2 3 & 6) & Paragraph 15" in claim_text, (
            f"PAIR-004 ({lang}) claim[2] still lacks T-04 PASS-019 locator"
        )
        assert "Paragraph 4.1" not in claim_text, f"PAIR-004 ({lang}) retains stale Paragraph 4.1"
    print(
        f"[PASS] Verified 100% post-T-04 corpus sync across {synced_evidence_count} evidence objects and PAIR-001..PAIR-007"
    )

    # 3. Verify EN/HI/TE UI dictionaries reflect T-04 treatise count, Schedule Y Appendix I B, and D-06 tag
    for locale in ("en", "hi", "te"):
        d = json.loads((TRANS_DIR / f"ui_strings_{locale}.json").read_text(encoding="utf-8"))
        assert d["brand"]["version_tag"] == "v1.0.0-d06", f"{locale}: expected v1.0.0-d06"
        q_ingr_help = d["intake"]["questions"]["q_ingr"]["help_text"]
        assert "54A-54D" in q_ingr_help, f"{locale}: q_ingr.help_text missing T-04 54A-54D range"
        phyto_ref = d["routes"]["phytopharmaceutical"]["statutory_ref"]
        assert "Schedule Y Appendix I B" in phyto_ref, f"{locale}: phyto statutory_ref missing Schedule Y Appendix I B"
    print("[PASS] Verified EN/HI/TE ui_strings T-04 updates (items 1-54 + 54A-54D, Schedule Y Appendix I B, v1.0.0-d06)")

    # 4. Verify frozen manifest & fidelity score ledger invariants
    manifest = freeze_suite.verify_frozen_manifest(REPO_ROOT)
    assert manifest["task_id"] == "D-06"
    assert manifest["prior_merged_phase"]["pr_url"].endswith("/pull/40")
    assert manifest["prior_merged_phase"]["merge_commit"] == "998f0251bea700b26c8725f4d3e5a880535189a1"

    scores = json.loads(SCORES_PATH.read_text(encoding="utf-8"))
    assert scores["task_id"] == "D-06"
    assert scores["legal_certification_claimed"] is False
    assert scores["external_legal_expert_count"] == 0
    assert scores["heldout_30_case_benchmark_scores"]["scored_variants_completed"] == 0
    assert scores["consenting_user_walkthrough_summary"]["external_participants_completed"] == 0
    assert scores["frozen_baseline_subset_scores"]["metrics"]["citation_parity_rate"] == 1.0
    print("[PASS] Verified d06-final-language-freeze-v1 manifest & honest fidelity ledger")

    # 5. Verify D-06 specification & module progress docs exist and have zero trailing whitespace
    spec_text = SPEC_PATH.read_text(encoding="utf-8")
    mod_text = MODULE_PATH.read_text(encoding="utf-8")
    assert "https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/40" in spec_text
    assert "998f0251bea700b26c8725f4d3e5a880535189a1" in spec_text
    assert "| D-05 | Merged |" in mod_text
    assert "| D-06 | Draft PR / Pending Peer Review |" in mod_text

    for rel in (
        "scripts/verify_d06_regression.py",
        "scripts/test_d06_e2e.mjs",
        "scripts/verify_d05_freeze.py",
        "data/translations/frozen_language_manifest.json",
        "data/translations/multilingual_fidelity_scores.json",
        "data/translations/README.md",
        "data/translations/paired_answer_fixtures.json",
        "data/translations/ui_strings_en.json",
        "data/translations/ui_strings_hi.json",
        "data/translations/ui_strings_te.json",
        "frontend/js/strings.js",
        "frontend/js/multilingual.js",
        "frontend/js/source-drawer.js",
        "frontend/screens/home.html",
        "frontend/screens/sources.html",
        "docs/work-plan/modules/deepshika-d06-specification.md",
        "docs/work-plan/modules/03-deepshika.md",
    ):
        check_no_trailing_whitespace(REPO_ROOT / rel)
    print("[PASS] Verified D-06 documentation links and zero trailing whitespace across all deliverables")
    print("=" * 72)
    print("SUCCESS: All Task D-06 final regression & language asset checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
