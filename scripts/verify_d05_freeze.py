#!/usr/bin/env python3
"""
Task D-05 Verification Script: Frozen Release-Candidate Language Assets,
Issue #36 Label Fixes, Citation-Display & Terminology Cleanup, and Honest Fidelity/Walkthrough Ledger Checks.
"""

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TRANS_DIR = REPO_ROOT / "data" / "translations"
MANIFEST_PATH = TRANS_DIR / "frozen_language_manifest.json"
SCORES_PATH = TRANS_DIR / "multilingual_fidelity_scores.json"
WALKTHROUGH_CSV = TRANS_DIR / "walkthrough_ledger_template.csv"
FIXTURES_PATH = TRANS_DIR / "paired_answer_fixtures.json"

EXPECTED_FROZEN_PATHS = frozenset({
    "data/glossary/controlled_glossary_v1.csv",
    "data/translations/ui_strings_en.json",
    "data/translations/ui_strings_hi.json",
    "data/translations/ui_strings_te.json",
    "data/translations/paired_answer_fixtures.json",
    "frontend/js/strings.js",
})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def sha256_lf(path: Path) -> str:
    """Compute canonical UTF-8 LF SHA-256 hex digest for a versioned file."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify_frozen_manifest(repo_root: Path = REPO_ROOT, manifest: dict | None = None) -> dict:
    """Validate that frozen_language_manifest.json covers the exact 6 required assets and digests."""
    if manifest is None:
        manifest_path = repo_root / "data" / "translations" / "frozen_language_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert manifest.get("manifest_version") in {"d05-rc-language-freeze-v1", "d05-rc-language-freeze-v2-source-links"}
    assert manifest.get("freeze_status") == "frozen_for_release_candidate_d05"
    assert manifest.get("artifact_byte_normalization") == "utf-8-lf"
    assert manifest.get("prior_merged_phase", {}).get("merge_commit") == "54c6457b9b6939687e9959f4e6819f560ef3f878"

    digests = manifest.get("artifact_sha256")
    assert isinstance(digests, dict), "Manifest artifact_sha256 must be a mapping"

    actual_paths = set(digests.keys())
    missing = sorted(EXPECTED_FROZEN_PATHS - actual_paths)
    assert not missing, f"Missing required frozen asset digest(s) in manifest: {missing}"

    extra = sorted(actual_paths - EXPECTED_FROZEN_PATHS)
    assert not extra, f"Unexpected extra frozen asset path(s) in manifest: {extra}"

    for rel_path in sorted(EXPECTED_FROZEN_PATHS):
        expected = digests[rel_path]
        assert isinstance(expected, str) and SHA256_RE.fullmatch(expected), (
            f"Invalid SHA-256 format for {rel_path}: {expected!r}"
        )
        target = repo_root / rel_path
        assert target.is_file(), f"Missing frozen asset file on disk: {rel_path}"
        actual = sha256_lf(target)
        assert actual == expected, f"Manifest SHA-256 mismatch for {rel_path}: {actual} != {expected}"

    return manifest


def check_no_trailing_whitespace(path: Path) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    bad = [i + 1 for i, line in enumerate(lines) if line != line.rstrip()]
    assert not bad, f"{path.relative_to(REPO_ROOT)}: trailing whitespace on lines {bad[:5]}"


def main() -> int:
    print("=" * 72)
    print("IP-SAKTI Sahayak: Task D-05 Freeze, Usability Fixes & Fidelity Verification")
    print("=" * 72)

    # 1. Verify frozen language manifest hashes across exact required six assets
    manifest = verify_frozen_manifest(REPO_ROOT)
    print(f"[PASS] Verified exact {len(EXPECTED_FROZEN_PATHS)} canonical UTF-8 LF hashes in frozen_language_manifest.json")

    # 2. Issue #36 & wording cleanup in ui_strings_{en,hi,te}.json, i18n.js, referral.html
    for locale in ("en", "hi", "te"):
        d = json.loads((TRANS_DIR / f"ui_strings_{locale}.json").read_text(encoding="utf-8"))
        dl_label = d["referral"]["download_btn"]
        assert "PDF" not in dl_label, f"ui_strings_{locale}.json still advertises PDF: {dl_label}"
        assert "JSON" in dl_label, f"ui_strings_{locale}.json missing JSON label: {dl_label}"
        assert d["brand"]["version_tag"] == "v1.0.0-rc-d05", f"Unexpected version_tag in {locale}"

    en_dict = json.loads((TRANS_DIR / "ui_strings_en.json").read_text(encoding="utf-8"))
    assert "(Ayurveda Aahara)" not in en_dict["intake"]["questions"]["q_food_claim"]["help_text"]
    assert "(Ayurveda Aahara)" not in en_dict["intake"]["questions"]["q_food_syn"]["help_text"]
    assert en_dict["safety"]["unverified_translation_title"] == "Unreviewed Translation Notice"

    i18n_js = (REPO_ROOT / "frontend" / "js" / "i18n.js").read_text(encoding="utf-8")
    assert "JSON/PDF" not in i18n_js, "frontend/js/i18n.js fallback dictionary still contains JSON/PDF"

    referral_html = (REPO_ROOT / "frontend" / "screens" / "referral.html").read_text(encoding="utf-8")
    assert "JSON/PDF" not in referral_html
    assert "Download Text Summary (.txt)" in referral_html
    assert "टेक्स्ट सारांश डाउनलोड करें (.txt)" in referral_html
    assert "టెక్స్ట్ సారాంశాన్ని డౌన్‌లోడ్ చేయండి (.txt)" in referral_html

    strings_js = (REPO_ROOT / "frontend" / "js" / "strings.js").read_text(encoding="utf-8")
    home_html = (REPO_ROOT / "frontend" / "screens" / "home.html").read_text(encoding="utf-8")
    assert "T-03 in review" not in strings_js and "12 official-source" not in strings_js
    assert "T-03 in review" not in home_html and "12 official-source" not in home_html
    print("[PASS] Verified Issue #36 (JSON/.txt labels), jargon cleanup, and updated corpus/status disclosures")

    # 3. Verify Thulasi PR #27 optional Telugu phrasing fixes in paired_answer_fixtures.json
    fixtures = {p["pair_id"]: p for p in json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))}
    assert "చట్టానికి అదనంగా" in fixtures["PAIR-004"]["te"]["claims"][2]["text"]
    assert "చికిత్సా వ్యాధి" not in fixtures["PAIR-005"]["te"]["limitations"][0]
    assert "ఎప్పుడూ" not in fixtures["PAIR-007"]["te"]["limitations"][1]
    print("[PASS] Verified PAIR-004, PAIR-005, and PAIR-007 Telugu phrasing polish fixes")

    # 4. Verify source-drawer.js & answer.html unavailable-citation localization
    sd_js = (REPO_ROOT / "frontend" / "js" / "source-drawer.js").read_text(encoding="utf-8")
    assert "applyDrawerLabels(overlay, lang)" in sd_js
    assert 'overlay.querySelector("#drawer-copy-btn").disabled = true' in sd_js
    answer_html = (REPO_ROOT / "frontend" / "screens" / "answer.html").read_text(encoding="utf-8")
    assert "unavailableReason" in answer_html and "అధికార పరిధికి చెందదు" in answer_html
    print("[PASS] Verified localized unavailable citation drawer and field guards")

    # 5. Verify honest fidelity score record & zero-fabricated walkthrough ledger
    scores = json.loads(SCORES_PATH.read_text(encoding="utf-8"))
    assert scores["legal_certification_claimed"] is False
    assert scores["external_legal_expert_count"] == 0
    assert scores["heldout_30_case_benchmark_scores"]["scored_variants_completed"] == 0
    assert scores["heldout_30_case_benchmark_scores"]["status"] == "pending_external_dependencies"
    assert scores["consenting_user_walkthrough_summary"]["external_participants_completed"] == 0
    assert scores["frozen_baseline_subset_scores"]["metrics"]["citation_parity_checks_passed"] == 135
    assert scores["frozen_baseline_subset_scores"]["metrics"]["citation_parity_checks_total"] == 135

    with WALKTHROUGH_CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 0, f"walkthrough_ledger_template.csv must contain 0 fabricated participant rows, found {len(rows)}"
    print("[PASS] Verified multilingual_fidelity_scores.json & walkthrough_ledger_template.csv truth invariants")

    # 6. Whitespace check across D-05 artifacts
    for rel in (
        "data/translations/frozen_language_manifest.json",
        "data/translations/multilingual_fidelity_scores.json",
        "data/translations/walkthrough_ledger_template.csv",
        "data/translations/README.md",
        "docs/work-plan/modules/03-deepshika.md",
        "docs/work-plan/modules/deepshika-d05-specification.md",
        "scripts/verify_d05_freeze.py",
        "scripts/test_d05_guards.py",
        "scripts/test_d05_fixes.mjs",
    ):
        p = REPO_ROOT / rel
        if p.exists():
            check_no_trailing_whitespace(p)
    print("[PASS] Zero trailing whitespace across D-05 deliverables")
    print("SUCCESS: All Task D-05 freeze, label, citation, and fidelity checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
