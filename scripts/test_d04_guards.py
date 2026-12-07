#!/usr/bin/env python3
"""
test_d04_guards.py
Regression tests for Task D-04 verifier and renderer safety invariants:
1. ReferralPacket jurisdiction mismatch (e.g., Telugu switched to India on international fixture) fails.
2. ReferralPacket nonexistent passage IDs or wrong-jurisdiction passage IDs fail across EN/HI/TE.
3. Passage review_status drift (e.g., changing 'pending' to 'stale' in EN/HI/TE) fails against passages.csv.
4. Translation fallback suppresses unreviewed claim text when English original is absent and
   displays original English claim text when supplied.
"""

import copy
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import multilingual_renderer as renderer  # noqa: E402
import verify_citation_parity as verifier  # noqa: E402


class TestD04VerificationAndFallbackGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(verifier.FIXTURES_PATH, "r", encoding="utf-8") as f:
            cls.fixtures = json.load(f)
        cls.corpus_passages = verifier.load_corpus_passages(verifier.PASSAGES_PATH)

    def test_baseline_fixtures_pass_all_checks(self):
        total, passed, failed, errors = verifier.evaluate_fixtures(
            self.fixtures, self.corpus_passages, verbose=False
        )
        self.assertGreater(total, 0)
        self.assertEqual(failed, 0, f"Unexpected failures: {errors}")
        self.assertEqual(passed, total)

    def test_rejects_telugu_referral_packet_jurisdiction_switch(self):
        mutated = copy.deepcopy(self.fixtures)
        pair_006 = next(p for p in mutated if p["pair_id"] == "PAIR-006")
        pair_006["referral_packet"]["te"]["jurisdiction"] = "India"

        _, _, failed, errors = verifier.evaluate_fixtures(
            mutated, self.corpus_passages, verbose=False
        )
        self.assertGreater(failed, 0)
        self.assertTrue(
            any("PAIR-006 (TE): ReferralPacket jurisdiction 'India'" in e for e in errors),
            f"Expected jurisdiction mismatch error, got: {errors}",
        )

    def test_rejects_nonexistent_passage_id_in_all_referral_packets(self):
        mutated = copy.deepcopy(self.fixtures)
        pair_007 = next(p for p in mutated if p["pair_id"] == "PAIR-007")
        for lang in ("en", "hi", "te"):
            pair_007["referral_packet"][lang]["evidence_ids"] = ["PASS-999"]

        _, _, failed, errors = verifier.evaluate_fixtures(
            mutated, self.corpus_passages, verbose=False
        )
        self.assertGreater(failed, 0)
        for lang_upper in ("EN", "HI", "TE"):
            self.assertTrue(
                any(f"PAIR-007 ({lang_upper}): ReferralPacket cites nonexistent passage ID 'PASS-999'" in e for e in errors),
                f"Expected nonexistent passage error for {lang_upper}, got: {errors}",
            )

    def test_rejects_wrong_jurisdiction_passage_id_in_referral_packets(self):
        mutated = copy.deepcopy(self.fixtures)
        pair_006 = next(p for p in mutated if p["pair_id"] == "PAIR-006")
        for lang in ("en", "hi", "te"):
            pair_006["referral_packet"][lang]["evidence_ids"] = ["PASS-002"]

        _, _, failed, errors = verifier.evaluate_fixtures(
            mutated, self.corpus_passages, verbose=False
        )
        self.assertGreater(failed, 0)
        self.assertTrue(
            any("PASS-002" in e and "jurisdiction" in e for e in errors),
            f"Expected jurisdiction mismatch error for PASS-002 in international referral packet, got: {errors}",
        )

    def test_rejects_stale_review_status_drift_across_all_languages(self):
        mutated = copy.deepcopy(self.fixtures)
        pair_001 = next(p for p in mutated if p["pair_id"] == "PAIR-001")
        for lang in ("en", "hi", "te"):
            pair_001[lang]["evidence"][0]["review_status"] = "stale"

        _, _, failed, errors = verifier.evaluate_fixtures(
            mutated, self.corpus_passages, verbose=False
        )
        self.assertGreater(failed, 0)
        for lang_upper in ("EN", "HI", "TE"):
            self.assertTrue(
                any(f"PAIR-001 ({lang_upper}): Passage 'PASS-002' has review_status 'stale'" in e for e in errors),
                f"Expected corpus review_status mismatch for {lang_upper}, got: {errors}",
            )

    def test_renderer_suppresses_unreviewed_claims_without_english_source(self):
        pair_004 = next(p for p in self.fixtures if p["pair_id"] == "PAIR-004")
        te_answer = pair_004["te"]
        te_claim_text = te_answer["claims"][0]["text"]

        rendered = renderer.render_answer_html(te_answer)
        self.assertIn(renderer.FALLBACK_BANNERS["te"], rendered)
        self.assertIn('data-fallback-mode="suppressed"', rendered)
        self.assertIn('class="suppressed-claims-notice"', rendered)
        self.assertNotIn(te_claim_text, rendered)
        self.assertIn("PASS-013", rendered)

    def test_renderer_displays_original_english_claims_when_available(self):
        pair_004 = next(p for p in self.fixtures if p["pair_id"] == "PAIR-004")
        te_answer = pair_004["te"]
        en_answer = pair_004["en"]
        te_claim_text = te_answer["claims"][0]["text"]
        en_claim_text = en_answer["claims"][0]["text"]

        rendered = renderer.render_answer_html(te_answer, english_answer=en_answer)
        self.assertIn(renderer.FALLBACK_BANNERS["te"], rendered)
        self.assertIn('data-fallback-mode="english"', rendered)
        self.assertIn('<ul class="claims-list" lang="en">', rendered)
        self.assertIn(en_claim_text, rendered)
        self.assertNotIn(te_claim_text, rendered)

    def test_renderer_suppresses_unsupported_language_claims_unless_english_given(self):
        pair_001 = next(p for p in self.fixtures if p["pair_id"] == "PAIR-001")
        fr_answer = copy.deepcopy(pair_001["en"])
        fr_answer["language"] = "fr"
        fr_answer["claims"][0]["text"] = "Contenu juridique non examine en francais."

        suppressed_html = renderer.render_answer_html(fr_answer)
        self.assertIn("No approved reviewer for language 'fr'", suppressed_html)
        self.assertNotIn("Contenu juridique non examine en francais.", suppressed_html)
        self.assertIn('data-fallback-mode="suppressed"', suppressed_html)

        english_html = renderer.render_answer_html(fr_answer, english_answer=pair_001["en"])
        self.assertNotIn("Contenu juridique non examine en francais.", english_html)
        self.assertIn(pair_001["en"]["claims"][0]["text"], english_html)
        self.assertIn('data-fallback-mode="english"', english_html)


if __name__ == "__main__":
    unittest.main()
