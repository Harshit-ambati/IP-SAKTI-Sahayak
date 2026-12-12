#!/usr/bin/env python3
"""
Negative and boundary regression tests for Task T-06 Handover Validation Suite (scripts/validate_t06.py).

Covers:
1. Baseline passes cleanly.
2. Stale capture_date on source_register.csv fails.
3. Mismatched checksum between source_register.csv and corpus_manifest.json fails.
4. Attempting to un-quarantine dead HTTP 404 REAL-017/REAL-019 fails.
5. Attempting raw CSV 'approved' status bypass in passages.csv fails.
6. Wrong prior_merged_phase merge commit fails.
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

import validate_t06 as v6  # noqa: E402
import check_source_links as source_links  # noqa: E402


class TestT06HandoverGuards(unittest.TestCase):
    def _make_temp_repo(self) -> Path:
        tmp = Path(tempfile.mkdtemp(prefix="t06_guard_"))
        self.addCleanup(shutil.rmtree, tmp, True)
        for rel in (
            "data/corpus",
            "data/rules",
            "data/benchmark",
            "data/translations",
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
        for row in rows:
            if row[match_col] == match_val:
                for col, val in updates.items():
                    row[col] = val
        with path.open("w", encoding="utf-8", newline="\n") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def _rehash_artifact(self, tmp: Path, rel: str) -> None:
        manifest_path = tmp / "data" / "corpus" / "corpus_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["artifact_sha256"][rel] = v6.v5.sha256_canonical_text(tmp / rel)
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    def test_baseline_passes(self):
        stats = v6.validate_t06_suite(REPO_ROOT, verbose=False)
        self.assertEqual(stats["sources"], 21)
        self.assertEqual(stats["pdf_verified_200"], 17)
        self.assertEqual(stats["html_verified_200"], 4)
        self.assertEqual(stats["quarantined_sources"], 2)

    def test_rejects_stale_capture_date(self):
        tmp = self._make_temp_repo()
        self._mutate_csv_cell(tmp / "data/corpus/source_register.csv", "source_id", "REAL-001", {"capture_date": "2026-12-02"})
        self._rehash_artifact(tmp, "data/corpus/source_register.csv")
        with self.assertRaisesRegex(AssertionError, "stale capture_date"):
            v6.validate_t06_suite(tmp, verbose=False)

    def test_rejects_register_manifest_checksum_drift(self):
        tmp = self._make_temp_repo()
        self._mutate_csv_cell(tmp / "data/corpus/source_register.csv", "source_id", "REAL-006", {"checksum_status": "html_sha256:" + ("0" * 64)})
        self._rehash_artifact(tmp, "data/corpus/source_register.csv")
        with self.assertRaisesRegex(AssertionError, "checksum mismatch register vs manifest"):
            v6.validate_t06_suite(tmp, verbose=False)

    def test_rejects_unquarantined_404_source(self):
        tmp = self._make_temp_repo()
        self._mutate_csv_cell(tmp / "data/corpus/source_register.csv", "source_id", "REAL-019", {"activation_status": "reviewed_t06_pending_activation"})
        self._rehash_artifact(tmp, "data/corpus/source_register.csv")
        manifest_path = tmp / "data/corpus/corpus_manifest.json"
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        for s in m["sources"]:
            if s["source_id"] == "REAL-019":
                s["activation_status"] = "reviewed_t06_pending_activation"
        manifest_path.write_text(json.dumps(m, indent=2), encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "activation_status"):
            v6.validate_t06_suite(tmp, verbose=False)

    def test_rejects_raw_csv_approved_bypass(self):
        tmp = self._make_temp_repo()
        self._mutate_csv_cell(tmp / "data/corpus/passages.csv", "passage_id", "PASS-015", {"review_status": "approved"})
        self._rehash_artifact(tmp, "data/corpus/passages.csv")
        with self.assertRaisesRegex(AssertionError, "must never label unactivated passages 'approved'"):
            v6.validate_t06_suite(tmp, verbose=False)

    def test_rejects_wrong_prior_merge_commit(self):
        tmp = self._make_temp_repo()
        manifest_path = tmp / "data/corpus/corpus_manifest.json"
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        m["prior_merged_phase"]["merge_commit"] = "0" * 40
        manifest_path.write_text(json.dumps(m, indent=2), encoding="utf-8")
        with self.assertRaises(AssertionError):
            v6.validate_t06_suite(tmp, verbose=False)

    def test_rejects_malformed_csv_row_width_unquoted_comma(self):
        """Reproduces Harshit Finding on 326e465: unquoted commas in quarantine_registry create >9 fields."""
        tmp = self._make_temp_repo()
        q_path = tmp / "data/corpus/quarantine_registry.csv"
        lines = q_path.read_text(encoding="utf-8").splitlines()
        for idx, ln in enumerate(lines):
            if ln.startswith("REAL-019,"):
                lines[idx] = ln.replace(
                    '"Keep quarantined out of active index',
                    "Keep quarantined out of active index",
                ).rstrip('"')
        q_path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
        self._rehash_artifact(tmp, "data/corpus/quarantine_registry.csv")
        with self.assertRaisesRegex(AssertionError, "expected 9 CSV fields, got 13"):
            v6.validate_t06_suite(tmp, verbose=False)

    def test_rejects_discovery_portal_as_recovered_document(self):
        tmp = self._make_temp_repo()
        path = tmp / "data/corpus/corpus_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        next(row for row in manifest["sources"] if row["source_id"] == "REAL-019")["link_role"] = "verified_document"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "invalid link_role"):
            v6.validate_t06_suite(tmp, verbose=False)

    def test_rejects_nonworking_operational_link_receipt(self):
        tmp = self._make_temp_repo()
        path = tmp / "data/corpus/corpus_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        next(row for row in manifest["sources"] if row["source_id"] == "REAL-017")["live_http_status"] = 504
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "operational link must have HTTP 200"):
            v6.validate_t06_suite(tmp, verbose=False)

    def test_rejects_stale_fixture_access_url(self):
        tmp = self._make_temp_repo()
        path = tmp / "data/translations/paired_answer_fixtures.json"
        fixtures = json.loads(path.read_text(encoding="utf-8"))
        fixtures[0]["en"]["evidence"][0]["source_url"] = "https://example.invalid/removed.pdf"
        path.write_text(json.dumps(fixtures), encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "stale URL"):
            source_links.load_references(tmp)


if __name__ == "__main__":
    unittest.main(verbosity=2)
