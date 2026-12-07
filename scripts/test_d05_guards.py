#!/usr/bin/env python3
"""
Negative & Positive Regression Guards for Task D-05 Freeze Manifest Verification.

Ensures scripts/verify_d05_freeze.py rejects:
1. Missing required frozen asset entries in frozen_language_manifest.json
   (even if the dropped asset on disk was corrupted).
2. Unexpected extra entries in artifact_sha256.
3. Modified content in any of the six frozen assets.
4. Malformed SHA-256 digests.
"""

import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import verify_d05_freeze as freeze_verifier  # noqa: E402


class TestD05FreezeManifestGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline_manifest = json.loads(
            freeze_verifier.MANIFEST_PATH.read_text(encoding="utf-8")
        )

    def _copy_frozen_tree(self, tmp_dir: Path) -> Path:
        for rel_path in freeze_verifier.EXPECTED_FROZEN_PATHS:
            dst = tmp_dir / rel_path
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / rel_path, dst)
        manifest_dst = tmp_dir / "data" / "translations" / "frozen_language_manifest.json"
        manifest_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(freeze_verifier.MANIFEST_PATH, manifest_dst)
        return tmp_dir

    def test_baseline_manifest_passes_exact_six_assets(self):
        manifest = freeze_verifier.verify_frozen_manifest(REPO_ROOT)
        self.assertEqual(
            set(manifest["artifact_sha256"].keys()),
            set(freeze_verifier.EXPECTED_FROZEN_PATHS),
        )

    def test_rejects_missing_glossary_digest_when_glossary_corrupted(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_root = self._copy_frozen_tree(Path(td))
            mutated = copy.deepcopy(self.baseline_manifest)
            del mutated["artifact_sha256"]["data/glossary/controlled_glossary_v1.csv"]
            (tmp_root / "data/glossary/controlled_glossary_v1.csv").write_text(
                "corrupted glossary\n", encoding="utf-8"
            )
            with self.assertRaises(AssertionError) as ctx:
                freeze_verifier.verify_frozen_manifest(tmp_root, mutated)
            self.assertIn("Missing required frozen asset", str(ctx.exception))
            self.assertIn("controlled_glossary_v1.csv", str(ctx.exception))

    def test_rejects_any_missing_required_asset(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_root = self._copy_frozen_tree(Path(td))
            for rel_path in sorted(freeze_verifier.EXPECTED_FROZEN_PATHS):
                with self.subTest(missing=rel_path):
                    mutated = copy.deepcopy(self.baseline_manifest)
                    del mutated["artifact_sha256"][rel_path]
                    with self.assertRaises(AssertionError) as ctx:
                        freeze_verifier.verify_frozen_manifest(tmp_root, mutated)
                    self.assertIn("Missing required frozen asset", str(ctx.exception))
                    self.assertIn(rel_path, str(ctx.exception))

    def test_rejects_unexpected_extra_manifest_entry(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_root = self._copy_frozen_tree(Path(td))
            mutated = copy.deepcopy(self.baseline_manifest)
            mutated["artifact_sha256"]["data/translations/unexpected.json"] = "0" * 64
            with self.assertRaises(AssertionError) as ctx:
                freeze_verifier.verify_frozen_manifest(tmp_root, mutated)
            self.assertIn("Unexpected extra frozen asset", str(ctx.exception))
            self.assertIn("unexpected.json", str(ctx.exception))

    def test_rejects_changed_frozen_asset(self):
        for rel_path in sorted(freeze_verifier.EXPECTED_FROZEN_PATHS):
            with self.subTest(changed=rel_path):
                with tempfile.TemporaryDirectory() as td:
                    tmp_root = self._copy_frozen_tree(Path(td))
                    target = tmp_root / rel_path
                    target.write_text(
                        target.read_text(encoding="utf-8") + "\n/* tampered */\n",
                        encoding="utf-8",
                    )
                    with self.assertRaises(AssertionError) as ctx:
                        freeze_verifier.verify_frozen_manifest(tmp_root)
                    self.assertIn("Manifest SHA-256 mismatch", str(ctx.exception))
                    self.assertIn(rel_path, str(ctx.exception))

    def test_rejects_malformed_digest_format(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_root = self._copy_frozen_tree(Path(td))
            mutated = copy.deepcopy(self.baseline_manifest)
            mutated["artifact_sha256"]["frontend/js/strings.js"] = "not-a-valid-sha256"
            with self.assertRaises(AssertionError) as ctx:
                freeze_verifier.verify_frozen_manifest(tmp_root, mutated)
            self.assertIn("Invalid SHA-256 format", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
