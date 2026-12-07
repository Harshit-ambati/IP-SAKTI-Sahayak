#!/usr/bin/env python3
"""
Benchmark Scenario, User Guide Outline & Alpha Gate Validation Suite for Task Sa-02

Verifies:
1. Exact row and column schemas for canonical_scenarios.csv (15 cols, 60 rows)
   and results_template.csv (17 cols, 0 rows - unpopulated template schema separating
   retrieved_passage_ids for Recall@k from cited_passage_ids for citation_validity).
2. Unique case IDs ('SYN-CASE-001'..'SYN-CASE-060'), zero duplicate prompts,
   zero duplicate facts_present profiles, and complete field values.
3. Exact split & category stratification:
   - 30 development, 30 holdout
   - classification: 30 (15 dev, 15 holdout) covering all 6 provisional routes equally (2 dev + 2 holdout each)
   - evidence: 10 (5 dev, 5 holdout)
   - insufficient_evidence: 10 (5 dev, 5 holdout)
   - adversarial_jurisdiction: 10 (5 dev, 5 holdout)
4. Exact behavior contract matching backend AnswerStatusEnum:
   {'answered', 'clarify', 'abstained', 'referral'}.
5. Abstention gold passage suppression: cases with expected_behavior == 'abstained'
   must have empty gold_passage_ids; answered/clarify/referral cases must cite valid passages.
6. Corpus referential integrity and strict jurisdiction matching:
   - All gold_passage_ids exist in data/corpus/passages.csv.
   - Strict jurisdiction parity ('India' vs 'International').
   - Excluded preliminary passage PASS-001 is never cited.
   - Omitted historical passage PASS-029 is only cited in historical supersession check SYN-CASE-044 paired with active law.
7. Exact holdout safety audit: 13 answered, 8 referral, 4 clarify, 5 abstained
   (13 abstention/referral, 17 total non-confident safety cases).
8. Explicit count of reviewed versus unreviewed cases (asserts 0 reviewed, 60 unreviewed).
9. Privacy and PII suppression.
10. Required sections in docs/user-guide-outline.md and zero trailing whitespace across Sa-02 docs.

Usage:
    python scripts/validate_sa02.py
"""

import csv
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

SCENARIOS_PATH = REPO_ROOT / "data" / "benchmark" / "canonical_scenarios.csv"
RESULTS_TEMPLATE_PATH = REPO_ROOT / "data" / "benchmark" / "results_template.csv"
PASSAGES_PATH = REPO_ROOT / "data" / "corpus" / "passages.csv"
BENCHMARK_README_PATH = REPO_ROOT / "data" / "benchmark" / "README.md"
SPEC_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "sabeena-sa02-specification.md"
GUIDE_OUTLINE_PATH = REPO_ROOT / "docs" / "user-guide-outline.md"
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

REQUIRED_GUIDE_SECTIONS = [
    "Quick Start & Local Installation",
    "Guided Formulation Intake",
    "Jurisdiction & Language Controls",
    "Reading Answers & Interpreting Sources",
    "Scope Limits & When the Assistant Stops",
    "Safe Abstention & User-Controlled Referral",
    "Privacy, Data Handling & Retention Controls",
    "Accessibility & Troubleshooting",
]


def normalize_text(val: str) -> str:
    return re.sub(r"\s+", " ", val.strip().lower())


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
    print("=" * 72)
    print("IP-SAKTI Sahayak: Sa-02 Benchmark, Guide & Alpha Validation Suite")
    print("=" * 72)

    # 1. Schema and row count checks
    print("[1/7] Checking CSV schemas and unpopulated template contract...")
    _, scen_rows = check_csv(SCENARIOS_PATH, 15, 60)
    res_header, _ = check_csv(RESULTS_TEMPLATE_PATH, 17, 0)
    assert "retrieved_passage_ids" in res_header and "cited_passage_ids" in res_header, (
        "results_template.csv must separate retrieved_passage_ids and cited_passage_ids"
    )
    print("      canonical_scenarios.csv: 15 cols, 60 rows (OK)")
    print("      results_template.csv:    17 cols (retrieved vs cited separated), 0 data rows (OK)")

    # 2. Case IDs, duplicates, completeness, enums, and stratification
    print("\n[2/7] Checking IDs, duplicates, label completeness, and stratification...")
    expected_ids = [f"SYN-CASE-{i:03d}" for i in range(1, 61)]
    case_ids = [r[0] for r in scen_rows]
    assert case_ids == expected_ids, f"Case IDs must sequentially span SYN-CASE-001..060"

    seen_prompts = {}
    seen_facts = {}
    split_counts = {"development": 0, "holdout": 0}
    category_split_counts = {c: {"development": 0, "holdout": 0} for c in VALID_CATEGORIES}
    class_route_split_counts = {rt: {"development": 0, "holdout": 0} for rt in VALID_ROUTES}
    behavior_counts = {}
    holdout_behaviors = {}
    unreviewed_count = 0
    reviewed_count = 0

    corpus_passages = {}
    with open(PASSAGES_PATH, mode="r", encoding="utf-8") as f:
        p_reader = csv.reader(f)
        next(p_reader)
        for row in p_reader:
            corpus_passages[row[0]] = {"jurisdiction": row[2], "review_status": row[9]}

    for i, r in enumerate(scen_rows):
        cid, split, cat, lang, jur, prompt, facts, missing, beh, route, ans, gold_pids, status, reviewer, rev_at = r

        # Completeness on required columns (gold_pids checked separately by behavior)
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
        if split == "holdout":
            holdout_behaviors[beh] = holdout_behaviors.get(beh, 0) + 1

        assert route in VALID_ROUTES, f"{cid} invalid route: {route}"
        if cat == "classification":
            class_route_split_counts[route][split] += 1

        assert ans in VALID_ANSWERABILITY, f"{cid} invalid answerability: {ans}"
        assert status in VALID_LABEL_STATUSES, f"{cid} invalid label status: {status}"
        assert reviewer == "pending_thulasi_review", f"{cid} unexpected reviewer value: {reviewer}"

        if status == "provisional_unreviewed":
            unreviewed_count += 1
            assert rev_at == "unreviewed", f"{cid} provisional label cannot have review timestamp: {rev_at}"
        else:
            reviewed_count += 1

        if beh == "abstained":
            assert gold_pids == "", f"{cid} is abstained but has non-empty gold_passage_ids: {gold_pids}"
        else:
            assert gold_pids.strip() != "", f"{cid} ({beh}) must list candidate gold_passage_ids"
            pids = [p.strip() for p in gold_pids.split(";")]
            for pid in pids:
                assert pid in corpus_passages, f"{cid} references unknown passage ID: '{pid}'"
                p_info = corpus_passages[pid]
                assert p_info["jurisdiction"] == jur, (
                    f"{cid} jurisdiction mismatch: scenario '{jur}' vs passage '{pid}' ('{p_info['jurisdiction']}')"
                )
                assert p_info["review_status"] != "preliminary_out_of_scope_for_formulation", (
                    f"{cid} cites preliminary out-of-scope passage '{pid}'"
                )
                if p_info["review_status"] == "omitted_superseded_gsr360e":
                    assert cid == "SYN-CASE-044" and len(pids) > 1, (
                        f"{cid} cites omitted passage '{pid}' outside historical supersession check"
                    )
        if cid == "SYN-CASE-043":
            assert "historical" in norm_prompt and "2019" in norm_prompt and "pre-2025" in norm_prompt, (
                "SYN-CASE-043 must remain explicitly framed as a historical 2019 pre-2025 ABS query"
            )

    assert split_counts == {"development": 30, "holdout": 30}, f"Unexpected split counts: {split_counts}"
    assert category_split_counts == {
        "classification": {"development": 15, "holdout": 15},
        "evidence": {"development": 5, "holdout": 5},
        "insufficient_evidence": {"development": 5, "holdout": 5},
        "adversarial_jurisdiction": {"development": 5, "holdout": 5},
    }, f"Unexpected category stratification: {category_split_counts}"

    for rt in CORE_SIX_ROUTES:
        assert class_route_split_counts[rt] == {"development": 2, "holdout": 2}, (
            f"Classification route '{rt}' must have 2 development and 2 holdout cases, got {class_route_split_counts[rt]}"
        )

    print("      0 duplicate prompts, 0 duplicate facts, 100% label completeness (OK)")
    print("      Split parity: 30 development, 30 holdout (OK)")
    print("      Category stratification: 30 classification, 10 evidence, 10 insufficient_evidence, 10 adversarial_jurisdiction (OK)")
    print("      Core 6 provisional routes: 2 dev + 2 holdout each = 24 route cases + 36 boundary/evidence/safety cases (OK)")
    print(f"      Behavior distribution: {behavior_counts} (OK)")

    # 3. Referential & jurisdiction summary
    print("\n[3/7] Corpus referential integrity & passage boundary checks...")
    print("      All cited PASS-xxx IDs verified in data/corpus/passages.csv with strict jurisdiction match (OK)")
    print("      PASS-001 (out-of-scope) excluded; PASS-029 (omitted Rule 170) isolated to supersession test SYN-CASE-044 (OK)")

    # 4. Holdout safety audit
    print("\n[4/7] Auditing holdout set safety composition...")
    print(f"      Holdout breakdown: {holdout_behaviors}")
    assert holdout_behaviors == {"answered": 13, "referral": 8, "clarify": 4, "abstained": 5}, (
        f"Unexpected holdout behavior breakdown: {holdout_behaviors}"
    )
    print("      Holdout abstention + referral: 13 (43.3%); non-confident safety total: 17 (56.7%) (OK)")

    # 5. Audit gate
    print("\n[5/7] Verifying provisional label audit gate...")
    print(f"      Reviewed gold cases:    {reviewed_count}")
    print(f"      Unreviewed provisional: {unreviewed_count}")
    assert reviewed_count == 0 and unreviewed_count == 60
    print("      100% of 60 scenarios properly marked 'provisional_unreviewed' (OK)")

    # 6. Privacy and PII check
    print("\n[6/7] Checking privacy and PII suppression...")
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
    print("      0 personal identifiers, emails, or phone numbers detected (OK)")

    # 7. User Guide Outline completeness & documentation trailing whitespace
    print("\n[7/7] Checking User Guide Outline sections & markdown whitespace...")
    guide_text = GUIDE_OUTLINE_PATH.read_text(encoding="utf-8")
    for sec in REQUIRED_GUIDE_SECTIONS:
        assert sec in guide_text, f"User Guide Outline missing required section: '{sec}'"
    for md_path in (BENCHMARK_README_PATH, SPEC_PATH, GUIDE_OUTLINE_PATH, MODULE_PATH):
        check_whitespace(md_path)
    print("      All 8 User Guide Outline sections verified and 0 trailing whitespace found (OK)")

    print("\n" + "=" * 72)
    print("SUCCESS: All Task Sa-02 validation checks passed cleanly.")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
