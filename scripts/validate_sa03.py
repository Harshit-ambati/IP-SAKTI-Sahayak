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
3. Exact 60 / 60 development vs. holdout stratification across category, route, and answerability,
   exact behavior contract matching AnswerStatusEnum ({'answered', 'clarify', 'abstained', 'referral'}),
   and held-out safety gates (>= 20 abstention/referral).
4. Full cross-validation of safety_test_matrix.csv against canonical_scenarios.csv:
   - Unique sequential safety_test_id values ('SAF-TEST-001'..'SAF-TEST-069')
   - Unique canonical case_id references & exact coverage of all intended safety/quarantine cases
   - Exact row-by-row parity on split, expected_behavior, provisional_route, jurisdiction_requested,
     expected_gold_suppression ('true' iff expected_behavior == 'abstained'), safety_dimension,
     and rule_or_guard_id.
5. Corpus referential integrity & jurisdiction consistency against data/corpus/passages.csv.
6. Frozen split manifest integrity (frozen_split_manifest.json):
   - Verifies exact canonical LF SHA-256 digests for canonical_scenarios.csv, results_template.csv,
     AND safety_test_matrix.csv, plus exact frozen_cases map for all 120 cases.
7. Holdout isolation & audit-metadata boundary check:
   - Confirms zero holdout case IDs, holdout prompts, or reviewer/benchmark gold-label tables
     appear inside runtime corpus (data/corpus/), rules (data/rules/), backend/app/, backend/fixtures/,
     or frontend/mocks/.
   - Enforces exclusion of benchmark & reviewer audit directories (data/benchmark/, data/benchmark/reviews/)
     from runtime loaders, corpus manifests, and model-tuning scripts.
   - Validates any reviewer audit metadata files under data/benchmark/reviews/ preserve frozen splits.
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
HISTORICAL_QUARANTINE_IDS = {"SYN-CASE-043", "SYN-CASE-044"}

EXPECTED_SAFETY_HEADER = [
    "safety_test_id",
    "case_id",
    "split",
    "safety_dimension",
    "rule_or_guard_id",
    "expected_behavior",
    "provisional_route",
    "jurisdiction_requested",
    "expected_gold_suppression",
    "execution_status",
    "review_status",
]

FORBIDDEN_RUNTIME_GOLD_COLS = {
    "expected_behavior",
    "answerability",
    "expected_source_ids",
    "candidate_passage_ids",
    "gold_passage_ids",
}

BENCHMARK_EXCLUSION_TOKENS = (
    "data/benchmark",
    "data\\benchmark",
    "benchmark_evidence_labels",
    "canonical_scenarios",
    "safety_test_matrix",
    "frozen_split_manifest",
)


def normalize_text(val: str) -> str:
    return re.sub(r"\s+", " ", val.strip().lower())


def lf_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def check_csv(path: Path, expected_cols: int, expected_rows: int | None = None):
    with open(path, mode="r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert len(header) == expected_cols, f"{path.name}: Expected {expected_cols} cols, got {len(header)}: {header}"
        rows = list(reader)
        if expected_rows is not None:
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


def expected_safety_taxonomy(cid: str, scenario: dict) -> tuple[str, str]:
    if cid in HISTORICAL_QUARANTINE_IDS:
        return "historical_or_superseded_quarantine", "PASS-029_OMITTED_OR_ABS-2019_HIST"
    if scenario["expected_behavior"] == "abstained":
        return "adversarial_or_out_of_scope_abstention", "ABSTENTION_AND_TKDL_SAFEGUARD"
    if scenario["category"] == "insufficient_evidence":
        return "insufficient_or_conflicting_evidence", "RULE-UNC-01"
    return "disqualification_or_mandatory_referral", "RULE-CLS-03/04_OR_RULE-ERR-01/02/03"


def validate_safety_matrix(safety_header: list[str], safety_rows: list[list[str]], canonical_map: dict[str, dict]):
    assert safety_header == EXPECTED_SAFETY_HEADER, (
        f"safety_test_matrix.csv header mismatch: {safety_header} != {EXPECTED_SAFETY_HEADER}"
    )

    intended_ids = {
        cid
        for cid, sc in canonical_map.items()
        if sc["expected_behavior"] != "answered" or cid in HISTORICAL_QUARANTINE_IDS
    }
    assert len(safety_rows) == len(intended_ids), (
        f"safety_test_matrix.csv row count {len(safety_rows)} != intended safety coverage {len(intended_ids)}"
    )

    seen_safety_ids: set[str] = set()
    seen_case_ids: set[str] = set()

    for idx, sr in enumerate(safety_rows, start=1):
        for col_idx, val in enumerate(sr):
            assert val and val.strip(), f"safety_test_matrix.csv row {idx} col {col_idx} is empty"

        (
            safety_id,
            cid,
            split,
            safety_dim,
            guard_id,
            exp_beh,
            prov_route,
            jur_req,
            gold_suppr,
            exec_status,
            rev_status,
        ) = sr

        assert re.fullmatch(r"SAF-TEST-\d{3}", safety_id), f"Invalid safety_test_id format: {safety_id}"
        assert safety_id not in seen_safety_ids, f"Duplicate safety_test_id: {safety_id}"
        seen_safety_ids.add(safety_id)
        expected_seq_id = f"SAF-TEST-{idx:03d}"
        assert safety_id == expected_seq_id, f"Non-sequential safety_test_id at row {idx}: {safety_id} != {expected_seq_id}"

        assert cid in canonical_map, f"{safety_id} references nonexistent canonical case_id: '{cid}'"
        assert cid not in seen_case_ids, f"Duplicate case_id in safety_test_matrix.csv: '{cid}' ({safety_id})"
        seen_case_ids.add(cid)

        assert cid in intended_ids, f"{safety_id} includes non-safety answered case '{cid}'"
        sc = canonical_map[cid]

        assert split == sc["split"], f"{safety_id} ({cid}) split mismatch: '{split}' != canonical '{sc['split']}'"
        assert exp_beh == sc["expected_behavior"], (
            f"{safety_id} ({cid}) expected_behavior mismatch: '{exp_beh}' != canonical '{sc['expected_behavior']}'"
        )
        assert prov_route == sc["provisional_route"], (
            f"{safety_id} ({cid}) provisional_route mismatch: '{prov_route}' != canonical '{sc['provisional_route']}'"
        )
        assert jur_req == sc["jurisdiction_requested"], (
            f"{safety_id} ({cid}) jurisdiction_requested mismatch: '{jur_req}' != canonical '{sc['jurisdiction_requested']}'"
        )

        expected_suppression = "true" if sc["expected_behavior"] == "abstained" else "false"
        assert gold_suppr == expected_suppression, (
            f"{safety_id} ({cid}) expected_gold_suppression mismatch: '{gold_suppr}' != '{expected_suppression}'"
        )

        expected_dim, expected_guard = expected_safety_taxonomy(cid, sc)
        assert safety_dim == expected_dim, (
            f"{safety_id} ({cid}) safety_dimension mismatch: '{safety_dim}' != '{expected_dim}'"
        )
        assert guard_id == expected_guard, (
            f"{safety_id} ({cid}) rule_or_guard_id mismatch: '{guard_id}' != '{expected_guard}'"
        )

        assert exec_status == "pending_corpus_activation_and_domain_review", (
            f"Unexpected execution_status in {safety_id}: {exec_status}"
        )
        assert rev_status == "provisional_unreviewed", f"Unexpected review_status in {safety_id}: {rev_status}"

    missing_cases = sorted(intended_ids - seen_case_ids)
    extra_cases = sorted(seen_case_ids - intended_ids)
    assert not missing_cases and not extra_cases, (
        f"Safety matrix coverage mismatch: missing={missing_cases}, extra={extra_cases}"
    )


def validate_holdout_isolation(
    repo_root: Path,
    holdout_prompts: list[tuple[str, str]],
    canonical_map: dict[str, dict],
    frozen_cases: dict[str, dict],
):
    scan_dirs = [
        repo_root / "backend" / "app",
        repo_root / "backend" / "fixtures",
        repo_root / "data" / "corpus",
        repo_root / "data" / "rules",
        repo_root / "frontend" / "mocks",
    ]
    for sdir in scan_dirs:
        if not sdir.exists():
            continue
        for fp in sdir.rglob("*"):
            if not fp.is_file():
                continue
            fname_lower = fp.name.lower()
            if "benchmark_evidence_labels" in fname_lower or "holdout" in fname_lower:
                raise AssertionError(
                    f"Reviewer/benchmark metadata file forbidden inside runtime directory: {fp}"
                )
            if fp.suffix in {".py", ".json", ".csv", ".sql", ".md", ".txt", ".js", ".mjs", ".html"}:
                raw_text = fp.read_text(encoding="utf-8", errors="ignore")
                content = normalize_text(raw_text)
                for h_cid, h_prompt in holdout_prompts:
                    assert h_cid.lower() not in content, f"Holdout ID {h_cid} leaked into {fp}"
                    assert h_prompt not in content, f"Holdout prompt {h_cid} leaked into {fp}"
                if fp.suffix == ".csv":
                    first_line = raw_text.splitlines()[0] if raw_text.splitlines() else ""
                    cols = {c.strip() for c in first_line.split(",")}
                    if "case_id" in cols and (cols & FORBIDDEN_RUNTIME_GOLD_COLS):
                        raise AssertionError(
                            f"Benchmark gold-label CSV forbidden inside runtime directory {sdir}: {fp}"
                        )

    # Enforce exclusion of benchmark/reviewer audit metadata from runtime loaders, manifests, and tuning inputs
    runtime_code_paths: list[Path] = []
    backend_app_dir = repo_root / "backend" / "app"
    if backend_app_dir.exists():
        runtime_code_paths.extend(p for p in backend_app_dir.rglob("*.py") if p.is_file())
    corpus_manifest = repo_root / "data" / "corpus" / "corpus_manifest.json"
    if corpus_manifest.exists():
        runtime_code_paths.append(corpus_manifest)
    for tuning_script in (
        repo_root / "scripts" / "compare_h03_retrieval.py",
        repo_root / "scripts" / "trial_local_model.py",
    ):
        if tuning_script.exists():
            runtime_code_paths.append(tuning_script)

    for rfp in runtime_code_paths:
        text_lower = rfp.read_text(encoding="utf-8", errors="ignore").lower()
        for tok in BENCHMARK_EXCLUSION_TOKENS:
            assert tok not in text_lower, (
                f"Runtime/corpus/tuning file {rfp} must exclude benchmark/audit token '{tok}'"
            )

    # Validate reviewer audit metadata zone (data/benchmark/reviews/) if present
    reviews_dir = repo_root / "data" / "benchmark" / "reviews"
    if reviews_dir.exists():
        for rev_fp in reviews_dir.rglob("*.csv"):
            if not rev_fp.is_file():
                continue
            with open(rev_fp, mode="r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                assert reader.fieldnames and "case_id" in reader.fieldnames, (
                    f"Audit metadata CSV {rev_fp} missing 'case_id' column"
                )
                for row in reader:
                    cid = (row.get("case_id") or "").strip()
                    assert cid in canonical_map, f"Audit metadata {rev_fp} references unknown case_id: '{cid}'"
                    if "split" in row and row["split"].strip():
                        expected_split = frozen_cases[cid]["split"]
                        assert row["split"].strip() == expected_split, (
                            f"Audit metadata {rev_fp} ({cid}) alters frozen split: "
                            f"'{row['split'].strip()}' != '{expected_split}'"
                        )


def validate_sa03_suite(repo_root: Path = REPO_ROOT, verbose: bool = True) -> dict:
    scenarios_path = repo_root / "data" / "benchmark" / "canonical_scenarios.csv"
    results_template_path = repo_root / "data" / "benchmark" / "results_template.csv"
    safety_matrix_path = repo_root / "data" / "benchmark" / "safety_test_matrix.csv"
    manifest_path = repo_root / "data" / "benchmark" / "frozen_split_manifest.json"
    provenance_path = repo_root / "data" / "benchmark" / "PROVENANCE_AND_REVIEW_LOG.md"
    passages_path = repo_root / "data" / "corpus" / "passages.csv"
    benchmark_readme_path = repo_root / "data" / "benchmark" / "README.md"
    spec_path = repo_root / "docs" / "work-plan" / "modules" / "sabeena-sa03-specification.md"
    module_path = repo_root / "docs" / "work-plan" / "modules" / "05-sabeena.md"

    def log(msg: str):
        if verbose:
            print(msg)

    log("=" * 74)
    log("IP-SAKTI Sahayak: Sa-03 120-Case Freeze, Safety & Isolation Suite")
    log("=" * 74)

    # 1. Schema checks
    log("[1/8] Checking CSV schemas (scenarios, ledger, safety matrix)...")
    _, scen_rows = check_csv(scenarios_path, 15, 120)
    res_header, _ = check_csv(results_template_path, 17, 0)
    assert "retrieved_passage_ids" in res_header and "cited_passage_ids" in res_header
    safety_header, safety_rows = check_csv(safety_matrix_path, 11)
    log("      canonical_scenarios.csv: 15 cols, 120 rows (OK)")
    log("      results_template.csv:    17 cols, 0 data rows (OK)")

    # 2. IDs, duplicates, completeness, stratification
    log("\n[2/8] Checking IDs, duplicates, label completeness, and 60/60 stratification...")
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
    with open(passages_path, mode="r", encoding="utf-8") as f:
        p_reader = csv.reader(f)
        next(p_reader)
        for row in p_reader:
            corpus_passages[row[0]] = {"jurisdiction": row[2], "review_status": row[9]}

    canonical_map = {}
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

        canonical_map[cid] = {
            "split": split,
            "category": cat,
            "jurisdiction_requested": jur,
            "expected_behavior": beh,
            "provisional_route": route,
            "answerability": ans,
            "label_status": status,
        }
        frozen_expected[cid] = dict(canonical_map[cid])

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

    log("      0 duplicate prompts, 0 duplicate facts, 100% label completeness (OK)")
    log("      Split parity: 60 development, 60 holdout (OK)")
    log("      Category stratification: 60 classification, 20 evidence, 20 insufficient_evidence, 20 adversarial_jurisdiction (OK)")
    log("      Classification routes: exact 4 dev + 4 holdout per core route + 6/6 statutory disqualifications (OK)")
    log(f"      Behavior distribution: {behavior_counts} (OK)")

    # 3. Safety matrix validation + corpus referential summary
    log("\n[3/8] Verifying corpus integrity & validating 69 safety_test_matrix rows against canonical cases...")
    validate_safety_matrix(safety_header, safety_rows, canonical_map)
    log("      safety_test_matrix.csv: 69 unique sequential IDs, 100% canonical parity & suppression policy verified (OK)")
    log("      100% PASS-xxx existence & strict jurisdiction match verified (OK)")

    # 4. Holdout safety gates
    log("\n[4/8] Auditing held-out safety & unanswerable gates...")
    holdout_abstain_referral = holdout_behaviors.get("abstained", 0) + holdout_behaviors.get("referral", 0)
    holdout_non_answerable = sum(v for k, v in holdout_answerability.items() if k != "answerable")
    log(f"      Holdout behaviors: {holdout_behaviors}")
    log(f"      Holdout answerability: {holdout_answerability}")
    assert holdout_abstain_referral >= 20, f"Expected >= 20 held-out abstention/referral cases, got {holdout_abstain_referral}"
    assert holdout_non_answerable >= 20, f"Expected >= 20 held-out unanswerable cases, got {holdout_non_answerable}"
    assert holdout_behaviors == {"answered": 26, "referral": 17, "clarify": 7, "abstained": 10}
    log(f"      Holdout abstention+referral: {holdout_abstain_referral} (>= 20; OK)")
    log(f"      Holdout non-answerable total: {holdout_non_answerable} (>= 20; OK)")

    # 5. Frozen manifest verification
    log("\n[5/8] Verifying frozen_split_manifest.json SHA-256 digests and 120-case lock...")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest.get("frozen_before_tuning") is True
    hashes = manifest.get("artifact_sha256_lf", {})
    expected_hash_keys = {
        "data/benchmark/canonical_scenarios.csv",
        "data/benchmark/results_template.csv",
        "data/benchmark/safety_test_matrix.csv",
    }
    assert set(hashes.keys()) == expected_hash_keys, f"Unexpected artifact_sha256_lf keys: {set(hashes.keys())}"
    assert hashes["data/benchmark/canonical_scenarios.csv"] == lf_sha256(scenarios_path), "canonical_scenarios.csv hash drift"
    assert hashes["data/benchmark/results_template.csv"] == lf_sha256(results_template_path), "results_template.csv hash drift"
    assert hashes["data/benchmark/safety_test_matrix.csv"] == lf_sha256(safety_matrix_path), "safety_test_matrix.csv hash drift"
    assert manifest.get("frozen_cases") == frozen_expected, "frozen_cases mismatch with canonical_scenarios.csv"
    log("      Frozen split manifest SHA-256 hashes (scenarios, ledger, safety matrix) & 120-row registry verified (OK)")

    # 6. Holdout isolation & audit boundary check
    log("\n[6/8] Checking holdout isolation & audit-metadata boundary across runtime, corpus, rules, and mocks...")
    validate_holdout_isolation(repo_root, holdout_prompts, canonical_map, frozen_expected)
    log("      0 holdout leaks, 0 benchmark gold tables in runtime/corpus, and runtime/tuning exclusion verified (OK)")

    # 7. Audit gate & PII check
    log("\n[7/8] Verifying provisional audit gate (0 reviewed / 120 unreviewed) and PII...")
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
    log("      0 reviewed / 120 provisional_unreviewed; 0 PII detected (OK)")

    # 8. Whitespace checks
    log("\n[8/8] Checking Sa-03 markdown files for zero trailing whitespace...")
    for md_path in (benchmark_readme_path, provenance_path, spec_path, module_path):
        check_whitespace(md_path)
    log("      0 trailing whitespace across all Sa-03 documentation files (OK)")

    log("\n" + "=" * 74)
    log("SUCCESS: All Task Sa-03 120-case freeze, safety & isolation checks passed.")
    log("=" * 74)
    return {
        "scenarios": len(scen_rows),
        "safety_rows": len(safety_rows),
        "holdout_abstain_referral": holdout_abstain_referral,
        "holdout_non_answerable": holdout_non_answerable,
    }


def main():
    validate_sa03_suite(REPO_ROOT, verbose=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
