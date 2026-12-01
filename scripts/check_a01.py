"""
scripts/check_a01.py — A-01 interface checks (rev1)

Checks added for Suresh PR #16 review fixes:
  - API paths use /api/v1 prefix
  - Referral uses POST exportReferral (not GET getReferralUrl)
  - No lowercase "india" jurisdiction in JS or mocks (must be "India")
  - Route enum uses "ayurveda_aahara" not "aahara"
  - SourceListResponse shape { total, items } in mock
  - evidence_status is top-level (not per-claim support_status) in mock
  - No trailing whitespace in CSS
  - tabindex="-1" on scope-heading in home.html
  - id="desc-hint" present in intake.html
"""
import os
import re
import sys
import json

errors = []
warnings = []

# --- 1. HTML files: synthetic banner + SYNTHETIC label + disclaimer --------
html_files = []
for root, _, files in os.walk("frontend"):
    for f in files:
        if f.endswith(".html"):
            html_files.append(os.path.join(root, f))

print("HTML files found:", html_files)

for hf in html_files:
    content = open(hf, encoding="utf-8").read()
    if "synthetic-banner" not in content:
        errors.append("FAIL: {} missing synthetic-banner".format(hf))
    if "SYNTHETIC" not in content:
        errors.append("FAIL: {} missing SYNTHETIC label".format(hf))
    if "legal advice" not in content.lower():
        errors.append("FAIL: {} missing disclaimer text".format(hf))

# --- 2. No hardcoded secrets in JS ----------------------------------------
for root, _, files in os.walk("frontend/js"):
    for f in files:
        path = os.path.join(root, f)
        content = open(path, encoding="utf-8", errors="ignore").read()
        m = re.search(r'(password|secret|api_key|token)\s*=\s*["\'][^"\']{4,}', content, re.IGNORECASE)
        if m:
            errors.append("FAIL: {} may contain a hardcoded secret near: {}".format(path, m.group(0)[:40]))

# --- 3. MOCK_MODE = true declared in api.js --------------------------------
api_js = open("frontend/js/api.js", encoding="utf-8").read()
if not re.search(r"^\s*const MOCK_MODE\s*=\s*true", api_js, re.MULTILINE):
    errors.append("FAIL: api.js MOCK_MODE is not true")
if re.search(r"^\s*const MOCK_MODE\s*=\s*false", api_js, re.MULTILINE):
    errors.append("FAIL: api.js has MOCK_MODE = false (should be true in A-01)")

# --- 4. API paths use /api/v1 prefix & International mock routing ---------
for path_check in ["/api/v1/classify", "/api/v1/answer", "/api/v1/sources", "/api/v1/referral/export"]:
    if path_check not in api_js:
        errors.append("FAIL: api.js missing path {}".format(path_check))
if "answer-international.json" not in api_js:
    errors.append("FAIL: api.js missing answer-international.json routing for International jurisdiction")
if "http://127.0.0.1:8000" not in api_js:
    errors.append("FAIL: api.js API_BASE_URL should match backend/README.md http://127.0.0.1:8000")

# --- 5. No GET getReferralUrl (old pattern) — must use POST exportReferral -
if "getReferralUrl" in api_js:
    errors.append("FAIL: api.js still exports old getReferralUrl (should be exportReferral POST)")
if "exportReferral" not in api_js:
    errors.append("FAIL: api.js missing exportReferral function")

# --- 6. No lowercase "india" in live code (jurisdiction values) -----------
# Exclude comment lines (// or <!-- ...) and doc-comment lines (/** or *)
def has_live_lowercase_india(filepath, content):
    """Find lines with literal lowercase 'india' (not 'India') in non-comment code."""
    # Strip HTML block comments <!-- ... --> and JS block comments /* ... */
    stripped_content = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)
    stripped_content = re.sub(r"/\*.*?\*/", "", stripped_content, flags=re.DOTALL)
    hits = []
    for i, line in enumerate(stripped_content.split("\n")):
        stripped = line.strip()
        # Skip pure single-line comment lines
        if stripped.startswith("//") or stripped.startswith("*") or stripped.startswith("#"):
            continue
        code_part = re.split(r"//", line)[0]
        # Only flag exact lowercase "india" (not "India")
        if '"india"' in code_part or "'india'" in code_part:
            hits.append((i+1, line.rstrip()))
    return hits
for hf in html_files:
    content = open(hf, encoding="utf-8").read()
    hits = has_live_lowercase_india(hf, content)
    for lineno, line in hits:
        errors.append('FAIL: {} line {} contains lowercase "india" jurisdiction value: {}'.format(hf, lineno, repr(line[:80])))

for root, _, files in os.walk("frontend/js"):
    for f in files:
        path = os.path.join(root, f)
        content = open(path, encoding="utf-8", errors="ignore").read()
        hits = has_live_lowercase_india(path, content)
        for lineno, line in hits:
            errors.append('FAIL: {} line {} contains lowercase "india" jurisdiction value: {}'.format(path, lineno, repr(line[:80])))

# --- 7. Route enum uses "ayurveda_aahara" not "aahara" in HTML/JS ---------
for hf in html_files:
    content = open(hf, encoding="utf-8").read()
    # Catch standalone "aahara" key that is NOT preceded by "ayurveda_"
    if re.search(r'["\']aahara["\']', content) and "ayurveda_aahara" not in content:
        errors.append("FAIL: {} uses 'aahara' route key but not 'ayurveda_aahara'".format(hf))

# --- 8. Mock JSON files: schema alignment ----------------------------------
# source-list.json: { total, items } not { sources }
src_list = json.load(open("frontend/mocks/source-list.json", encoding="utf-8"))
if "sources" in src_list:
    errors.append("FAIL: source-list.json uses old 'sources' key — should be { total, items }")
if "total" not in src_list or "items" not in src_list:
    errors.append("FAIL: source-list.json missing 'total' or 'items' (SourceListResponse shape)")

# answer.json: evidence_status top-level, no support_status
ans = json.load(open("frontend/mocks/answer.json", encoding="utf-8"))
if "evidence_status" not in ans:
    errors.append("FAIL: answer.json missing top-level 'evidence_status' (AnswerResult schema)")
if any("support_status" in str(c) for c in ans.get("claims", [])):
    errors.append("FAIL: answer.json has per-claim 'support_status' — should be top-level 'evidence_status'")

# classify.json: uses missing_facts not clarifying_questions
cls = json.load(open("frontend/mocks/classify.json", encoding="utf-8"))
if "clarifying_questions" in cls:
    errors.append("FAIL: classify.json uses 'clarifying_questions' — should be 'missing_facts' (ClassificationResult)")
if "missing_facts" not in cls:
    errors.append("FAIL: classify.json missing 'missing_facts' (ClassificationResult)")
if "provisional_route" not in cls:
    errors.append("FAIL: classify.json missing 'provisional_route' (ClassificationResult)")

# classify.json: jurisdiction values must be "India" or "International" if present
for mock_file in ["frontend/mocks/classify.json", "frontend/mocks/answer.json",
                   "frontend/mocks/source-list.json", "frontend/mocks/source-detail.json"]:
    content = open(mock_file, encoding="utf-8").read()
    if re.search(r'["\']india["\']', content):
        errors.append('FAIL: {} contains lowercase "india" jurisdiction'.format(mock_file))

# --- 9. No trailing whitespace in CSS -------------------------------------
css_content = open("frontend/css/sakti.css", encoding="utf-8").read()
tw_lines = [(i+1, repr(l)) for i, l in enumerate(css_content.split("\n")) if l != l.rstrip()]
if tw_lines:
    errors.append("FAIL: sakti.css has trailing whitespace on lines: {}".format(tw_lines))

# --- 10. tabindex="-1" on scope-heading & no stale dependency text in home.html
home_content = open("frontend/screens/home.html", encoding="utf-8").read()
if 'id="scope-heading"' in home_content and 'tabindex="-1"' not in home_content:
    errors.append('FAIL: home.html scope-heading missing tabindex="-1"')
if "not yet delivered" in home_content or "pending Deepshika D-01" in home_content:
    errors.append("FAIL: home.html still contains stale D-01/Su-01 not-delivered text")

# --- 11. id="desc-hint", validate.js, explicit facts, & cleanup in intake.html
intake_content = open("frontend/screens/intake.html", encoding="utf-8").read()
if 'id="desc-hint"' not in intake_content:
    errors.append('FAIL: intake.html missing id="desc-hint" (aria-describedby reference)')
if '../js/validate.js' not in intake_content:
    errors.append('FAIL: intake.html should import validateIntakeForm from ../js/validate.js')
if 'value="unspecified"' not in intake_content:
    errors.append('FAIL: intake.html intended_use missing unspecified option')
for fact_field in [
    "external_application_only",
    "claims_disease_treatment",
    "claims_disease_cure",
    "has_novel_ingredient",
    "standardized_fraction",
    "is_proprietary_branded",
]:
    if 'name="{}"'.format(fact_field) not in intake_content:
        errors.append("FAIL: intake.html missing explicit form control for {}".format(fact_field))
    if re.search(r"{}\s*:\s*false".format(fact_field), intake_content):
        errors.append("FAIL: intake.html hardcodes {}: false".format(fact_field))
if re.search(r'external_application_only\s*:.*===\s*["\']cosmetic["\']', intake_content):
    errors.append('FAIL: intake.html infers external_application_only from intended_use === "cosmetic"')
if 'screen-classify-result' not in intake_content or 'unknown_ambiguous' not in intake_content:
    errors.append("FAIL: intake.html missing missing/ambiguous classification result handling")
if 'sessionStorage.removeItem("sakti_answer_ctx")' not in intake_content:
    errors.append("FAIL: intake.html missing sessionStorage.removeItem cleanup")
if "getUnresolvedClassificationFacts" not in intake_content or "gateLiveProceed" not in intake_content:
    errors.append("FAIL: intake.html missing live classification gate for unresolved facts")

# --- 11b. answer.html: no duplicate id, no fallback query POST, sessionStorage cleanup
answer_content = open("frontend/screens/answer.html", encoding="utf-8").read()
if answer_content.count('id="abstain-heading"') > 1:
    errors.append('FAIL: answer.html has duplicate id="abstain-heading"')
if "No query forwarded" in answer_content:
    errors.append("FAIL: answer.html still contains synthetic fallback query string")
if 'sessionStorage.removeItem("sakti_answer_ctx")' not in answer_content:
    errors.append('FAIL: answer.html must clear sessionStorage("sakti_answer_ctx") immediately after read')
if "finally" not in answer_content or "pagehide" not in answer_content:
    errors.append("FAIL: answer.html missing finally/pagehide cleanup for sakti_answer_ctx")

# --- 12. All mock files present & no invented legal provisions -------------
mock_files = [
    "frontend/mocks/classify.json",
    "frontend/mocks/answer.json",
    "frontend/mocks/answer-international.json",
    "frontend/mocks/source-list.json",
    "frontend/mocks/source-detail.json",
]
invented_patterns = ["Schedule E(1)", "Drugs and Cosmetics Act", "Patents Act", "FSSAI", "Section 3("]
for mock_file in mock_files:
    if not os.path.exists(mock_file):
        errors.append("FAIL: missing mock file {}".format(mock_file))
    else:
        mc = open(mock_file, encoding="utf-8").read()
        for pat in invented_patterns:
            if pat in mc:
                errors.append("FAIL: {} contains real/invented legal provision text: {}".format(mock_file, pat))

if os.path.exists("frontend/mocks/answer-international.json"):
    ans_int = json.load(open("frontend/mocks/answer-international.json", encoding="utf-8"))
    if ans_int.get("jurisdiction") != "International":
        errors.append("FAIL: answer-international.json jurisdiction must be 'International'")

# --- 13. Dependency log exists --------------------------------------------
if not os.path.exists("docs/a-01-dependency-log.md"):
    errors.append("FAIL: docs/a-01-dependency-log.md missing")

# --- Report ---------------------------------------------------------------
print("Checks run. Errors: {}, Warnings: {}".format(len(errors), len(warnings)))
for w in warnings:
    print(w)
if errors:
    for e in errors:
        print(e)
    sys.exit(1)
else:
    print("All A-01 interface checks passed.")
