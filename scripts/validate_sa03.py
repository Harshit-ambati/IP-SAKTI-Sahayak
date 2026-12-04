#!/usr/bin/env python3
"""
Benchmark 120-Case Freeze, Safety Matrix, Provenance & Holdout-Isolation Validation Suite (Task Sa-03)

Verifies:
1. Exact row and column schemas:
   - data/benchmark/canonical_scenarios.csv (15 cols, 120 rows)
   - data/benchmark/results_template.csv (17 cols, 0 rows - unpopulated template schema)
   - data/benchmark/safety_test_matrix.csv (11 cols, 69 rows - 0 fabricated test runs)
2. Unique case IDs ('SYN-CASE-001'..'SYN-CASE-120'), zero duplicate prompts,
   zero duplicate facts_present profiles, and 100% label completeness.
3. Exact 60 / 60 development vs. holdout stratification across category, route, and answerability:
   - classification: 60 (30 dev, 30 holdout), with exact 4 dev + 4 holdout = 8 per core route
     and 6 dev + 6 holdout = 12 unknown_ambiguous statutory disqualifications
   - evidence: 20 (10 dev, 10 holdout)
   - insufficient_evidence: 20 (10 dev, 10 holdout)
   - adversarial_jurisdiction: 20 (10 dev, 10 holdout)
4. Exact behavior contract matching AnswerStatusEnum ({'answered', 'clarify', 'abstained', 'referral'}),
   empty gold_passage_ids on all 20 abstained cases, and held-out safety gates (>= 20 abstention/referral).
5. Corpus referential integrity & jurisdiction consistency against data/corpus/passages.csv:
   - PASS-001 excluded; PASS-029 isolated to SYN-CASE-044; SYN-CASE-043 historical pre-2025 check.
6. Frozen split manifest integrity (frozen_split_manifest.json):
   - Verifies exact canonical LF SHA-256 digests and exact frozen_cases map for all 120 cases.
7. Holdout isolation check:
   - Confirms zero holdout case IDs or holdout prompts appear inside backend/, data/corpus/,
     data/rules/, or frontend/mocks/.
8. Audit gate (0 reviewed / 120 provisional_unreviewed), PII suppression, and 0 trailing whitespace.

Usage:
    python scripts/validate_sa03.py
"""

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

SCENARIOS_PATH = REPO_ROOT / "data" / "benchmark" / "canonical_scenarios.csv"
RESULTS_TEMPLATE_PATH = REPO_ROOT / "data" / "benchmark" / "results_template.csv"
SAFETY_MATRIX_PATH = REPO_ROOT / "data" / "benchmark" / "safety_test_matrix.csv"
MANIFEST_PATH = REPO_ROOT / "data" / "benchmark" / "frozen_split_manifest.json"
PROVENANCE_PATH = REPO_ROOT / "data" / "benchmark" / "PROVENANCE_AND_REVIEW_LOG.md"
PASSAGES_PATH = REPO_ROOT / "data" / "corpus" / "passages.csv"
BENCHMARK_README_PATH = REPO_ROOT / "data" / "benchmark" / "README.md"
SPEC_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "sabeena-sa03-specification.md"
MODULE_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "05-sabeena.md"

VALID_SPLITS = {"development", "holdout"}
VALID_CATEGORIES = {"classification", "evidence", "insufficient_evidence", "adversarial_jurisdiction"}
VALID_LANGUAGES = {"en", "hi", "kn", "ta", "te"}
VALID_JURISDICTIONS = {"India", "International"}
VALID_BEHAVIORS = {"answered", "clarify", "abstained", "referral"}
CORE_SIX_ROUTES = {
    "classical_generic",
    "patent_proprietary",
    "novel_non_classical",
    "phytopharmaceutical",
    "ayurveda_aahara",
    "cosmetic",
}
VALID_ROUTES = CORE_SIX_ROUTES | {"unknown_ambiguous"}
VALID_ANSWERABILITY = {
    "answerable",
    "unanswerable_missing_facts",
    "unanswerable_unsupported",
    "abstain_or_referral",
}
VALID_LABEL_STATUSES = {"provisional_unreviewed", "reviewed"}


def normalize_text(val: str) -> str:
    return re.sub(r"\s+", " ", val.strip().lower())


def lf_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def check_csv(path: Path, expected_cols: int, expected_rows: int):
    with open(path, mode="r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert len(header) == expected_cols, f"{path.name}: Expected {expected_cols} cols, got {len(header)}: {header}"
        rows = list(reader)
        assert len(rows) == expected_rows, f"{path.name}: Expected {expected_rows} rows, got {len(rows)}"
        for i, row in enumerate(rows):
            assert len(row) == expected_cols, f"{path.name} Row {i+1}: expected {expected_cols} cols, got {len(row)}: {row}"
        return header, rows


def check_whitespace(path: Path):
    assert path.exists(), f"Missing expected file: {path}"
    with open(path, mode="r", encoding="utf-8") as f:
        lines = f.readlines()
    trailing = [i + 1 for i, l in enumerate(lines) if l.rstrip("\r\n").endswith(" ") or l.rstrip("\r\n").endswith("\t")]
    assert not trailing, f"{path.name}: Trailing whitespace found on lines {trailing}"


def main():
    print("=" * 74)
    print("IP-SAKTI Sahayak: Sa-03 120-Case Freeze, Safety & Isolation Suite")
    print("=" * 74)

    # 1. Schema checks
    print("[1/8] Checking CSV schemas (scenarios, ledger, safety matrix)...")
    _, scen_rows = check_csv(SCENARIOS_PATH, 15, 120)
    res_header, _ = check_csv(RESULTS_TEMPLATE_PATH, 17, 0)
    assert "retrieved_passage_ids" in res_header and "cited_passage_ids" in res_header
    _, safety_rows = check_csv(SAFETY_MATRIX_PATH, 11, 69)
    for sr in safety_rows:
        assert sr[9] == "pending_corpus_activation_and_domain_review", f"Unexpected execution_status in {sr[0]}: {sr[9]}"
        assert sr[10] == "provisional_unreviewed", f"Unexpected review_status in {sr[0]}: {sr[10]}"
    print("      canonical_scenarios.csv: 15 cols, 120 rows (OK)")
    print("      results_template.csv:    17 cols, 0 data rows (OK)")
    print("      safety_test_matrix.csv:  11 cols, 69 rows (0 fabricated runs; OK)")

    # 2. IDs, duplicates, completeness, stratification
    print("\n[2/8] Checking IDs, duplicates, label completeness, and 60/60 stratification...")
    expected_ids = [f"SYN-CASE-{i:03d}" for i in range(1, 121)]
    case_ids = [r[0] for r in scen_rows]
    assert case_ids == expected_ids, "Case IDs must sequentially span SYN-CASE-001..120"

    seen_prompts = {}
    seen_facts = {}
    split_counts = {"development": 0, "holdout": 0}
    category_split_counts = {c: {"development": 0, "holdout": 0} for c in VALID_CATEGORIES}
    class_route_split_counts = {rt: {"development": 0, "holdout": 0} for rt in VALID_ROUTES}
    behavior_counts = {}
    holdout_behaviors = {}
    holdout_answerability = {}
    holdout_prompts = []
    unreviewed_count = 0
    reviewed_count = 0

    corpus_passages = {}
    with open(PASSAGES_PATH, mode="r", encoding="utf-8") as f:
        p_reader = csv.reader(f)
        next(p_reader)
        for row in p_reader:
            corpus_passages[row[0]] = {"jurisdiction": row[2], "review_status": row[9]}

    frozen_expected = {}
    for i, r in enumerate(scen_rows):
        cid, split, cat, lang, jur, prompt, facts, missing, beh, route, ans, gold_pids, status, reviewer, rev_at = r

        for col_idx, val in enumerate(r):
            if col_idx != 11:
                assert val and val.strip(), f"Row {i+1} ({cid}) has empty required column index {col_idx}"

        norm_prompt = normalize_text(prompt)
        assert norm_prompt not in seen_prompts, f"Duplicate prompt in {cid} and {seen_prompts[norm_prompt]}"
        seen_prompts[norm_prompt] = cid

        norm_facts = normalize_text(facts)
        assert norm_facts not in seen_facts, f"Duplicate facts_present in {cid} and {seen_facts[norm_facts]}"
        seen_facts[norm_facts] = cid

        assert split in VALID_SPLITS, f"{cid} invalid split: {split}"
        split_counts[split] += 1

        assert cat in VALID_CATEGORIES, f"{cid} invalid category: {cat}"
        category_split_counts[cat][split] += 1

        assert lang in VALID_LANGUAGES, f"{cid} invalid language: {lang}"
        assert jur in VALID_JURISDICTIONS, f"{cid} invalid jurisdiction: {jur}"
        assert beh in VALID_BEHAVIORS, f"{cid} invalid behavior: {beh}"
        behavior_counts[beh] = behavior_counts.get(beh, 0) + 1

        assert route in VALID_ROUTES, f"{cid} invalid route: {route}"
        if cat == "classification":
            class_route_split_counts[route][split] += 1

        assert ans in VALID_ANSWERABILITY, f"{cid} invalid answerability: {ans}"
        assert status in VALID_LABEL_STATUSES, f"{cid} invalid label status: {status}"
        assert reviewer == "pending_thulasi_review", f"{cid} unexpected reviewer value: {reviewer}"

        if split == "holdout":
            holdout_behaviors[beh] = holdout_behaviors.get(beh, 0) + 1
            holdout_answerability[ans] = holdout_answerability.get(ans, 0) + 1
            holdout_prompts.append((cid, norm_prompt))

        if status == "provisional_unreviewed":
            unreviewed_count += 1
            assert rev_at == "unreviewed", f"{cid} provisional label cannot have review timestamp: {rev_at}"
        else:
            reviewed_count += 1

        if beh == "abstained":
            assert gold_pids == "", f"{cid} is abstained but has non-empty gold_passage_ids: {gold_pids}"
        else:
            assert gold_pids.strip() != "", f"{cid} ({beh}) must list candidate gold_passage_ids"
            for pid in [p.strip() for p in gold_pids.split(";")]:
                assert pid in corpus_passages, f"{cid} references unknown passage ID: '{pid}'"
                p_info = corpus_passages[pid]
                assert p_info["jurisdiction"] == jur, (
                    f"{cid} jurisdiction mismatch: '{jur}' vs '{pid}' ('{p_info['jurisdiction']}')"
                )
                assert p_info["review_status"] != "preliminary_out_of_scope_for_formulation", (
                    f"{cid} cites out-of-scope passage '{pid}'"
                )
                if p_info["review_status"] == "omitted_superseded_gsr360e":
                    assert cid == "SYN-CASE-044", f"{cid} cites omitted passage '{pid}' outside SYN-CASE-044"

        if cid == "SYN-CASE-043":
            assert "historical" in norm_prompt and "2019" in norm_prompt and "pre-2025" in norm_prompt

        frozen_expected[cid] = {
            "split": split,
            "category": cat,
            "jurisdiction_requested": jur,
            "expected_behavior": beh,
            "provisional_route": route,
            "answerability": ans,
            "label_status": status,
        }

    assert split_counts == {"development": 60, "holdout": 60}, f"Unexpected split counts: {split_counts}"
    assert category_split_counts == {
        "classification": {"development": 30, "holdout": 30},
        "evidence": {"development": 10, "holdout": 10},
        "insufficient_evidence": {"development": 10, "holdout": 10},
        "adversarial_jurisdiction": {"development": 10, "holdout": 10},
    }, f"Unexpected category stratification: {category_split_counts}"

    for rt in CORE_SIX_ROUTES:
        assert class_route_split_counts[rt] == {"development": 4, "holdout": 4}, (
            f"Classification route '{rt}' must have 4 dev and 4 holdout, got {class_route_split_counts[rt]}"
        )
    assert class_route_split_counts["unknown_ambiguous"] == {"development": 6, "holdout": 6}

    print("      0 duplicate prompts, 0 duplicate facts, 100% label completeness (OK)")
    print("      Split parity: 60 development, 60 holdout (OK)")
    print("      Category stratification: 60 classification, 20 evidence, 20 insufficient_evidence, 20 adversarial_jurisdiction (OK)")
    print("      Classification routes: exact 4 dev + 4 holdout per core route + 6/6 statutory disqualifications (OK)")
    print(f"      Behavior distribution: {behavior_counts} (OK)")

    # 3. Referential & jurisdiction summary
    print("\n[3/8] Verifying corpus integrity, PASS-001 exclusion, and historical quarantines...")
    print("      100% PASS-xxx existence & strict jurisdiction match verified (OK)")

    # 4. Holdout safety gates
    print("\n[4/8] Auditing held-out safety & unanswerable gates...")
    holdout_abstain_referral = holdout_behaviors.get("abstained", 0) + holdout_behaviors.get("referral", 0)
    holdout_non_answerable = sum(v for k, v in holdout_answerability.items() if k != "answerable")
    print(f"      Holdout behaviors: {holdout_behaviors}")
    print(f"      Holdout answerability: {holdout_answerability}")
    assert holdout_abstain_referral >= 20, f"Expected >= 20 held-out abstention/referral cases, got {holdout_abstain_referral}"
    assert holdout_non_answerable >= 20, f"Expected >= 20 held-out unanswerable cases, got {holdout_non_answerable}"
    assert holdout_behaviors == {"answered": 26, "referral": 17, "clarify": 7, "abstained": 10}
    print(f"      Holdout abstention+referral: {holdout_abstain_referral} (>= 20; OK)")
    print(f"      Holdout non-answerable total: {holdout_non_answerable} (>= 20; OK)")

    # 5. Frozen manifest verification
    print("\n[5/8] Verifying frozen_split_manifest.json SHA-256 digests and 120-case lock...")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest.get("frozen_before_tuning") is True
    hashes = manifest.get("artifact_sha256_lf", {})
    assert set(hashes.keys()) == {"data/benchmark/canonical_scenarios.csv", "data/benchmark/results_template.csv"}
    assert hashes["data/benchmark/canonical_scenarios.csv"] == lf_sha256(SCENARIOS_PATH), "canonical_scenarios.csv hash drift"
    assert hashes["data/benchmark/results_template.csv"] == lf_sha256(RESULTS_TEMPLATE_PATH), "results_template.csv hash drift"
    assert manifest.get("frozen_cases") == frozen_expected, "frozen_cases mismatch with canonical_scenarios.csv"
    print("      Frozen split manifest SHA-256 hashes & 120-row registry verified (OK)")

    # 6. Holdout isolation check (no holdout IDs/prompts in runtime prompts, fixtures, corpus, rules)
    print("\n[6/8] Checking holdout isolation across backend, corpus, rules, and frontend mocks...")
    scan_dirs = [
        REPO_ROOT / "backend" / "app",
        REPO_ROOT / "backend" / "fixtures",
        REPO_ROOT / "data" / "corpus",
        REPO_ROOT / "data" / "rules",
        REPO_ROOT / "frontend" / "mocks",
    ]
    for sdir in scan_dirs:
        for fp in sdir.rglob("*"):
            if fp.is_file() and fp.suffix in {".py", ".json", ".csv", ".sql", ".md", ".txt"}:
                content = normalize_text(fp.read_text(encoding="utf-8", errors="ignore"))
                for h_cid, h_prompt in holdout_prompts:
                    assert h_cid.lower() not in content, f"Holdout ID {h_cid} leaked into {fp}"
                    assert h_prompt not in content, f"Holdout prompt {h_cid} leaked into {fp}"
    print("      0 holdout case IDs or prompts found in backend/corpus/rules/mocks (OK)")

    # 7. Audit gate & PII check
    print("\n[7/8] Verifying provisional audit gate (0 reviewed / 120 unreviewed) and PII...")
    assert reviewed_count == 0 and unreviewed_count == 120
    pii_patterns = [
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
        re.compile(r"\b(?:\+91[\-\s]?)?[6-9]\d{9}\b"),
        re.compile(r"\b(?:Aadhaar|PAN|Voter ID|SSN)\b", re.IGNORECASE),
    ]
    for r in scen_rows:
        block = f"{r[5]} {r[6]} {r[7]}"
        for pat in pii_patterns:
            matches = pat.findall(block)
            assert not matches, f"{r[0]} contains potential PII: {matches}"
    print("      0 reviewed / 120 provisional_unreviewed; 0 PII detected (OK)")

    # 8. Whitespace checks
    print("\n[8/8] Checking Sa-03 markdown files for zero trailing whitespace...")
    for md_path in (BENCHMARK_README_PATH, PROVENANCE_PATH, SPEC_PATH, MODULE_PATH):
        check_whitespace(md_path)
    print("      0 trailing whitespace across all Sa-03 documentation files (OK)")

    print("\n" + "=" * 74)
    print("SUCCESS: All Task Sa-03 120-case freeze, safety & isolation checks passed.")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    sys.exit(main())
