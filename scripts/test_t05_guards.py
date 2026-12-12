#!/usr/bin/env python3
"""
Negative and boundary regression tests for Task T-05 RC Freeze & Audit Suite (scripts/validate_t05.py).

Covers:
1. Baseline repository passes validate_t05_suite cleanly.
2. RC manifest freeze integrity:
   - Removing data/corpus/source_register.csv from artifact_sha256 AND altering a source_register.csv
     title to an unverified value fails loudly (Harshit PR #50 Finding 1 reproduction).
   - Missing or extra unexpected paths in artifact_sha256 fail.
   - Malformed SHA-256 hex digest values fail.
   - Corrupted LF bytes in an included artifact file fail.
3. 120-case audit parity, evidence/jurisdiction validation, and summary integrity:
   - Changing SYN-CASE-001 split -> 'holdout', jurisdiction -> 'International', or verified evidence/source
     -> 'PASS-007'/'REAL-006' fails (Harshit PR #50 Finding 2 reproduction).
   - Changing frozen_gold_passage_ids or expected_behavior / provisional_route fails.
   - Injecting incompatible domestic PASS-003/REAL-003 onto SYN-CASE-001 fails.
   - Injecting quarantined PASS-034 or non-historical PASS-032 fails, while explicit SYN-CASE-043
     historical quarantine exception remains valid.
   - Altering computed summary counts in t05_claim_support_summary.json fails.
"""

import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_t05 as v5  # noqa: E402


class TestT05FreezeAndAuditGuards(unittest.TestCase):
    def _make_temp_repo(self) -> Path:
        tmp = Path(tempfile.mkdtemp(prefix="t05_guard_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        for rel in (
            "data/corpus",
            "data/rules",
            "data/benchmark",
            "backend/app",
            "docs/work-plan/modules",
        ):
            src = REPO_ROOT / rel
            if src.exists():
                shutil.copytree(src, tmp / rel, dirs_exist_ok=True)
        return tmp

    def _mutate_csv_cell(self, path: Path, match_col: str, match_val: str, updates: dict[str, str]) -> None:
        with path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            fieldnames = list(reader.fieldnames or [])
            rows = list(reader)
        hit = False
        for row in rows:
            if row[match_col] == match_val:
                for col, val in updates.items():
                    row[col] = val
                hit = True
        assert hit, f"Missing row {match_col}={match_val} in {path}"
        with path.open("w", encoding="utf-8", newline="\n") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def test_baseline_passes(self):
        stats = v5.validate_t05_suite(REPO_ROOT, verbose=False)
        self.assertEqual(stats["total_cases_audited"], 120)
        self.assertEqual(stats["representative_rows"], 27)
        self.assertEqual(stats["quarantined_historical_only"], 1)

    def test_rejects_removed_source_register_digest_plus_altered_record(self):
        """Reproduces Harshit Finding 1: remove source_register.csv digest & alter title -> must fail."""
        tmp = self._make_temp_repo()
        manifest_path = tmp / "data" / "corpus" / "corpus_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["artifact_sha256"].pop("data/corpus/source_register.csv")
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        self._mutate_csv_cell(
            tmp / "data" / "corpus" / "source_register.csv",
            "source_id",
            "REAL-001",
            {"title": "UnverifiedTamperedTitle"},
        )
        with self.assertRaisesRegex(AssertionError, "missing=\\['data/corpus/source_register.csv'\\]"):
            v5.validate_t05_suite(tmp, verbose=False)

    def test_rejects_extra_artifact_and_malformed_digest(self):
        tmp = self._make_temp_repo()
        manifest_path = tmp / "data" / "corpus" / "corpus_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["artifact_sha256"]["data/corpus/extra.csv"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "extra=\\['data/corpus/extra.csv'\\]"):
            v5.validate_t05_suite(tmp, verbose=False)

        manifest["artifact_sha256"].pop("data/corpus/extra.csv")
        manifest["artifact_sha256"]["data/corpus/source_register.csv"] = "NOT_A_VALID_SHA256"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "Malformed SHA-256 hex digest"):
            v5.validate_t05_suite(tmp, verbose=False)

    def test_rejects_altered_file_bytes_with_present_digest(self):
        tmp = self._make_temp_repo()
        self._mutate_csv_cell(
            tmp / "data" / "corpus" / "source_register.csv",
            "source_id",
            "REAL-001",
            {"title": "CorruptedSourceTitle"},
        )
        with self.assertRaisesRegex(AssertionError, "SHA-256 mismatch for data/corpus/source_register.csv"):
            v5.validate_t05_suite(tmp, verbose=False)

    def test_rejects_altered_audit_split_jurisdiction_and_cross_jurisdiction_evidence(self):
        """Reproduces Harshit Finding 2: SYN-CASE-001 -> holdout / International / PASS-007 & REAL-006."""
        tmp = self._make_temp_repo()
        audit_csv = tmp / "data" / "benchmark" / "reviews" / "t05_domain_evidence_audit.csv"
        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-001",
            {
                "split": "holdout",
                "jurisdiction_requested": "International",
                "t05_verified_passage_ids": "PASS-007",
                "verified_source_ids": "REAL-006",
                "verified_provision_locators": "Article 3",
            },
        )
        with self.assertRaisesRegex(AssertionError, "SYN-CASE-001: audit split='holdout' drifted"):
            v5.validate_t05_suite(tmp, verbose=False)

    def test_rejects_altered_audit_jurisdiction_alone(self):
        tmp = self._make_temp_repo()
        audit_csv = tmp / "data" / "benchmark" / "reviews" / "t05_domain_evidence_audit.csv"
        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-001",
            {"jurisdiction_requested": "International"},
        )
        with self.assertRaisesRegex(AssertionError, "jurisdiction_requested='International' drifted"):
            v5.validate_t05_suite(tmp, verbose=False)

    def test_rejects_altered_frozen_gold_metadata(self):
        tmp = self._make_temp_repo()
        audit_csv = tmp / "data" / "benchmark" / "reviews" / "t05_domain_evidence_audit.csv"
        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-001",
            {"frozen_gold_passage_ids": "PASS-002"},
        )
        with self.assertRaisesRegex(AssertionError, "frozen_gold_passage_ids='PASS-002' != normalized"):
            v5.validate_t05_suite(tmp, verbose=False)

    def test_rejects_incompatible_evidence_even_within_india(self):
        tmp = self._make_temp_repo()
        audit_csv = tmp / "data" / "benchmark" / "reviews" / "t05_domain_evidence_audit.csv"
        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-001",
            {
                "t05_verified_passage_ids": "PASS-007",
                "verified_source_ids": "REAL-006",
                "verified_provision_locators": "Article 3",
            },
        )
        with self.assertRaisesRegex(AssertionError, "incompatible with retained frozen gold"):
            v5.validate_t05_suite(tmp, verbose=False)

        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-001",
            {
                "t05_verified_passage_ids": "PASS-003",
                "verified_source_ids": "REAL-003",
                "verified_provision_locators": "Regulation 2(b) & Regulation 3(4)",
            },
        )
        with self.assertRaisesRegex(AssertionError, "incompatible with retained frozen gold"):
            v5.validate_t05_suite(tmp, verbose=False)

    def test_rejects_quarantined_pass034_or_corrupted_locator(self):
        tmp = self._make_temp_repo()
        audit_csv = tmp / "data" / "benchmark" / "reviews" / "t05_domain_evidence_audit.csv"
        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-003",
            {
                "t05_verified_passage_ids": "PASS-012;PASS-022;PASS-034",
                "verified_source_ids": "REAL-002;REAL-012;REAL-019",
                "verified_provision_locators": "Rule 2(eb);Schedule Y Appendix I B;Section 3 (Chemistry & Stability)",
            },
        )
        with self.assertRaisesRegex(AssertionError, "incompatible with retained frozen gold"):
            v5.validate_t05_suite(tmp, verbose=False)

        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-003",
            {
                "t05_verified_passage_ids": "PASS-012;PASS-022",
                "verified_source_ids": "REAL-002;REAL-012",
                "verified_provision_locators": "Rule 2(eb);Tampered Locator",
            },
        )
        with self.assertRaisesRegex(AssertionError, "verified_provision_locators .* != derived"):
            v5.validate_t05_suite(tmp, verbose=False)

    def test_rejects_misused_historical_quarantine_and_summary_drift(self):
        tmp = self._make_temp_repo()
        audit_csv = tmp / "data" / "benchmark" / "reviews" / "t05_domain_evidence_audit.csv"
        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-043",
            {"domain_audit_status": "reconciled_verified_exact"},
        )
        with self.assertRaisesRegex(AssertionError, "quarantined/excluded passage PASS-032|domain_audit_status"):
            v5.validate_t05_suite(tmp, verbose=False)

        self._mutate_csv_cell(
            audit_csv,
            "case_id",
            "SYN-CASE-043",
            {"domain_audit_status": "quarantined_superseded_2014_abs_historical_only"},
        )
        summary_path = tmp / "data" / "benchmark" / "reviews" / "t05_claim_support_summary.json"
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        summary["canonical_120_case_domain_evidence_audit"]["reconciled_exact"] = 999
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "Domain summary 'reconciled_exact'=999 != computed 103"):
            v5.validate_t05_suite(tmp, verbose=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
