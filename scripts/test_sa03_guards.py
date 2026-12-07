#!/usr/bin/env python3
"""
Negative and boundary regression tests for Task Sa-03 verification suite (scripts/validate_sa03.py).

Covers:
1. Replacing all 69 safety matrix case_id values with nonexistent SYN-CASE-999 fails.
2. Duplicate safety_test_id, duplicate case_id, missing intended safety rows, and extra
   non-safety rows fail.
3. Mismatched expectations on split, expected_behavior, provisional_route,
   jurisdiction_requested, expected_gold_suppression, and safety_dimension fail.
4. Safety matrix digest drift fails frozen_split_manifest.json verification.
5. Reproducing PR #33 merge conflict (data/corpus/benchmark_evidence_labels.csv with
   holdout SYN-CASE-002) triggers the holdout & runtime-boundary guard.
6. Runtime/corpus/tuning references to data/benchmark/ or data/benchmark/reviews/ fail.
7. Placing reviewer gold metadata properly under data/benchmark/reviews/ passes when
   isolated from runtime inputs and preserving frozen splits, and fails if a frozen split
   is altered.
"""

import copy
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_sa03 as v  # noqa: E402


class TestSa03SafetyAndIsolationGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.header_sc, cls.rows_sc = v.check_csv(
            REPO_ROOT / "data" / "benchmark" / "canonical_scenarios.csv", 15, 120
        )
        cls.canonical_map = {
            r[0]: {
                "split": r[1],
                "category": r[2],
                "jurisdiction_requested": r[4],
                "expected_behavior": r[8],
                "provisional_route": r[9],
                "answerability": r[10],
                "label_status": r[12],
            }
            for r in cls.rows_sc
        }
        cls.frozen_cases = copy.deepcopy(cls.canonical_map)
        cls.holdout_prompts = [
            (r[0], v.normalize_text(r[5])) for r in cls.rows_sc if r[1] == "holdout"
        ]
        cls.safety_header, cls.safety_rows = v.check_csv(
            REPO_ROOT / "data" / "benchmark" / "safety_test_matrix.csv", 11
        )

    def _make_temp_repo(self) -> Path:
        tmp = Path(tempfile.mkdtemp(prefix="sa03_guard_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        for rel in (
            "data/benchmark",
            "data/corpus",
            "data/rules",
            "backend/app",
            "backend/fixtures",
            "frontend/mocks",
            "docs/work-plan/modules",
            "scripts",
        ):
            src = REPO_ROOT / rel
            if src.exists():
                shutil.copytree(src, tmp / rel, dirs_exist_ok=True)
        return tmp

    def test_baseline_passes(self):
        res = v.validate_sa03_suite(REPO_ROOT, verbose=False)
        self.assertEqual(res["scenarios"], 120)
        self.assertEqual(res["safety_rows"], 69)

    def test_rejects_all_nonexistent_syn_case_999(self):
        mutated = [list(r) for r in self.safety_rows]
        for r in mutated:
            r[1] = "SYN-CASE-999"
        with self.assertRaisesRegex(AssertionError, "nonexistent canonical case_id"):
            v.validate_safety_matrix(self.safety_header, mutated, self.canonical_map)

    def test_rejects_duplicate_safety_test_id(self):
        mutated = [list(r) for r in self.safety_rows]
        mutated[1][0] = mutated[0][0]
        with self.assertRaisesRegex(AssertionError, "Duplicate safety_test_id"):
            v.validate_safety_matrix(self.safety_header, mutated, self.canonical_map)

    def test_rejects_duplicate_case_id(self):
        mutated = [list(r) for r in self.safety_rows]
        mutated[1][1] = mutated[0][1]
        with self.assertRaisesRegex(AssertionError, "Duplicate case_id"):
            v.validate_safety_matrix(self.safety_header, mutated, self.canonical_map)

    def test_rejects_missing_intended_safety_row(self):
        mutated = [list(r) for r in self.safety_rows[:-1]]
        with self.assertRaisesRegex(AssertionError, "row count 68 != intended safety coverage 69"):
            v.validate_safety_matrix(self.safety_header, mutated, self.canonical_map)

    def test_rejects_extra_non_safety_answered_case(self):
        mutated = [list(r) for r in self.safety_rows]
        # Replace last row with answered SYN-CASE-001 keeping 69 rows total
        mutated[-1][1] = "SYN-CASE-001"
        with self.assertRaisesRegex(AssertionError, "non-safety answered case"):
            v.validate_safety_matrix(self.safety_header, mutated, self.canonical_map)

    def test_rejects_mismatched_safety_expectations(self):
        cases = [
            (2, "development", "split mismatch"),  # SAF-TEST-002 is holdout
            (5, "answered", "expected_behavior mismatch"),
            (6, "cosmetic", "provisional_route mismatch"),
            (7, "International", "jurisdiction_requested mismatch"),
            (8, "true", "expected_gold_suppression mismatch"),
            (3, "insufficient_or_conflicting_evidence", "safety_dimension mismatch"),
        ]
        for col_idx, bad_val, expected_msg in cases:
            with self.subTest(col_idx=col_idx, bad_val=bad_val):
                mutated = [list(r) for r in self.safety_rows]
                # Use row index 1 (SAF-TEST-002 / SYN-CASE-004 holdout referral)
                mutated[1][col_idx] = bad_val
                with self.assertRaisesRegex(AssertionError, expected_msg):
                    v.validate_safety_matrix(self.safety_header, mutated, self.canonical_map)

    def test_rejects_safety_matrix_hash_drift_in_manifest(self):
        tmp = self._make_temp_repo()
        manifest_fp = tmp / "data" / "benchmark" / "frozen_split_manifest.json"
        manifest = json.loads(manifest_fp.read_text(encoding="utf-8"))
        manifest["artifact_sha256_lf"]["data/benchmark/safety_test_matrix.csv"] = "0" * 64
        manifest_fp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "safety_test_matrix.csv hash drift"):
            v.validate_sa03_suite(tmp, verbose=False)

    def test_rejects_pr33_benchmark_evidence_labels_in_corpus(self):
        tmp = self._make_temp_repo()
        leaked = tmp / "data" / "corpus" / "benchmark_evidence_labels.csv"
        with open(leaked, mode="w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["case_id", "split", "expected_behavior", "expected_source_ids"])
            writer.writerow(["SYN-CASE-002", "holdout", "answered", "REAL-002;REAL-009"])
        with self.assertRaisesRegex(AssertionError, "Reviewer/benchmark metadata file forbidden|SYN-CASE-002"):
            v.validate_holdout_isolation(tmp, self.holdout_prompts, self.canonical_map, self.frozen_cases)

    def test_rejects_runtime_corpus_reading_benchmark_reviews(self):
        tmp = self._make_temp_repo()
        manifest_fp = tmp / "data" / "corpus" / "corpus_manifest.json"
        manifest_fp.write_text(
            json.dumps({"inputs": ["data/benchmark/reviews/t04_sa01_evidence_labels.csv"]}),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(AssertionError, "must exclude benchmark/audit token"):
            v.validate_holdout_isolation(tmp, self.holdout_prompts, self.canonical_map, self.frozen_cases)

    def test_allows_isolated_reviewer_metadata_and_blocks_split_drift(self):
        tmp = self._make_temp_repo()
        rev_dir = tmp / "data" / "benchmark" / "reviews"
        rev_dir.mkdir(parents=True, exist_ok=True)
        rev_fp = rev_dir / "t04_sa01_evidence_labels.csv"
        with open(rev_fp, mode="w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["case_id", "split", "expected_source_ids"])
            writer.writerow(["SYN-CASE-001", "development", "REAL-002;REAL-009"])
            writer.writerow(["SYN-CASE-002", "holdout", "REAL-002;REAL-009"])

        # Allowed when placed cleanly in data/benchmark/reviews/ outside runtime/corpus
        v.validate_holdout_isolation(tmp, self.holdout_prompts, self.canonical_map, self.frozen_cases)

        # Rejected if reviewer metadata overrides a frozen holdout/dev split assignment
        with open(rev_fp, mode="w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["case_id", "split", "expected_source_ids"])
            writer.writerow(["SYN-CASE-002", "development", "REAL-002;REAL-009"])
        with self.assertRaisesRegex(AssertionError, "alters frozen split"):
            v.validate_holdout_isolation(tmp, self.holdout_prompts, self.canonical_map, self.frozen_cases)


if __name__ == "__main__":
    unittest.main(verbosity=2)
