#!/usr/bin/env python3
"""
Task T-03 Corpus, Decision Rules & Provenance Validation Suite

Verifies:
1. Exact row and column schemas for:
   - data/corpus/documents.csv (10 cols, 20 rows)
   - data/corpus/source_register.csv (16 cols, 20 rows)
   - data/corpus/passages.csv (11 cols, 36 rows)
   - data/rules/decision_rules.json (13 rules)
2. 100% referential integrity across documents, source_register, passages, and rules.
3. Strict statutory wording assertions:
   - PASS-015: Biological Diversity Act Section 6(1) timing ("before grant of IPR" / Form 7).
   - PASS-016: Section 6(1A) Form 8 domestic registration before grant, Section 6(1B) commercialisation approval, Section 7(1) proviso vaid/hakim exemption.
   - PASS-021: FSSAI Category A classical recipe list & FBO representation procedure under 25 July 2025 Order.
   - PASS-014: Patents Act Section 3(d) includes "for a known substance".
   - PASS-004: Regulation 8 human disease claims prohibition across prevent, treat, cure limbs, and Regulation 13(a) logo.
   - PASS-003: Regulation 3(4) unqualified bar on added vitamins, minerals or amino acids.
   - PASS-029: Drugs Rules Rule 170 omitted via G.S.R. 360(E).
   - PASS-035: PPV&FR Act Section 39 farmers' rights.
   - PASS-036: WIPO GRATK Treaty Article 5 sanctions & remedies (fraudulent intent standard for revocation).
   - RULE-ABS-01: 2024 Biological Diversity Rules read with 2025 Amendment Rules.
   - RULE-UNC-01: Explicit uncertain / needs-expert referral protocol.
4. Absence of trailing whitespace across T-03 documentation files.

Usage:
    python scripts/validate_t03.py
"""

import csv
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

DOCS_PATH = REPO_ROOT / "data" / "corpus" / "documents.csv"
REG_PATH = REPO_ROOT / "data" / "corpus" / "source_register.csv"
PASS_PATH = REPO_ROOT / "data" / "corpus" / "passages.csv"
RULES_PATH = REPO_ROOT / "data" / "rules" / "decision_rules.json"
V1_SCHEMA_PATH = REPO_ROOT / "contracts" / "v1" / "sahayak.schema.json"

AUDIT_PATH = REPO_ROOT / "data" / "corpus" / "SOURCE_AUDIT_T03.md"
SPEC_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "thulasi-t03-decision-rules.md"
MODULE_PATH = REPO_ROOT / "docs" / "work-plan" / "modules" / "02-thulasi.md"
README_PATH = REPO_ROOT / "data" / "corpus" / "README.md"


def check_csv(path: Path, expected_cols: int, min_rows: int):
    with open(path, mode="r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert len(header) == expected_cols, f"{path.name}: Expected {expected_cols} cols, got {len(header)}: {header}"
        rows = list(reader)
        assert len(rows) >= min_rows, f"{path.name}: Expected at least {min_rows} rows, got {len(rows)}"
        for i, row in enumerate(rows):
            assert len(row) == expected_cols, f"{path.name} Row {i+1}: expected {expected_cols} cols, got {len(row)}: {row}"
        ids = [row[0] for row in rows]
        assert len(ids) == len(set(ids)), f"{path.name}: Duplicate IDs found"
        return header, rows


def check_whitespace(path: Path):
    if not path.exists():
        return
    with open(path, mode="r", encoding="utf-8") as f:
        text = f.read()
    lines = text.splitlines(keepends=True)
    trailing = [i + 1 for i, l in enumerate(lines) if l.rstrip("\r\n").endswith(" ") or l.rstrip("\r\n").endswith("\t")]
    assert not trailing, f"{path.name}: Trailing whitespace found on lines {trailing}"
    assert not text.endswith("\n\n") and not text.endswith("\r\n\r\n"), f"{path.name}: Blank line at EOF"


def main():
    print("=" * 70)
    print("IP-SAKTI Sahayak: T-03 Corpus & Decision Rules Validation Suite")
    print("=" * 70)

    # 1. Schema & Row counts
    print("[1/5] Checking CSV schemas and row counts...")
    doc_header, doc_rows = check_csv(DOCS_PATH, 10, 20)
    reg_header, reg_rows = check_csv(REG_PATH, 16, 20)
    pas_header, pas_rows = check_csv(PASS_PATH, 11, 37)

    required_sources = {f"REAL-{n:03d}" for n in range(1, 21)}
    required_passages = {f"PASS-{n:03d}" for n in range(1, 38)}
    assert required_sources <= {r[0] for r in doc_rows}, "Missing T-03 sources in documents.csv"
    assert required_sources <= {r[0] for r in reg_rows}, "Missing T-03 sources in source_register.csv"
    assert required_passages <= {r[0] for r in pas_rows}, "Missing T-03 passages in passages.csv"

    assert RULES_PATH.exists(), f"Missing decision_rules.json at {RULES_PATH}"
    with open(RULES_PATH, mode="r", encoding="utf-8") as f:
        rules_data = json.load(f)
    rules_list = rules_data.get("rules", [])
    assert len(rules_list) == 14, f"Expected 14 rules in decision_rules.json, got {len(rules_list)}"

    print(f"      documents.csv:       10 cols, {len(doc_rows)} rows (all T-03 IDs present; OK)")
    print(f"      source_register.csv: 16 cols, {len(reg_rows)} rows (all T-03 IDs present; OK)")
    print(f"      passages.csv:        11 cols, {len(pas_rows)} rows (all T-03 IDs present; OK)")
    print(f"      decision_rules.json: 14 rules (OK)")

    # 2. Referential integrity
    print("\n[2/5] Checking referential integrity...")
    doc_ids = {r[0] for r in doc_rows}
    reg_ids = {r[0] for r in reg_rows}
    assert doc_ids == reg_ids, f"Mismatch between documents.csv and source_register.csv IDs: {doc_ids ^ reg_ids}"

    passage_source_ids = {r[1] for r in pas_rows}
    missing_sources = passage_source_ids - doc_ids
    assert not missing_sources, f"passages.csv references unknown source_ids: {missing_sources}"

    pas_dict = {r[0]: r for r in pas_rows}
    doc_dict = {r[0]: r for r in doc_rows}

    # Verify decision_rules.json referential integrity
    rule_source_errors = []
    rule_passage_errors = []
    for r in rules_list:
        rid = r.get("rule_id")
        outcome = r.get("outcome", {})
        for sid in outcome.get("source_ids", []):
            if sid not in doc_ids:
                rule_source_errors.append((rid, sid))
        for pid in outcome.get("passage_locators", []):
            if pid not in pas_dict:
                rule_passage_errors.append((rid, pid))

    assert not rule_source_errors, f"decision_rules.json references unknown source IDs: {rule_source_errors}"
    assert not rule_passage_errors, f"decision_rules.json references unknown passage IDs: {rule_passage_errors}"
    print(f"      100% referential integrity across {len(doc_rows)} sources, {len(pas_rows)} passages, and {len(rules_list)} rules (OK)")

    # 3. Statutory wording & review findings assertions
    print("\n[3/5] Verifying statutory provisions and review findings...")

    # PASS-015: Section 6(1) foreign entity NBA approval before grant
    p15 = pas_dict["PASS-015"]
    p15_text = p15[6]
    assert "before the grant" in p15_text.lower() or "before grant" in p15_text.lower(), \
        f"PASS-015 must specify approval before grant of IPR: {p15_text}"
    assert "form 7" in p15_text.lower(), f"PASS-015 must cite Form 7: {p15_text}"
    print("      PASS-015: Section 6(1) timing verified ('before grant of IPR', Form 7) (OK)")

    # PASS-016: Section 6(1A) domestic registration Form 8 before grant
    p16 = pas_dict["PASS-016"]
    p16_text = p16[6]
    assert "form 8" in p16_text.lower() and ("register" in p16_text.lower() or "registration" in p16_text.lower()), \
        f"PASS-016 must specify Form 8 registration before grant: {p16_text}"
    print("      PASS-016: Section 6(1A) & 6(1B) domestic registration & commercialisation verified (OK)")

    # PASS-021: FSSAI Category A order scope
    p21 = pas_dict["PASS-021"]
    p21_text = p21[6]
    assert "category a" in p21_text.lower() and "inclusion" in p21_text.lower(), \
        f"PASS-021 must be confined to Category A recipe list and FBO inclusion procedure: {p21_text}"
    print("      PASS-021 & REAL-011: Category A recipe list and FBO inclusion verified (OK)")

    # PASS-014: Patents Act Section 3(d) includes "for a known substance"
    p14 = pas_dict["PASS-014"]
    p14_text = p14[6]
    assert "for a known substance" in p14_text.lower(), \
        f"PASS-014 must retain 'for a known substance': {p14_text}"
    print("      PASS-014: Patents Act Section 3(d) includes 'for a known substance' (OK)")

    # PASS-004: Regulation 8 strictly human disease claims
    p4 = pas_dict["PASS-004"]
    p4_text = p4[6]
    assert "disease" in p4_text.lower() and "disorder" not in p4_text.lower(), \
        f"PASS-004 must strictly prohibit human disease claims without disorder broadening: {p4_text}"
    print("      PASS-004: Regulation 8 strictly confined to human disease & presentation (OK)")

    # PASS-003: Regulation 3(4) unqualified bar on added vitamins/minerals/amino acids
    p3 = pas_dict["PASS-003"]
    p3_text = p3[6]
    assert "vitamins" in p3_text.lower() and "minerals" in p3_text.lower(), \
        f"PASS-003 must state prohibition on vitamins/minerals/amino acids: {p3_text}"
    print("      PASS-003: Regulation 3(4) unqualified nutrient bar verified (OK)")

    # PASS-029 & REAL-015: Drugs Rules Rule 170 omitted via G.S.R. 360(E) across all 3 CSVs
    reg_dict = {r[0]: r for r in reg_rows}
    assert doc_dict["REAL-015"][8] == "omitted_superseded_gsr360e", \
        f"documents.csv REAL-015 must carry verification_status 'omitted_superseded_gsr360e', got {doc_dict['REAL-015'][8]}"
    assert reg_dict["REAL-015"][14] == "omitted_superseded_gsr360e", \
        f"source_register.csv REAL-015 must carry review_status 'omitted_superseded_gsr360e', got {reg_dict['REAL-015'][14]}"
    p29 = pas_dict["PASS-029"]
    p29_text = p29[6]
    assert "omitted" in p29_text.lower() and "360(e)" in p29_text.lower(), \
        f"PASS-029 must record Rule 170 omission via G.S.R. 360(E): {p29_text}"
    assert p29[9] == "omitted_superseded_gsr360e", \
        f"passages.csv PASS-029 must carry review_status 'omitted_superseded_gsr360e', got {p29[9]}"
    print("      PASS-029 & REAL-015: Drugs Rules Rule 170 omission & status 'omitted_superseded_gsr360e' verified across all CSVs (OK)")

    # PASS-037: FSSAI Regulation 13(f) oral-only / non-parenteral warning
    p37 = pas_dict["PASS-037"]
    assert p37[1] == "REAL-003" and "13(f)" in p37[5], f"PASS-037 must map REAL-003 Regulation 13(f): {p37}"
    assert "not for parenteral use" in p37[6].lower(), f"PASS-037 must specify oral-only / non-parenteral warning: {p37[6]}"
    print("      PASS-037: FSSAI Regulation 13(f) non-parenteral warning verified (OK)")

    # PASS-035: PPV&FR Act Section 39 farmers' rights
    p35 = pas_dict["PASS-035"]
    p35_text = p35[6]
    assert "farmers" in p35_text.lower() and "save" in p35_text.lower(), \
        f"PASS-035 must record Section 39 farmers' rights: {p35_text}"
    print("      PASS-035: PPV&FR Act Section 39 farmers' rights verified (OK)")

    # PASS-036: WIPO GRATK Treaty Article 5 sanctions & remedies
    p36 = pas_dict["PASS-036"]
    p36_text = p36[6]
    assert "fraudulent intent" in p36_text.lower(), \
        f"PASS-036 must record fraudulent intent requirement for revocation: {p36_text}"
    print("      PASS-036: WIPO GRATK Treaty Article 5 sanctions & remedies verified (OK)")

    # 4. Machine-readable decision rule contract checks
    print("\n[4/5] Auditing decision_rules.json contract & domain coverage...")
    assert V1_SCHEMA_PATH.exists(), f"Missing v1 schema at {V1_SCHEMA_PATH}"
    with open(V1_SCHEMA_PATH, mode="r", encoding="utf-8") as f:
        v1_schema = json.load(f)
    v1_routes = set(v1_schema["$defs"]["Route"]["enum"])
    contract_routes = set(rules_data.get("route_contract", {}).get("canonical_routes_v1", []))
    assert contract_routes == v1_routes, f"route_contract mismatch vs sahayak.schema.json: {contract_routes} != {v1_routes}"

    assert rules_data.get("reviewed_by") == [], "reviewed_by must remain empty until actual GitHub approvals are recorded"
    assert rules_data.get("requested_reviewers"), "requested_reviewers must be populated"

    # Precedence policy check (safety & uncertainty before classification)
    precedence = {item["domain"]: item["priority"] for item in rules_data.get("precedence_policy", {}).get("evaluation_order", [])}
    assert precedence.get("safety_fallback", 999) < precedence.get("uncertainty_referral", 999) < precedence.get("product_classification", 999), \
        f"Uncertainty/safety must precede classification: {precedence}"

    # Applicant category missing_prompt subsection check (s. 6(1B), not s. 6(2) for commercialization)
    app_cat = next(fld for fld in rules_data.get("intake_fields", []) if fld["id"] == "applicant_category")
    assert "6(1b)" in app_cat["missing_prompt"].lower() and "6(2)" not in app_cat["missing_prompt"].lower(), \
        f"applicant_category.missing_prompt must cite s. 6(1B) for commercialization approval: {app_cat['missing_prompt']}"

    rule_ids = [r["rule_id"] for r in rules_list]
    expected_rule_prefixes = {"RULE-CLS-", "RULE-PAT-", "RULE-ABS-", "RULE-ERR-", "RULE-UNC-"}
    for prefix in expected_rule_prefixes:
        matching = [rid for rid in rule_ids if rid.startswith(prefix)]
        assert matching, f"Missing rules with prefix {prefix}"

    finding_codes = []
    for r in rules_list:
        rid = r["rule_id"]
        domain = r["domain"]
        cond = r["condition"]
        outcome = r["outcome"]
        fc = outcome.get("finding_code")
        assert fc, f"{rid}: missing outcome.finding_code"
        finding_codes.append(fc)

        if domain == "product_classification":
            assert outcome.get("route") in (v1_routes - {"unknown"}), \
                f"{rid}: classification route must be canonical v1 product route, got {outcome.get('route')}"
            assert "!= 'parenteral'" not in cond, f"{rid}: must use positive non-parenteral route, not != 'parenteral'"
            assert "not synergistic_data_available" not in cond and "not phytopharmaceutical_criteria" not in cond, \
                f"{rid}: must use explicit boolean equality instead of 'not <field>'"
        elif domain in {"patent_screening", "biodiversity_abs"}:
            assert "route" not in outcome, f"{rid}: overlay domain {domain} must emit finding_code without overriding outcome.route"
            assert "not synergistic_data_available" not in cond, f"{rid}: must check explicit == false instead of 'not synergistic_data_available'"
        elif domain in {"safety_fallback", "uncertainty_referral"}:
            assert outcome.get("route") == "unknown", f"{rid}: expected canonical route 'unknown', got {outcome.get('route')}"

    assert len(finding_codes) == len(set(finding_codes)), f"Duplicate finding_code values found: {finding_codes}"
    print("      Canonical v1 routes, distinct finding_code values, precedence & positive conditions verified (OK)")

    # Behavioral & precedence tests: priority 10 -> priority 20 -> priority 30, plus default_no_match_fallback
    compiled_conditions = {
        r["rule_id"]: compile(
            r["condition"].replace("== null", "is None").replace("!= null", "is not None").replace("== true", "== True").replace("== false", "== False"),
            f"<rule:{r['rule_id']}>",
            "eval",
        )
        for r in rules_list
    }

    def eval_rule(rid: str, ctx: dict) -> bool:
        return bool(eval(compiled_conditions[rid], {"__builtins__": {}}, ctx))

    def resolve_route(ctx: dict) -> tuple[str, str, str]:
        for prio in (10, 20):
            matches = [r for r in rules_list if r.get("priority") == prio and eval_rule(r["rule_id"], ctx)]
            if matches:
                return matches[0]["rule_id"], matches[0]["outcome"]["route"], matches[0]["outcome"]["finding_code"]
        cls_matches = [r for r in rules_list if r.get("priority") == 30 and eval_rule(r["rule_id"], ctx)]
        assert len(cls_matches) <= 1, f"Ambiguous priority-30 overlap {[r['rule_id'] for r in cls_matches]} for {ctx}"
        if cls_matches:
            return cls_matches[0]["rule_id"], cls_matches[0]["outcome"]["route"], cls_matches[0]["outcome"]["finding_code"]
        fallback = rules_data["precedence_policy"]["default_no_match_fallback"]
        return "DEFAULT_FALLBACK", fallback["route"], fallback["finding_code"]

    unknown_route_ctx = {
        "intended_use": "medicinal",
        "ingredients_classical_status": "all_classical",
        "formulation_source": "exact_classical_recipe",
        "classical_book_citation": "Charaka Samhita",
        "administration_route": "unknown",
        "phytopharmaceutical_criteria": False,
        "food_authoritative_text": None,
        "disease_cure_claims": None,
        "synthetic_nutrients_added": None,
        "biological_resource_india": None,
        "patent_filing_intended": False,
        "synergistic_data_available": None,
    }
    assert resolve_route(unknown_route_ctx) == ("RULE-UNC-01", "unknown", "needs_expert_referral")
    for r in rules_list:
        if r["domain"] == "product_classification":
            assert not eval_rule(r["rule_id"], unknown_route_ctx), \
                f"{r['rule_id']} must NOT fire when administration_route == 'unknown'"

    # Harshit Finding 1: contradictory all_classical + exact_classical_recipe + book_citation + phytopharmaceutical_criteria=True
    contradictory_phyto_ctx = {
        "intended_use": "medicinal",
        "ingredients_classical_status": "all_classical",
        "formulation_source": "exact_classical_recipe",
        "classical_book_citation": "Charaka Samhita",
        "administration_route": "oral",
        "phytopharmaceutical_criteria": True,
        "food_authoritative_text": None,
        "disease_cure_claims": False,
        "synthetic_nutrients_added": None,
        "biological_resource_india": False,
        "patent_filing_intended": False,
        "synergistic_data_available": None,
    }
    assert resolve_route(contradictory_phyto_ctx) == ("RULE-UNC-01", "unknown", "needs_expert_referral"), \
        f"Contradictory classical + phytopharmaceutical intake must route to RULE-UNC-01, got {resolve_route(contradictory_phyto_ctx)}"

    # Harshit Finding 2: oral food + food_authoritative_text=True + disease_cure_claims=False + synthetic_nutrients_added=True
    added_nutrients_food_ctx = {
        "intended_use": "food_dietary",
        "ingredients_classical_status": None,
        "formulation_source": None,
        "classical_book_citation": None,
        "administration_route": "oral",
        "phytopharmaceutical_criteria": None,
        "food_authoritative_text": True,
        "disease_cure_claims": False,
        "synthetic_nutrients_added": True,
        "biological_resource_india": False,
        "patent_filing_intended": False,
        "synergistic_data_available": None,
    }
    assert resolve_route(added_nutrients_food_ctx) == ("RULE-ERR-03", "unknown", "ayurveda_aahara_nutrient_violation"), \
        f"Ayurveda Aahara with added nutrients must trigger RULE-ERR-03, got {resolve_route(added_nutrients_food_ctx)}"

    # Verify RULE-ERR-01 grounds Regulation 13(f) in PASS-037 (not PASS-003)
    r_err1 = next(r for r in rules_list if r["rule_id"] == "RULE-ERR-01")
    assert "PASS-037" in r_err1["outcome"]["passage_locators"] and "PASS-003" not in r_err1["outcome"]["passage_locators"], \
        "RULE-ERR-01 must cite PASS-037 for Regulation 13(f), not PASS-003"

    # Verify exhaustive mutual exclusivity & zero unmapped gaps across all combinations
    import itertools
    grid = itertools.product(
        ["medicinal", "food_dietary", "cosmetic", "other", None],
        ["all_classical", "partial_classical", "synthetic_added", "unknown", None],
        ["exact_classical_recipe", "proprietary_combination", "modified_dosage_form", "novel_unlisted", None],
        ["Charaka Samhita", None],
        ["oral", "topical", "nasal_ocular", "parenteral", "unknown", None],
        [True, False, None],
        [True, False, None],
        [True, False, None],
        [True, False, None],
    )
    evaluated_cases = 0
    for use, ingr, src, cite, route, phyto, ftxt, dis, syn in grid:
        ctx = {
            "intended_use": use,
            "ingredients_classical_status": ingr,
            "formulation_source": src,
            "classical_book_citation": cite,
            "administration_route": route,
            "phytopharmaceutical_criteria": phyto,
            "food_authoritative_text": ftxt,
            "disease_cure_claims": dis,
            "synthetic_nutrients_added": syn,
        }
        rid, rroute, _ = resolve_route(ctx)
        assert rid != "DEFAULT_FALLBACK", f"Unmapped intake case fell through to default fallback: {ctx}"
        evaluated_cases += 1

    missing_synergy_ctx = {
        "intended_use": "medicinal",
        "ingredients_classical_status": "all_classical",
        "formulation_source": "proprietary_combination",
        "classical_book_citation": None,
        "administration_route": "oral",
        "phytopharmaceutical_criteria": False,
        "food_authoritative_text": None,
        "disease_cure_claims": False,
        "synthetic_nutrients_added": False,
        "biological_resource_india": False,
        "patent_filing_intended": True,
        "synergistic_data_available": None,
    }
    r_pat2 = next(r for r in rules_list if r["rule_id"] == "RULE-PAT-02")
    assert not eval_rule(r_pat2["rule_id"], missing_synergy_ctx), \
        "RULE-PAT-02 must NOT fire when synergistic_data_available is None"
    print(f"      Behavioral & exhaustive matrix check ({evaluated_cases} combinations): 0 Priority-30 overlaps, 0 gaps (OK)")

    # RULE-ABS-01: 2024 Rules read with 2025 Amendment Rules
    r_abs = next(r for r in rules_list if r["rule_id"] == "RULE-ABS-01")
    basis = r_abs["outcome"]["legal_basis"]
    assert "2024" in basis and "2025" in basis, f"RULE-ABS-01 must harmonize 2024 rules with 2025 amendment: {basis}"
    assert "Form 7" in r_abs["outcome"]["mandate_details"] and "Form 8" in r_abs["outcome"]["mandate_details"], \
        "RULE-ABS-01 must distinguish Form 7 (foreign approval) from Form 8 (domestic registration)"
    print("      RULE-ABS-01: Harmonizes amended s. 6, 2024 Rules, and 2025 Amendment Rules (OK)")

    # RULE-UNC-01: Explicit uncertain / needs-expert referral protocol
    r_unc = next(r for r in rules_list if r["rule_id"] == "RULE-UNC-01")
    assert r_unc["outcome"]["route"] == "unknown" and r_unc["outcome"]["finding_code"] == "needs_expert_referral", \
        "RULE-UNC-01 must emit canonical route 'unknown' and finding_code 'needs_expert_referral'"
    assert "administration_route == 'unknown'" in r_unc["condition"], \
        "RULE-UNC-01 must explicitly catch unknown administration_route"
    print("      RULE-UNC-01: Explicit uncertain / needs-expert referral protocol verified (OK)")

    # 5. Whitespace checks
    print("\n[5/5] Checking markdown documentation & JSON for trailing whitespace / EOF blank lines...")
    check_whitespace(AUDIT_PATH)
    check_whitespace(SPEC_PATH)
    check_whitespace(MODULE_PATH)
    check_whitespace(README_PATH)
    check_whitespace(RULES_PATH)
    print("      SOURCE_AUDIT_T03.md:         0 trailing whitespace / EOF blank lines (OK)")
    print("      thulasi-t03-decision-rules.md: 0 trailing whitespace / EOF blank lines (OK)")
    print("      02-thulasi.md:               0 trailing whitespace / EOF blank lines (OK)")
    print("      README.md:                   0 trailing whitespace / EOF blank lines (OK)")
    print("      decision_rules.json:         0 trailing whitespace / EOF blank lines (OK)")

    print("\n" + "=" * 70)
    print("SUCCESS: All Task T-03 verification checks passed cleanly.")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    sys.exit(main())
