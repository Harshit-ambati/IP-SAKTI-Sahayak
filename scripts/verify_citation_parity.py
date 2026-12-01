#!/usr/bin/env python3
"""
verify_citation_parity.py
Validation Suite for Trilingual Answer Contract, Paired Prompts, Referral Packets,
Citation Parity, Jurisdiction Isolation, and Semantic Preservation (Tasks D-03 & D-04).

Checks per fixture pair across English ('en'), Hindi ('hi'), and Telugu ('te'):
1. Formal JSON Schema validation directly against contracts/v1/sahayak.schema.json#/$defs/AnswerResult
   using jsonschema.Draft202012Validator (fails closed if jsonschema is unavailable).
2. Strict structural validation of EN, HI, and TE AnswerResult objects.
3. Paired intake prompts coverage across EN, HI, and TE.
4. 100% Citation Parity across EN, HI, and TE (evidence passage_ids, source_ids, claims[].evidence_ids).
5. Claim-to-evidence referential resolution within each language response.
6. Strict jurisdiction isolation across EN, HI, and TE (zero India domestic passages in international answers).
7. Corpus activation status transparency across EN, HI, and TE.
8. Immutable statutory token preservation in HI and TE.
9. Semantic negation, duty, and exception preservation across EN, HI, and TE.
10. Jurisdiction label alignment across EN, HI, and TE.
11. Safe unreviewed dynamic translation fallback banner across EN, HI, and TE.
12. ReferralPacket schema compliance & evidence_ids parity (when referral_packet is present).

Usage:
    python scripts/verify_citation_parity.py
"""

import csv
import io
import json
import sys
from pathlib import Path

# Force UTF-8 output encoding on Windows consoles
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
PASSAGES_PATH = REPO_ROOT / "data" / "corpus" / "passages.csv"
SCHEMA_PATH = REPO_ROOT / "contracts" / "v1" / "sahayak.schema.json"

VALID_STATUSES = {"clarify", "answered", "abstained", "referral"}
VALID_JURISDICTIONS = {"India", "international_overview"}
VALID_ROUTES = {
    "classical_generic", "patent_proprietary", "novel_non_classical",
    "phytopharmaceutical", "ayurveda_aahara", "cosmetic", "unknown"
}
VALID_REVIEW_STATUSES = {"approved", "pending", "rejected", "stale"}

LANGUAGES = [("en", "English"), ("hi", "Hindi"), ("te", "Telugu")]

FALLBACK_BANNERS = {
    "en": "Translation of this statutory provision is unreviewed; please refer to the original English text and official sources.",
    "hi": "इस प्रावधान का अनुवाद समीक्षाधीन है। कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।",
    "te": "ఈ చట్టపరమైన నిబంధన యొక్క అనువాదం సమీక్షలో ఉంది; దయచేసి మూల ఆంగ్ల పాఠ్యాన్ని మరియు అధికారిక వనరులను చూడండి.",
}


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
    if not isinstance(answer, dict) or not answer:
        return [f"[{lang}] missing or empty AnswerResult object"]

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

    if not isinstance(answer.get("assumptions"), list):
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


def build_json_schema_validator(def_name: str = "AnswerResult"):
    if not HAS_JSONSCHEMA or not SCHEMA_PATH.exists():
        return None
    with open(SCHEMA_PATH, mode="r", encoding="utf-8") as f:
        full_schema = json.load(f)

    wrapper_schema = {
        "$schema": full_schema.get("$schema", "https://json-schema.org/draft/2020-12/schema"),
        "$id": f"https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/blob/main/contracts/v1/sahayak-{def_name}.schema.json",
        "$defs": full_schema.get("$defs", {}),
        "$ref": f"#/$defs/{def_name}",
    }
    return jsonschema.Draft202012Validator(wrapper_schema)


def aggregate_text(obj: dict) -> str:
    claims = obj.get("claims", [])
    lims = obj.get("limitations", [])
    evs = obj.get("evidence", [])
    return (
        " ".join(obj.get("assumptions", [])) + " "
        + " ".join(c.get("text", "") for c in claims) + " "
        + " ".join(lims) + " "
        + " ".join(e.get("locator", "") + " " + e.get("passage_id", "") + " " + e.get("source_id", "") for e in evs)
    )


def normalize_corpus_jurisdiction(raw_jur: str) -> str:
    j = str(raw_jur or "").strip()
    if j.lower() in {"international", "international_overview"}:
        return "international_overview"
    return j


def normalize_corpus_review_status(raw_status: str) -> str:
    s = str(raw_status or "").strip().lower()
    if s in VALID_REVIEW_STATUSES:
        return s
    if "pending" in s:
        return "pending"
    if s in {"approved", "active"} or s.startswith("approved_"):
        return "approved"
    if "stale" in s or "superseded" in s or "omitted" in s:
        return "stale"
    if "reject" in s or "out_of_scope" in s or "excluded" in s:
        return "rejected"
    return s


def load_corpus_passages(passages_path: Path = PASSAGES_PATH) -> dict:
    if not passages_path.exists():
        raise FileNotFoundError(f"Corpus passages file not found: {passages_path}")

    passages = {}
    with open(passages_path, mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = str(row.get("passage_id", "")).strip()
            if not pid:
                continue
            raw_status = str(row.get("review_status", "")).strip()
            passages[pid] = {
                "passage_id": pid,
                "source_id": str(row.get("source_id", "")).strip(),
                "jurisdiction": normalize_corpus_jurisdiction(row.get("jurisdiction", "")),
                "locator": str(row.get("locator", "")).strip(),
                "raw_review_status": raw_status,
                "expected_review_status": normalize_corpus_review_status(raw_status),
            }
    return passages


def evaluate_fixtures(fixtures: list, corpus_passages: dict, verbose: bool = True):
    def log(msg: str = ""):
        if verbose:
            print(msg)

    answer_validator = build_json_schema_validator("AnswerResult")
    referral_validator = build_json_schema_validator("ReferralPacket")
    if answer_validator is not None and referral_validator is not None:
        log("[INFO] Initialized official Draft202012 JSON Schema Validators (AnswerResult & ReferralPacket)")
    else:
        log("[ERROR] 'jsonschema' package not available or schema file missing; formal JSON Schema checks will FAIL.")

    total_checks = 0
    passed_checks = 0
    failed_checks = 0
    all_errors = []

    for pair in fixtures:
        pair_id = pair.get("pair_id", "UNKNOWN")
        route = pair.get("route", "UNKNOWN")
        status = pair.get("status", "UNKNOWN")
        pair_jurisdiction = pair.get("jurisdiction", "UNKNOWN")
        log(f"\n--- Checking Scenario Set: {pair_id} [{route} | {status} | {pair_jurisdiction}] ---")

        lang_objs = {code: pair.get(code, {}) for code, _ in LANGUAGES}

        # 1-3. Formal JSON Schema Validation (EN, HI, TE)
        for code, label in LANGUAGES:
            total_checks += 1
            if answer_validator is not None:
                try:
                    answer_validator.validate(lang_objs[code])
                    passed_checks += 1
                    log(f"  [PASS] {label} ({code}) AnswerResult conforms to official JSON Schema (Draft 2020-12)")
                except Exception as e:
                    failed_checks += 1
                    err_msg = f"{pair_id} ({code.upper()}): JSON Schema validation error: {e}"
                    all_errors.append(err_msg)
                    log(f"  [FAIL] {err_msg}")
            else:
                failed_checks += 1
                err_msg = f"{pair_id} ({code.upper()}): Formal JSON Schema validation unavailable (requires 'jsonschema' package and contracts/v1/sahayak.schema.json)"
                all_errors.append(err_msg)
                log(f"  [FAIL] {err_msg}")

        # 4-6. Structural Constraints Validation (EN, HI, TE)
        for code, label in LANGUAGES:
            total_checks += 1
            errs = validate_answer_result(lang_objs[code], code)
            if errs:
                failed_checks += 1
                all_errors.extend([f"{pair_id} ({code.upper()}): {e}" for e in errs])
                log(f"  [FAIL] {label} ({code}) structural validation failed with {len(errs)} errors")
            else:
                passed_checks += 1
                log(f"  [PASS] {label} ({code}) AnswerResult structural constraints verified")

        # 7. Paired Intake Prompts Parity (EN, HI, TE)
        total_checks += 1
        prompts = pair.get("paired_intake_prompts", {})
        prompt_ok = all(isinstance(prompts.get(code), str) and prompts.get(code, "").strip() for code, _ in LANGUAGES)
        if prompt_ok:
            passed_checks += 1
            log("  [PASS] Paired intake prompts verified across EN, HI, and TE")
        else:
            failed_checks += 1
            err_msg = f"{pair_id}: Missing non-empty paired_intake_prompts for one or more of EN/HI/TE"
            all_errors.append(err_msg)
            log(f"  [FAIL] {err_msg}")

        # 8. 100% Evidence Passage Parity (EN == HI == TE)
        total_checks += 1
        ev_id_lists = {code: [e.get("passage_id") for e in obj.get("evidence", [])] for code, obj in lang_objs.items()}
        if ev_id_lists["en"] == ev_id_lists["hi"] == ev_id_lists["te"]:
            passed_checks += 1
            log(f"  [PASS] 100% Evidence Passage Parity (EN/HI/TE): {ev_id_lists['en']}")
        else:
            failed_checks += 1
            err_msg = f"{pair_id}: Evidence passage parity mismatch: {ev_id_lists}"
            all_errors.append(err_msg)
            log(f"  [FAIL] {err_msg}")

        # 9. 100% Source ID Parity (EN == HI == TE)
        total_checks += 1
        src_id_lists = {code: [e.get("source_id") for e in obj.get("evidence", [])] for code, obj in lang_objs.items()}
        if src_id_lists["en"] == src_id_lists["hi"] == src_id_lists["te"]:
            passed_checks += 1
            log(f"  [PASS] 100% Source ID Parity (EN/HI/TE): {src_id_lists['en']}")
        else:
            failed_checks += 1
            err_msg = f"{pair_id}: Source ID parity mismatch: {src_id_lists}"
            all_errors.append(err_msg)
            log(f"  [FAIL] {err_msg}")

        # 10. Claim-level Evidence ID Parity across EN, HI, TE
        total_checks += 1
        claims_by_lang = {code: obj.get("claims", []) for code, obj in lang_objs.items()}
        claim_counts = {c: len(lst) for c, lst in claims_by_lang.items()}
        claim_parity_ok = len(set(claim_counts.values())) == 1
        if claim_parity_ok:
            for c_idx in range(claim_counts["en"]):
                c_eids = {c: claims_by_lang[c][c_idx].get("evidence_ids", []) for c in claims_by_lang}
                if not (c_eids["en"] == c_eids["hi"] == c_eids["te"]):
                    claim_parity_ok = False
                    all_errors.append(f"{pair_id}: Claim[{c_idx}] evidence_ids mismatch across EN/HI/TE: {c_eids}")
        else:
            all_errors.append(f"{pair_id}: Claims count mismatch across EN/HI/TE: {claim_counts}")

        if claim_parity_ok:
            passed_checks += 1
            log(f"  [PASS] 100% Claim-level Evidence ID Parity across {claim_counts['en']} claims (EN/HI/TE)")
        else:
            failed_checks += 1
            log(f"  [FAIL] Claim-level Evidence ID Parity failure in {pair_id}")

        # 11. Claim-to-Evidence Referential Integrity (EN, HI, TE)
        total_checks += 1
        ref_integrity_ok = True
        for code, obj in lang_objs.items():
            ev_set = {e.get("passage_id") for e in obj.get("evidence", [])}
            for c_idx, c in enumerate(obj.get("claims", [])):
                for eid in c.get("evidence_ids", []):
                    if eid not in ev_set:
                        ref_integrity_ok = False
                        all_errors.append(
                            f"{pair_id} ({code.upper()}): Claim[{c_idx}] cites '{eid}' missing from evidence {ev_set}"
                        )
        if ref_integrity_ok:
            passed_checks += 1
            log("  [PASS] Claim-to-Evidence Referential Integrity verified across EN, HI, and TE")
        else:
            failed_checks += 1
            log(f"  [FAIL] Claim-to-Evidence Referential Integrity failure in {pair_id}")

        # 12. Strict Jurisdiction Isolation & Corpus Record Resolution across EN, HI, and TE
        total_checks += 1
        jurisdiction_ok = True
        for code, obj in lang_objs.items():
            for ep in obj.get("evidence", []):
                pid = ep.get("passage_id")
                ep_jur = ep.get("jurisdiction")
                if ep_jur != pair_jurisdiction:
                    jurisdiction_ok = False
                    all_errors.append(
                        f"{pair_id} ({code.upper()}): Fixture '{pair_jurisdiction}' cites '{pid}' "
                        f"with mismatched jurisdiction '{ep_jur}'"
                    )
                corpus_rec = corpus_passages.get(pid)
                if not corpus_rec:
                    jurisdiction_ok = False
                    all_errors.append(
                        f"{pair_id} ({code.upper()}): Cited passage '{pid}' does not exist in data/corpus/passages.csv"
                    )
                else:
                    if corpus_rec["jurisdiction"] != pair_jurisdiction:
                        jurisdiction_ok = False
                        all_errors.append(
                            f"{pair_id} ({code.upper()}): Passage '{pid}' corpus jurisdiction '{corpus_rec['jurisdiction']}' "
                            f"does not match fixture jurisdiction '{pair_jurisdiction}'"
                        )
                    if corpus_rec["source_id"] != ep.get("source_id"):
                        jurisdiction_ok = False
                        all_errors.append(
                            f"{pair_id} ({code.upper()}): Passage '{pid}' source_id '{ep.get('source_id')}' "
                            f"does not match corpus source_id '{corpus_rec['source_id']}'"
                        )
        if jurisdiction_ok:
            passed_checks += 1
            log(f"  [PASS] Jurisdiction Isolation & Corpus Resolution verified: 100% evidence scoped to {pair_jurisdiction} across EN/HI/TE")
        else:
            failed_checks += 1
            log(f"  [FAIL] Jurisdiction Isolation or Corpus Resolution failed in {pair_id}")

        # 13. Corpus Activation Status Parity & Transparency (EN, HI, TE)
        total_checks += 1
        corpus_status_ok = True
        all_evidence = [ep for obj in lang_objs.values() for ep in obj.get("evidence", [])]
        for code, obj in lang_objs.items():
            for ep in obj.get("evidence", []):
                pid = ep.get("passage_id")
                ep_status = ep.get("review_status")
                corpus_rec = corpus_passages.get(pid)
                if not corpus_rec:
                    corpus_status_ok = False
                    all_errors.append(
                        f"{pair_id} ({code.upper()}): Cannot verify review_status for missing corpus passage '{pid}'"
                    )
                elif ep_status != corpus_rec["expected_review_status"]:
                    corpus_status_ok = False
                    all_errors.append(
                        f"{pair_id} ({code.upper()}): Passage '{pid}' has review_status '{ep_status}', "
                        f"expected '{corpus_rec['expected_review_status']}' from corpus record '{corpus_rec['raw_review_status']}'"
                    )

        has_pending = any(ep.get("review_status") == "pending" for ep in all_evidence)
        if has_pending:
            for code, obj in lang_objs.items():
                lims = obj.get("limitations", [])
                if not any("pending" in lim.lower() for lim in lims):
                    corpus_status_ok = False
                    all_errors.append(
                        f"{pair_id} ({code.upper()}): Pending evidence present but limitations do not disclose pending status"
                    )
            if any(ep.get("review_status") == "approved" for ep in all_evidence):
                corpus_status_ok = False
                all_errors.append(f"{pair_id}: Mixed approved and pending statuses without clear provenance")
        if corpus_status_ok:
            passed_checks += 1
            log("  [PASS] Corpus Activation Status Parity & Transparency verified across EN, HI, and TE")
        else:
            failed_checks += 1
            log(f"  [FAIL] Corpus Activation Status Parity or Transparency failed in {pair_id}")

        # 14. Statutory Immutable Token Preservation (HI and TE)
        audit = pair.get("semantic_audit_checks", {})
        immutable_tokens = audit.get("immutable_tokens", [])
        text_agg = {code: aggregate_text(obj) for code, obj in lang_objs.items()}

        total_checks += 1
        tok_ok = True
        for code in ("hi", "te"):
            missing = [tok for tok in immutable_tokens if tok not in text_agg[code]]
            if missing:
                tok_ok = False
                all_errors.append(f"{pair_id} ({code.upper()}): Missing immutable tokens: {missing}")
        if tok_ok:
            passed_checks += 1
            log(f"  [PASS] Statutory Token Preservation verified in HI and TE ({len(immutable_tokens)} tokens)")
        else:
            failed_checks += 1
            log(f"  [FAIL] Statutory Token Preservation failed in {pair_id}")

        # 15-17. Semantic Audit Checks: Negations, Duties, Exceptions (EN, HI, TE)
        for field_name, label in [("negations", "Negation"), ("duties", "Duties"), ("exceptions", "Exceptions")]:
            total_checks += 1
            spec = audit.get(field_name, {})
            sem_ok = True
            for code, _ in LANGUAGES:
                for phrase in spec.get(code, []):
                    haystack = text_agg[code].lower() if code == "en" else text_agg[code]
                    needle = phrase.lower() if code == "en" else phrase
                    if needle not in haystack:
                        sem_ok = False
                        all_errors.append(f"{pair_id} ({code.upper()}): Missing expected {label.lower()} '{phrase}'")
            if sem_ok:
                passed_checks += 1
                log(f"  [PASS] Semantic {label} Preservation verified across EN, HI, and TE")
            else:
                failed_checks += 1
                log(f"  [FAIL] Semantic {label} Preservation failed in {pair_id}")

        # 18. Jurisdiction Label Alignment (EN == HI == TE == pair.jurisdiction)
        total_checks += 1
        jurs = {code: obj.get("jurisdiction") for code, obj in lang_objs.items()}
        if jurs["en"] == jurs["hi"] == jurs["te"] == pair_jurisdiction:
            passed_checks += 1
            log(f"  [PASS] Jurisdiction Label verified across EN/HI/TE ({pair_jurisdiction})")
        else:
            failed_checks += 1
            all_errors.append(f"{pair_id}: Jurisdiction label mismatch across EN/HI/TE: {jurs}")
            log(f"  [FAIL] Jurisdiction label mismatch in {pair_id}")

        # 19. Safe Unreviewed Dynamic Translation Fallback (EN, HI, TE)
        total_checks += 1
        has_fallback = audit.get("unreviewed_fallback", False)
        fb_ok = True
        for code, _ in LANGUAGES:
            lims = lang_objs[code].get("limitations", [])
            banner = FALLBACK_BANNERS[code]
            if has_fallback and banner not in lims:
                fb_ok = False
                all_errors.append(f"{pair_id} ({code.upper()}): Missing unreviewed dynamic translation fallback banner")
            elif not has_fallback and banner in lims:
                fb_ok = False
                all_errors.append(f"{pair_id} ({code.upper()}): Unexpected fallback banner in reviewed fixture")
        if fb_ok:
            passed_checks += 1
            msg = "Unreviewed translation fallback banner verified (EN/HI/TE)" if has_fallback else "Standard reviewed limitations verified (EN/HI/TE)"
            log(f"  [PASS] {msg}")
        else:
            failed_checks += 1
            log(f"  [FAIL] Fallback banner audit failed in {pair_id}")

        # 20. ReferralPacket schema, jurisdiction isolation, corpus resolution & evidence_ids parity
        if "referral_packet" in pair:
            total_checks += 1
            rp_map = pair["referral_packet"]
            rp_ok = True
            rp_eids = {}
            for code, _ in LANGUAGES:
                rp_obj = rp_map.get(code)
                if not rp_obj:
                    rp_ok = False
                    all_errors.append(f"{pair_id} ({code.upper()}): Missing referral_packet")
                    continue
                if referral_validator is not None:
                    try:
                        referral_validator.validate(rp_obj)
                    except Exception as e:
                        rp_ok = False
                        all_errors.append(f"{pair_id} ({code.upper()}): ReferralPacket schema error: {e}")
                else:
                    rp_ok = False
                    all_errors.append(f"{pair_id} ({code.upper()}): ReferralPacket formal validation unavailable")

                if rp_obj.get("language") != code:
                    rp_ok = False
                    all_errors.append(
                        f"{pair_id} ({code.upper()}): ReferralPacket language '{rp_obj.get('language')}' does not match '{code}'"
                    )

                rp_jur = rp_obj.get("jurisdiction")
                if rp_jur != pair_jurisdiction:
                    rp_ok = False
                    all_errors.append(
                        f"{pair_id} ({code.upper()}): ReferralPacket jurisdiction '{rp_jur}' "
                        f"does not match fixture jurisdiction '{pair_jurisdiction}'"
                    )

                if rp_obj.get("route") != route:
                    rp_ok = False
                    all_errors.append(
                        f"{pair_id} ({code.upper()}): ReferralPacket route '{rp_obj.get('route')}' does not match '{route}'"
                    )

                ev_by_id = {ep.get("passage_id"): ep for ep in lang_objs[code].get("evidence", [])}
                eids = rp_obj.get("evidence_ids", [])
                rp_eids[code] = eids
                for eid in eids:
                    corpus_rec = corpus_passages.get(eid)
                    if not corpus_rec:
                        rp_ok = False
                        all_errors.append(
                            f"{pair_id} ({code.upper()}): ReferralPacket cites nonexistent passage ID '{eid}' missing from data/corpus/passages.csv"
                        )
                    elif corpus_rec["jurisdiction"] != rp_jur:
                        rp_ok = False
                        all_errors.append(
                            f"{pair_id} ({code.upper()}): ReferralPacket ({rp_jur}) cites '{eid}' whose corpus jurisdiction is '{corpus_rec['jurisdiction']}'"
                        )

                    ep = ev_by_id.get(eid)
                    if not ep:
                        rp_ok = False
                        all_errors.append(
                            f"{pair_id} ({code.upper()}): ReferralPacket cites '{eid}' missing from {code.upper()} AnswerResult evidence"
                        )
                    elif ep.get("jurisdiction") != rp_jur:
                        rp_ok = False
                        all_errors.append(
                            f"{pair_id} ({code.upper()}): ReferralPacket ({rp_jur}) cites '{eid}' whose evidence jurisdiction is '{ep.get('jurisdiction')}'"
                        )

            if len(rp_eids) == len(LANGUAGES) and not (rp_eids["en"] == rp_eids["hi"] == rp_eids["te"]):
                rp_ok = False
                all_errors.append(f"{pair_id}: ReferralPacket evidence_ids mismatch across EN/HI/TE: {rp_eids}")

            if rp_ok:
                passed_checks += 1
                log(
                    f"  [PASS] ReferralPacket Draft 2020-12 Schema, Jurisdiction ({pair_jurisdiction}), "
                    f"Evidence Resolution & Parity verified (EN/HI/TE): {rp_eids['en']}"
                )
            else:
                failed_checks += 1
                log(f"  [FAIL] ReferralPacket verification failed in {pair_id}")

    return total_checks, passed_checks, failed_checks, all_errors


def run_checks(fixtures_path: Path = FIXTURES_PATH, passages_path: Path = PASSAGES_PATH):
    print("=" * 70)
    print("IP-SAKTI Sahayak — Task D-04 Verification Suite")
    print("Trilingual Answer Contract (EN/HI/TE), Citation Parity & Referral Checks")
    print("=" * 70)

    if not fixtures_path.exists():
        print(f"[FAIL] Fixtures file not found: {fixtures_path}")
        sys.exit(1)

    try:
        with open(fixtures_path, mode="r", encoding="utf-8") as f:
            fixtures = json.load(f)
    except Exception as e:
        print(f"[FAIL] Malformed JSON in {fixtures_path.name}: {e}")
        sys.exit(1)

    try:
        corpus_passages = load_corpus_passages(passages_path)
    except Exception as e:
        print(f"[FAIL] Failed to load corpus passages from {passages_path}: {e}")
        sys.exit(1)

    print(
        f"[INFO] Loaded {len(fixtures)} trilingual scenario sets from {fixtures_path.name} "
        f"and {len(corpus_passages)} corpus records from {passages_path.name}"
    )

    total_checks, passed_checks, failed_checks, all_errors = evaluate_fixtures(
        fixtures, corpus_passages, verbose=True
    )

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

    print("\n[SUCCESS] 100% of trilingual answer, prompt, and referral checks passed successfully.")
    print("JSON Schema Validation: Draft 2020-12 compliant across EN, HI, and TE (AnswerResult & ReferralPacket).")
    print("Citation Parity: 100% across EN, HI, and TE evidence passages, source IDs, and claim attachments.")
    print("Jurisdiction Isolation: International overview cites 100% international evidence across EN, HI, and TE.")
    print("Corpus Status: Pending activation status verified against corpus records and transparently labeled across EN, HI, and TE.")
    print("Preservation: All statutory identifiers, numbers, and acronyms preserved in Latin script.")
    print("Semantic Fidelity: Negations, duties, and exceptions verified across English, Hindi, and Telugu.")
    print("Safety Fallback: Uncertainty fallback banner confirmed for unreviewed dynamic translations across EN, HI, and TE.")
    return True


if __name__ == "__main__":
    success = run_checks()
    sys.exit(0 if success else 1)
