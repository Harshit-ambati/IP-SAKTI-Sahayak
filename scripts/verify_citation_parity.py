#!/usr/bin/env python3
"""
verify_citation_parity.py
Validation Suite for Multilingual Answer Contract, Citation Parity, and Hindi Rendering Fidelity (Task D-03).

Checks:
1. Valid JSON format of paired bilingual fixtures (data/translations/paired_answer_fixtures.json).
2. Formal JSON Schema validation directly against contracts/v1/sahayak.schema.json using jsonschema.Draft202012Validator.
3. Strict structural schema compliance for both English and Hindi AnswerResult objects.
4. 100% Citation Parity:
   - Exact identity of passage_ids and source_ids between English and Hindi evidence arrays.
   - Exact claim-level evidence_ids correspondence across paired responses.
5. Strict Jurisdiction Isolation:
   - International overview answers cite exclusively international evidence (zero India domestic provisions).
   - India answers cite exclusively India domestic evidence (zero international provisions).
6. Corpus Activation Transparency:
   - Verifies that pending/unactivated passages (review_status: 'pending') are never presented as approved/verified.
   - Verifies that limitations disclose pending corpus activation status (reviewed_t02_pending_activation).
7. Statutory Token Preservation:
   - Verifies Latin/alphanumeric preservation of Section numbers, Rule numbers, Regulation pointers, and statutory acronyms.
8. Semantic Audit Verification:
   - Negation preservation (PRESERVE_NEGATION) in English and Hindi claims.
   - Statutory duties preservation ("must", "shall", "अनिवार्य", "आवश्यक").
   - Statutory exceptions preservation ("except", "excluding", "के सिवाय", "के अतिरिक्त").
   - Jurisdiction boundary validation ("India" vs "international_overview").
9. Safe Unreviewed Dynamic Translation Fallback:
   - Verifies presence of the standardized localized limitation banner whenever unreviewed dynamic translation occurs.

Encoding:
   Forces UTF-8 on Windows consoles to prevent charmap/cp1252 encoding crashes.
   Uses ASCII-safe status tags ([PASS], [FAIL], [INFO]).

Author: Deepshika Palepu (Multilingual experience, terminology, and translation quality)
"""

import sys
import io
import json
import re
from pathlib import Path

# Force UTF-8 on Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
elif sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_PATH = REPO_ROOT / "data" / "translations" / "paired_answer_fixtures.json"
SCHEMA_PATH = REPO_ROOT / "contracts" / "v1" / "sahayak.schema.json"

VALID_STATUSES = {"clarify", "answered", "abstained", "referral"}
VALID_JURISDICTIONS = {"India", "international_overview"}
VALID_ROUTES = {
    "classical_generic", "patent_proprietary", "novel_non_classical",
    "phytopharmaceutical", "ayurveda_aahara", "cosmetic", "unknown"
}
VALID_REVIEW_STATUSES = {"approved", "pending", "rejected", "stale"}

UNREVIEWED_FALLBACK_EN = "Translation of this statutory provision is unreviewed; please refer to the original English text and official sources."
UNREVIEWED_FALLBACK_HI = "इस प्रावधान का अनुवाद समीक्षाधीन है। कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।"

PENDING_ACTIVATION_LIMITATION_EN = "Cited corpus passages carry review_status 'pending' (reviewed_t02_pending_activation) awaiting formal shared corpus activation."
PENDING_ACTIVATION_LIMITATION_HI = "उद्धृत कॉर्पस अंश 'pending' (reviewed_t02_pending_activation) स्थिति में हैं और औपचारिक साझा कॉर्पस सक्रियण की प्रतीक्षा में हैं।"


def validate_evidence_passage(passage: dict, index: int, lang: str) -> list:
    errs = []
    required_fields = [
        "passage_id", "source_id", "jurisdiction", "source_title",
        "source_url", "locator", "text", "review_status", "corpus_version"
    ]
    for rf in required_fields:
        if rf not in passage or not str(passage[rf]).strip():
            errs.append(f"[{lang}] Evidence[{index}]: missing or empty required field '{rf}'")

    if passage.get("jurisdiction") not in VALID_JURISDICTIONS:
        errs.append(f"[{lang}] Evidence[{index}]: invalid jurisdiction '{passage.get('jurisdiction')}'")

    if passage.get("review_status") not in VALID_REVIEW_STATUSES:
        errs.append(f"[{lang}] Evidence[{index}]: invalid review_status '{passage.get('review_status')}'")

    url = passage.get("source_url", "")
    if not (url.startswith("http://") or url.startswith("https://")):
        errs.append(f"[{lang}] Evidence[{index}]: source_url is not a valid http/https URI: '{url}'")

    return errs


def validate_answer_result(answer: dict, lang: str) -> list:
    errs = []
    if answer.get("contract_version") != "1.0.0":
        errs.append(f"[{lang}] contract_version must be '1.0.0', found '{answer.get('contract_version')}'")

    if not answer.get("request_id"):
        errs.append(f"[{lang}] missing or empty request_id")

    status = answer.get("status")
    if status not in VALID_STATUSES:
        errs.append(f"[{lang}] invalid status '{status}'")

    jurisdiction = answer.get("jurisdiction")
    if jurisdiction not in VALID_JURISDICTIONS:
        errs.append(f"[{lang}] invalid jurisdiction '{jurisdiction}'")

    actual_lang = answer.get("language")
    if actual_lang != lang:
        errs.append(f"[{lang}] language mismatch: expected '{lang}', found '{actual_lang}'")

    route = answer.get("route")
    if route not in VALID_ROUTES:
        errs.append(f"[{lang}] invalid route '{route}'")

    assumptions = answer.get("assumptions")
    if not isinstance(assumptions, list):
        errs.append(f"[{lang}] assumptions must be an array")

    limitations = answer.get("limitations")
    if not isinstance(limitations, list) or len(limitations) < 1:
        errs.append(f"[{lang}] limitations must be an array with minItems 1")

    evidence = answer.get("evidence")
    if not isinstance(evidence, list):
        errs.append(f"[{lang}] evidence must be an array")
    else:
        for idx, ep in enumerate(evidence):
            errs.extend(validate_evidence_passage(ep, idx, lang))

    claims = answer.get("claims")
    if not isinstance(claims, list):
        errs.append(f"[{lang}] claims must be an array")
    else:
        for cidx, c in enumerate(claims):
            if not isinstance(c, dict):
                errs.append(f"[{lang}] Claim[{cidx}] must be an object")
                continue
            if not c.get("text", "").strip():
                errs.append(f"[{lang}] Claim[{cidx}] missing or empty text")
            e_ids = c.get("evidence_ids")
            if not isinstance(e_ids, list) or len(e_ids) < 1:
                errs.append(f"[{lang}] Claim[{cidx}] evidence_ids must be a non-empty array")
            elif len(e_ids) != len(set(e_ids)):
                errs.append(f"[{lang}] Claim[{cidx}] evidence_ids contains duplicates: {e_ids}")

    # Schema conditional constraints
    if status == "answered":
        if not claims or len(claims) < 1:
            errs.append(f"[{lang}] status 'answered' requires at least 1 claim")
        if not evidence or len(evidence) < 1:
            errs.append(f"[{lang}] status 'answered' requires at least 1 evidence passage")
    elif status in {"clarify", "abstained", "referral"}:
        if claims and len(claims) > 0:
            errs.append(f"[{lang}] status '{status}' must have 0 claims (found {len(claims)})")

    if not answer.get("corpus_version"):
        errs.append(f"[{lang}] missing corpus_version")
    if not answer.get("model_version"):
        errs.append(f"[{lang}] missing model_version")

    return errs


def build_json_schema_validator():
    if not HAS_JSONSCHEMA:
        return None
    if not SCHEMA_PATH.exists():
        return None
    with open(SCHEMA_PATH, mode="r", encoding="utf-8") as f:
        full_schema = json.load(f)

    wrapper_schema = {
        "$schema": full_schema.get("$schema", "https://json-schema.org/draft/2020-12/schema"),
        "$id": "https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/blob/main/contracts/v1/sahayak-answer.schema.json",
        "$defs": full_schema.get("$defs", {}),
        "$ref": "#/$defs/AnswerResult"
    }
    return jsonschema.Draft202012Validator(wrapper_schema)


def run_checks():
    print("=" * 70)
    print("IP-SAKTI Sahayak — Task D-03 Verification Suite")
    print("Multilingual Answer Contract, Citation Parity & Hindi Display")
    print("=" * 70)

    if not FIXTURES_PATH.exists():
        print(f"[FAIL] Fixtures file not found: {FIXTURES_PATH}")
        sys.exit(1)

    try:
        with open(FIXTURES_PATH, mode="r", encoding="utf-8") as f:
            fixtures = json.load(f)
    except Exception as e:
        print(f"[FAIL] Malformed JSON in {FIXTURES_PATH.name}: {e}")
        sys.exit(1)

    print(f"[INFO] Loaded {len(fixtures)} paired bilingual fixtures from {FIXTURES_PATH.name}")

    json_validator = build_json_schema_validator()
    if json_validator is not None:
        print("[INFO] Initialized official Draft202012 JSON Schema Validator against contracts/v1/sahayak.schema.json")
    else:
        print("[ERROR] 'jsonschema' package not available or schema file missing; formal JSON Schema checks will FAIL.")

    total_checks = 0
    passed_checks = 0
    failed_checks = 0
    all_errors = []

    for pair in fixtures:
        pair_id = pair.get("pair_id", "UNKNOWN")
        route = pair.get("route", "UNKNOWN")
        status = pair.get("status", "UNKNOWN")
        pair_jurisdiction = pair.get("jurisdiction", "UNKNOWN")
        print(f"\n--- Checking Pair: {pair_id} [{route} | {status} | {pair_jurisdiction}] ---")

        en_obj = pair.get("en", {})
        hi_obj = pair.get("hi", {})

        # 1. Formal JSON Schema Validation (EN)
        total_checks += 1
        if json_validator is not None:
            try:
                json_validator.validate(en_obj)
                passed_checks += 1
                print(f"  [PASS] English AnswerResult conforms to official JSON Schema (Draft 2020-12)")
            except Exception as e:
                failed_checks += 1
                err_msg = f"{pair_id} (EN): JSON Schema validation error: {e}"
                all_errors.append(err_msg)
                print(f"  [FAIL] {err_msg}")
        else:
            failed_checks += 1
            err_msg = f"{pair_id} (EN): Formal JSON Schema validation unavailable (requires 'jsonschema' package and contracts/v1/sahayak.schema.json)"
            all_errors.append(err_msg)
            print(f"  [FAIL] {err_msg}")

        # 2. Formal JSON Schema Validation (HI)
        total_checks += 1
        if json_validator is not None:
            try:
                json_validator.validate(hi_obj)
                passed_checks += 1
                print(f"  [PASS] Hindi AnswerResult conforms to official JSON Schema (Draft 2020-12)")
            except Exception as e:
                failed_checks += 1
                err_msg = f"{pair_id} (HI): JSON Schema validation error: {e}"
                all_errors.append(err_msg)
                print(f"  [FAIL] {err_msg}")
        else:
            failed_checks += 1
            err_msg = f"{pair_id} (HI): Formal JSON Schema validation unavailable (requires 'jsonschema' package and contracts/v1/sahayak.schema.json)"
            all_errors.append(err_msg)
            print(f"  [FAIL] {err_msg}")

        # 3. Built-in Structural Schema Validation for EN
        total_checks += 1
        en_errs = validate_answer_result(en_obj, "en")
        if en_errs:
            failed_checks += 1
            all_errors.extend([f"{pair_id} (EN): {e}" for e in en_errs])
            print(f"  [FAIL] English schema validation failed with {len(en_errs)} errors")
        else:
            passed_checks += 1
            print(f"  [PASS] English AnswerResult structural constraints verified")

        # 4. Built-in Structural Schema Validation for HI
        total_checks += 1
        hi_errs = validate_answer_result(hi_obj, "hi")
        if hi_errs:
            failed_checks += 1
            all_errors.extend([f"{pair_id} (HI): {e}" for e in hi_errs])
            print(f"  [FAIL] Hindi schema validation failed with {len(hi_errs)} errors")
        else:
            passed_checks += 1
            print(f"  [PASS] Hindi AnswerResult structural constraints verified")

        # 5. 100% Citation Parity across Evidence Passages
        total_checks += 1
        en_evidence_ids = [e["passage_id"] for e in en_obj.get("evidence", [])]
        hi_evidence_ids = [e["passage_id"] for e in hi_obj.get("evidence", [])]
        if en_evidence_ids == hi_evidence_ids:
            passed_checks += 1
            print(f"  [PASS] 100% Evidence Passage Parity: {en_evidence_ids}")
        else:
            failed_checks += 1
            err_msg = f"{pair_id}: Evidence passage parity mismatch. EN: {en_evidence_ids} != HI: {hi_evidence_ids}"
            all_errors.append(err_msg)
            print(f"  [FAIL] {err_msg}")

        # 6. 100% Citation Parity across Source IDs
        total_checks += 1
        en_sources = [e["source_id"] for e in en_obj.get("evidence", [])]
        hi_sources = [e["source_id"] for e in hi_obj.get("evidence", [])]
        if en_sources == hi_sources:
            passed_checks += 1
            print(f"  [PASS] 100% Source ID Parity: {en_sources}")
        else:
            failed_checks += 1
            err_msg = f"{pair_id}: Source ID parity mismatch. EN: {en_sources} != HI: {hi_sources}"
            all_errors.append(err_msg)
            print(f"  [FAIL] {err_msg}")

        # 7. Claim-level Evidence ID Parity
        total_checks += 1
        en_claims = en_obj.get("claims", [])
        hi_claims = hi_obj.get("claims", [])
        if len(en_claims) != len(hi_claims):
            failed_checks += 1
            err_msg = f"{pair_id}: Claims count mismatch: EN has {len(en_claims)}, HI has {len(hi_claims)}"
            all_errors.append(err_msg)
            print(f"  [FAIL] {err_msg}")
        else:
            claim_parity_ok = True
            for c_idx in range(len(en_claims)):
                en_c_eids = en_claims[c_idx].get("evidence_ids", [])
                hi_c_eids = hi_claims[c_idx].get("evidence_ids", [])
                if en_c_eids != hi_c_eids:
                    claim_parity_ok = False
                    err_msg = f"{pair_id}: Claim[{c_idx}] evidence_ids mismatch. EN: {en_c_eids} != HI: {hi_c_eids}"
                    all_errors.append(err_msg)
            if claim_parity_ok:
                passed_checks += 1
                print(f"  [PASS] 100% Claim-level Evidence ID Parity across {len(en_claims)} claims")
            else:
                failed_checks += 1
                print(f"  [FAIL] Claim-level Evidence ID Parity failure in {pair_id}")

        # 8. Claim-to-Evidence Referential Integrity Resolution
        total_checks += 1
        ref_integrity_ok = True
        en_ev_passage_ids = {e.get("passage_id") for e in en_obj.get("evidence", [])}
        hi_ev_passage_ids = {e.get("passage_id") for e in hi_obj.get("evidence", [])}

        for c_idx, c in enumerate(en_claims):
            for eid in c.get("evidence_ids", []):
                if eid not in en_ev_passage_ids:
                    ref_integrity_ok = False
                    err_msg = f"{pair_id} (EN): Claim[{c_idx}] cites '{eid}' which does not exist in response evidence: {en_ev_passage_ids}"
                    all_errors.append(err_msg)

        for c_idx, c in enumerate(hi_claims):
            for eid in c.get("evidence_ids", []):
                if eid not in hi_ev_passage_ids:
                    ref_integrity_ok = False
                    err_msg = f"{pair_id} (HI): Claim[{c_idx}] cites '{eid}' which does not exist in response evidence: {hi_ev_passage_ids}"
                    all_errors.append(err_msg)

        if ref_integrity_ok:
            passed_checks += 1
            print(f"  [PASS] Claim-to-Evidence Referential Integrity verified: 100% claim evidence_ids resolve to response evidence")
        else:
            failed_checks += 1
            print(f"  [FAIL] Claim-to-Evidence Referential Integrity resolution failed in {pair_id}")

        # 9. Strict Jurisdiction Isolation Check (Zero India-only in International, Zero International in India)
        total_checks += 1
        jurisdiction_ok = True
        for lang_code, obj in [("EN", en_obj), ("HI", hi_obj)]:
            for ep in obj.get("evidence", []):
                ep_jur = ep.get("jurisdiction")
                if pair_jurisdiction == "international_overview":
                    if ep_jur != "international_overview":
                        jurisdiction_ok = False
                        all_errors.append(
                            f"{pair_id} ({lang_code}): International fixture cites non-international evidence "
                            f"'{ep.get('passage_id')}' (jurisdiction='{ep_jur}')"
                        )
                elif pair_jurisdiction == "India":
                    if ep_jur != "India":
                        jurisdiction_ok = False
                        all_errors.append(
                            f"{pair_id} ({lang_code}): India fixture cites non-India evidence "
                            f"'{ep.get('passage_id')}' (jurisdiction='{ep_jur}')"
                        )

        if jurisdiction_ok:
            passed_checks += 1
            print(f"  [PASS] Jurisdiction Isolation verified: 100% evidence scoped to {pair_jurisdiction} across EN and HI")
        else:
            failed_checks += 1
            print(f"  [FAIL] Jurisdiction Isolation failed in {pair_id}")

        # 10. Corpus Activation Status Transparency Check
        total_checks += 1
        corpus_status_ok = True
        en_lims = en_obj.get("limitations", [])
        hi_lims = hi_obj.get("limitations", [])
        all_evidence = en_obj.get("evidence", []) + hi_obj.get("evidence", [])
        has_pending = any(ep.get("review_status") == "pending" for ep in all_evidence)
        if has_pending:
            if not any("pending" in lim.lower() for lim in en_lims) or not any("pending" in lim.lower() for lim in hi_lims):
                corpus_status_ok = False
                all_errors.append(f"{pair_id}: Contains pending evidence passages but limitations do not disclose pending status")
            # Ensure none are falsely labeled approved
            if any(ep.get("review_status") == "approved" for ep in all_evidence):
                corpus_status_ok = False
                all_errors.append(f"{pair_id}: Mixed approved and pending statuses without clear provenance")

        if corpus_status_ok:
            passed_checks += 1
            print(f"  [PASS] Corpus Activation Status Transparency verified (pending status disclosed across EN and HI)")
        else:
            failed_checks += 1
            print(f"  [FAIL] Corpus Activation Status Transparency failed in {pair_id}")

        # 10. Statutory Immutable Token Preservation
        audit = pair.get("semantic_audit_checks", {})
        immutable_tokens = audit.get("immutable_tokens", [])
        total_checks += 1
        hi_text_aggregate = (
            " ".join(hi_obj.get("assumptions", [])) + " " +
            " ".join(c.get("text", "") for c in hi_claims) + " " +
            " ".join(l for l in hi_lims) + " " +
            " ".join(e.get("locator", "") + " " + e.get("passage_id", "") + " " + e.get("source_id", "") for e in hi_obj.get("evidence", []))
        )
        missing_tokens = []
        for tok in immutable_tokens:
            if tok not in hi_text_aggregate:
                missing_tokens.append(tok)

        if not missing_tokens:
            passed_checks += 1
            print(f"  [PASS] Statutory Token Preservation verified ({len(immutable_tokens)} tokens)")
        else:
            failed_checks += 1
            err_msg = f"{pair_id}: Missing immutable tokens in Hindi text: {missing_tokens}"
            all_errors.append(err_msg)
            print(f"  [FAIL] {err_msg}")

        # 11. Semantic Audit: Negations
        negations = audit.get("negations", {})
        total_checks += 1
        neg_ok = True
        en_text_aggregate = " ".join(en_obj.get("assumptions", [])) + " " + " ".join(c.get("text", "") for c in en_claims) + " " + " ".join(en_lims)
        for en_neg in negations.get("en", []):
            if en_neg.lower() not in en_text_aggregate.lower():
                all_errors.append(f"{pair_id}: English text missing expected negation '{en_neg}'")
                neg_ok = False
        for hi_neg in negations.get("hi", []):
            if hi_neg not in hi_text_aggregate:
                all_errors.append(f"{pair_id}: Hindi text missing expected negation '{hi_neg}'")
                neg_ok = False
        if neg_ok:
            passed_checks += 1
            print(f"  [PASS] Semantic Negation Preservation verified")
        else:
            failed_checks += 1
            print(f"  [FAIL] Semantic Negation Preservation failed")

        # 12. Semantic Audit: Duties & Obligations
        duties = audit.get("duties", {})
        total_checks += 1
        duty_ok = True
        for en_duty in duties.get("en", []):
            if en_duty.lower() not in en_text_aggregate.lower():
                all_errors.append(f"{pair_id}: English text missing expected duty token '{en_duty}'")
                duty_ok = False
        for hi_duty in duties.get("hi", []):
            if hi_duty not in hi_text_aggregate:
                all_errors.append(f"{pair_id}: Hindi text missing expected duty token '{hi_duty}'")
                duty_ok = False
        if duty_ok:
            passed_checks += 1
            print(f"  [PASS] Statutory Duties Preservation verified")
        else:
            failed_checks += 1
            print(f"  [FAIL] Statutory Duties Preservation failed")

        # 13. Semantic Audit: Exceptions
        exceptions = audit.get("exceptions", {})
        total_checks += 1
        exc_ok = True
        for en_exc in exceptions.get("en", []):
            if en_exc.lower() not in en_text_aggregate.lower():
                all_errors.append(f"{pair_id}: English text missing expected exception token '{en_exc}'")
                exc_ok = False
        for hi_exc in exceptions.get("hi", []):
            if hi_exc not in hi_text_aggregate:
                all_errors.append(f"{pair_id}: Hindi text missing expected exception token '{hi_exc}'")
                exc_ok = False
        if exc_ok:
            passed_checks += 1
            print(f"  [PASS] Statutory Exceptions Preservation verified")
        else:
            failed_checks += 1
            print(f"  [FAIL] Statutory Exceptions Preservation failed")

        # 14. Jurisdiction Label Alignment
        total_checks += 1
        if en_obj.get("jurisdiction") == hi_obj.get("jurisdiction") == pair.get("jurisdiction"):
            passed_checks += 1
            print(f"  [PASS] Jurisdiction Label verified ({pair.get('jurisdiction')})")
        else:
            failed_checks += 1
            all_errors.append(f"{pair_id}: Jurisdiction label mismatch across pair")
            print(f"  [FAIL] Jurisdiction label mismatch")

        # 15. Safe Unreviewed Dynamic Translation Fallback
        total_checks += 1
        has_fallback = audit.get("unreviewed_fallback", False)
        if has_fallback:
            if UNREVIEWED_FALLBACK_EN in en_lims and UNREVIEWED_FALLBACK_HI in hi_lims:
                passed_checks += 1
                print(f"  [PASS] Unreviewed translation fallback banner verified")
            else:
                failed_checks += 1
                all_errors.append(f"{pair_id}: Missing unreviewed translation fallback banner in limitations")
                print(f"  [FAIL] Unreviewed translation fallback banner missing")
        else:
            # Fallback should not be injected when not unreviewed
            if UNREVIEWED_FALLBACK_EN not in en_lims and UNREVIEWED_FALLBACK_HI not in hi_lims:
                passed_checks += 1
                print(f"  [PASS] Standard reviewed limitations verified (no spurious fallback banner)")
            else:
                failed_checks += 1
                all_errors.append(f"{pair_id}: Spurious unreviewed translation banner found")
                print(f"  [FAIL] Spurious unreviewed translation banner found")

    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print(f"Total Checks:   {total_checks}")
    print(f"Passed Checks:  {passed_checks}")
    print(f"Failed Checks:  {failed_checks}")
    print("=" * 70)

    if failed_checks > 0:
        print(f"\n[FAIL] {failed_checks} check(s) failed:")
        for err in all_errors:
            print(f"  - {err}")
        return False

    print("\n[SUCCESS] 100% of multilingual answer checks passed successfully.")
    print("JSON Schema Validation: Draft 2020-12 compliant against contracts/v1/sahayak.schema.json.")
    print("Citation Parity: 100% across all evidence passages, source IDs, and claim attachments.")
    print("Jurisdiction Isolation: International overview cites 100% international evidence (0 India-only).")
    print("Corpus Status: Pending activation status transparently labeled across all fixtures.")
    print("Preservation: All statutory identifiers, numbers, and acronyms preserved in Latin script.")
    print("Semantic Fidelity: Negations, duties, and exceptions verified across English and Hindi pairs.")
    print("Safety Fallback: Localized limitation banner confirmed for unreviewed dynamic translations.")
    return True


if __name__ == "__main__":
    success = run_checks()
    sys.exit(0 if success else 1)
