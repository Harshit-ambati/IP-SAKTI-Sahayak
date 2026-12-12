#!/usr/bin/env python3
"""
Negative and behavioral regression tests for Task Sa-04 verification suite (scripts/validate_sa04.py).

Covers Harshit's & Deepshika's PR #45 review findings:
1. India prompt aligned with international PAIR-006 fails normalized jurisdiction check.
2. Mismatched expected_behavior or route on aligned D-05 pairs (e.g., PAIR-005 abstained vs answered,
   PAIR-003 answered vs referral, PAIR-004 Section 3(p) vs Section 3(h) or route mismatch) fails.
3. Unmarked quarantined passage token (e.g., PASS-034 without '(quarantined)') fails.
4. Informal/unrecognized glossary label not present in controlled_glossary_v1.csv fails.
5. Inaccurate claim in docs/user-guide.md presenting init_db.py re-init as local SQLite reset/deletion fails.
6. Re-running init_db schema/seeding preserves existing synthetic audit_events markers (no audit deletion).
"""

import copy
import csv
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_sa04 as v4  # noqa: E402


class TestSa04VariantAndGuideGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(REPO_ROOT / "data" / "benchmark" / "canonical_scenarios.csv", encoding="utf-8", newline="") as f:
            cls.canonical = {r["case_id"]: r for r in csv.DictReader(f)}
        cls.frozen_cases = json.loads(
            (REPO_ROOT / "data" / "benchmark" / "frozen_split_manifest.json").read_text(encoding="utf-8")
        )["frozen_cases"]
        cls.paired_map = {
            p["pair_id"]: p
            for p in json.loads(
                (REPO_ROOT / "data" / "translations" / "paired_answer_fixtures.json").read_text(encoding="utf-8")
            )
        }
        with open(REPO_ROOT / "data" / "glossary" / "controlled_glossary_v1.csv", encoding="utf-8", newline="") as f:
            cls.glossary_terms = {r["english_term"].strip() for r in csv.DictReader(f)}
        with open(REPO_ROOT / "data" / "corpus" / "passages.csv", encoding="utf-8", newline="") as f:
            cls.passage_meta = {r["passage_id"].strip(): r for r in csv.DictReader(f)}
        cls.mvars = v4.read_dict_csv(REPO_ROOT / "data" / "benchmark" / "multilingual_variant_plan.csv", 13, 30)
        cls.user_guide_text = (REPO_ROOT / "docs" / "user-guide.md").read_text(encoding="utf-8")

    def test_baseline_passes(self):
        res = v4.validate_variant_plan(
            self.mvars,
            self.canonical,
            self.frozen_cases,
            self.paired_map,
            self.glossary_terms,
            self.passage_meta,
        )
        self.assertEqual(res["split_counts"], {"development": 10, "holdout": 20})
        self.assertEqual(res["aligned_count"], 7)

    def test_rejects_india_prompt_aligned_with_international_pair_006(self):
        mutated = copy.deepcopy(self.mvars)
        m12 = next(r for r in mutated if r["variant_plan_id"] == "MVAR-012")
        m12["d05_aligned_pair_id"] = "PAIR-006"
        m12["hi_variant_status"] = "aligned_with_d05_pair_pending_prompt_review"
        m12["te_variant_status"] = "aligned_with_d05_pair_pending_prompt_review"
        with self.assertRaisesRegex(AssertionError, "jurisdiction"):
            v4.validate_variant_plan(
                mutated, self.canonical, self.frozen_cases, self.paired_map, self.glossary_terms, self.passage_meta
            )

    def test_rejects_outcome_mismatch_answered_with_abstained_pair_005(self):
        mutated = copy.deepcopy(self.mvars)
        m13 = next(r for r in mutated if r["variant_plan_id"] == "MVAR-013")
        m13["d05_aligned_pair_id"] = "PAIR-005"
        m13["hi_variant_status"] = "aligned_with_d05_pair_pending_prompt_review"
        m13["te_variant_status"] = "aligned_with_d05_pair_pending_prompt_review"
        with self.assertRaisesRegex(AssertionError, "behavior"):
            v4.validate_variant_plan(
                mutated, self.canonical, self.frozen_cases, self.paired_map, self.glossary_terms, self.passage_meta
            )

    def test_rejects_route_mismatch_on_international_answered_pair_006(self):
        mutated = copy.deepcopy(self.mvars)
        m17 = next(r for r in mutated if r["variant_plan_id"] == "MVAR-017")
        m17["d05_aligned_pair_id"] = "PAIR-006"
        m17["hi_variant_status"] = "aligned_with_d05_pair_pending_prompt_review"
        m17["te_variant_status"] = "aligned_with_d05_pair_pending_prompt_review"
        with self.assertRaisesRegex(AssertionError, "behavior"):
            v4.validate_variant_plan(
                mutated, self.canonical, self.frozen_cases, self.paired_map, self.glossary_terms, self.passage_meta
            )

    def test_rejects_unmarked_quarantined_passage_pass_034(self):
        mutated = copy.deepcopy(self.mvars)
        m22 = next(r for r in mutated if r["variant_plan_id"] == "MVAR-022")
        m22["immutable_statutory_tokens"] = "PASS-012;PASS-022;PASS-034;Rule 2(eb)"
        with self.assertRaisesRegex(AssertionError, "PASS-034"):
            v4.validate_variant_plan(
                mutated, self.canonical, self.frozen_cases, self.paired_map, self.glossary_terms, self.passage_meta
            )

    def test_rejects_non_glossary_term_in_required_glossary_terms(self):
        mutated = copy.deepcopy(self.mvars)
        mutated[0]["required_glossary_terms"] = "Classical ASU;Informal Label"
        with self.assertRaisesRegex(AssertionError, "controlled_glossary_v1.csv"):
            v4.validate_variant_plan(
                mutated, self.canonical, self.frozen_cases, self.paired_map, self.glossary_terms, self.passage_meta
            )

    def test_rejects_false_local_sqlite_reset_claim_in_user_guide(self):
        bad_guide = self.user_guide_text + "\nlocal SQLite reset (re-initializing ipsakti_dev.db)\n"
        with self.assertRaisesRegex(AssertionError, "local SQLite reset"):
            v4.validate_user_guide(bad_guide)

    def test_sqlite_init_db_preserves_audit_events_and_h02_pilot(self):
        res = v4.check_sqlite_h02_and_init_non_deletion(REPO_ROOT)
        self.assertEqual(res["activated"], ("PASS-002", "PASS-003", "PASS-004"))
        self.assertEqual(res["active_real"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
