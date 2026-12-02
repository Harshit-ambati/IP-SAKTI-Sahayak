"""
scripts/check_a02.py — A-02 six screen/component groups interface checks
"""
import json
import os
import re
import sys

errors = []

# 1. All 5 HTML screens exist and have nav + synthetic banner + i18n
screens = [
    "frontend/screens/home.html",
    "frontend/screens/intake.html",
    "frontend/screens/answer.html",
    "frontend/screens/sources.html",
    "frontend/screens/referral.html",
]
for s in screens:
    if not os.path.exists(s):
        errors.append(f"FAIL: missing screen {s}")
        continue
    c = open(s, encoding="utf-8").read()
    if "site-nav" not in c:
        errors.append(f"FAIL: {s} missing .site-nav navigation bar")
    if "synthetic-banner" not in c:
        errors.append(f"FAIL: {s} missing synthetic-banner")
    if 'value="hi"' not in c or 'value="hi" disabled' in c:
        errors.append(f"FAIL: {s} Hindi option must be enabled for A-02")

# 2. All A-02 JS modules exist
for js in ["frontend/js/i18n.js", "frontend/js/source-drawer.js", "frontend/js/multilingual.js"]:
    if not os.path.exists(js):
        errors.append(f"FAIL: missing JS module {js}")

# 3. Source drawer accessibility, focus trap, no fake corpus_version, & live gate
sd = open("frontend/js/source-drawer.js", encoding="utf-8").read()
for token in [
    'role="dialog"',
    'aria-modal="true"',
    "Escape",
    "Tab",
    "shiftKey",
    "inert",
    "openSourceDrawer",
    "openUnavailableSourceDrawer",
    "isApprovedPublicEvidence",
    "closeSourceDrawer",
]:
    if token not in sd:
        errors.append(f"FAIL: source-drawer.js missing {token}")
if 'corpus_version || "v0.1' in sd:
    errors.append("FAIL: source-drawer.js fabricates fallback corpus_version")
if "alert(" in sd:
    errors.append("FAIL: source-drawer.js uses blocking alert() instead of inline status")

i18n_js = open("frontend/js/i18n.js", encoding="utf-8").read()
if "alert(" in i18n_js:
    errors.append("FAIL: i18n.js uses blocking alert() instead of inline status")
if "_langChangeSeq" not in i18n_js or "applyLanguageChange" not in i18n_js:
    errors.append("FAIL: i18n.js missing _langChangeSeq / applyLanguageChange race guard")

# 3b. api.js getPassageDetail & repo-root server command
api_js = open("frontend/js/api.js", encoding="utf-8").read()
if "export async function getPassageDetail" not in api_js:
    errors.append("FAIL: api.js missing exported getPassageDetail()")
if "--directory frontend" in api_js:
    errors.append("FAIL: api.js still instructs --directory frontend (breaks ../../data/translations/)")

# 3c. answer.html race guard, exact passage lookup, jurisdiction check, no MOCK-SRC fallback
ans_html = open("frontend/screens/answer.html", encoding="utf-8").read()
for token in ["_answerRequestSeq", "getPassageDetail", "matchesAnswerJurisdiction", "openUnavailableSourceDrawer"]:
    if token not in ans_html:
        errors.append(f"FAIL: answer.html missing {token}")
if '"MOCK-SRC"' in ans_html:
    errors.append("FAIL: answer.html still fabricates MOCK-SRC on citation miss")

# 3d. sources.html live gate & dynamic status badge
src_html = open("frontend/screens/sources.html", encoding="utf-8").read()
if "isApprovedPublicEvidence" not in src_html:
    errors.append("FAIL: sources.html missing isApprovedPublicEvidence live gate")
if 'class="support-badge partial"' in src_html:
    errors.append("FAIL: sources.html still hardcodes support-badge partial")

# 4. Referral screen short-lived sessionStorage cleanup
ref = open("frontend/screens/referral.html", encoding="utf-8").read()
if 'sessionStorage.removeItem("sakti_referral_ctx")' not in ref or "finally" not in ref:
    errors.append("FAIL: referral.html must clear sakti_referral_ctx immediately in finally")

# 5. All 8 mock JSON files valid & EN/HI citation parity
mock_files = [
    "frontend/mocks/classify.json",
    "frontend/mocks/answer.json",
    "frontend/mocks/answer-hi.json",
    "frontend/mocks/answer-international.json",
    "frontend/mocks/answer-international-hi.json",
    "frontend/mocks/source-list.json",
    "frontend/mocks/source-detail.json",
    "frontend/mocks/passages.json",
]
invented = ["Schedule E(1)", "Drugs and Cosmetics Act", "Patents Act", "FSSAI", "Section 3("]
for mf in mock_files:
    if not os.path.exists(mf):
        errors.append(f"FAIL: missing mock {mf}")
        continue
    raw = open(mf, encoding="utf-8").read()
    for pat in invented:
        if pat in raw:
            errors.append(f"FAIL: {mf} contains real/invented legal provision: {pat}")
    json.loads(raw)

# Citation-ID parity between EN and HI mocks
en_in = json.load(open("frontend/mocks/answer.json", encoding="utf-8"))
hi_in = json.load(open("frontend/mocks/answer-hi.json", encoding="utf-8"))
if en_in["claims"][0]["evidence_ids"] != hi_in["claims"][0]["evidence_ids"]:
    errors.append("FAIL: India EN/HI mock citation parity mismatch")

en_int = json.load(open("frontend/mocks/answer-international.json", encoding="utf-8"))
hi_int = json.load(open("frontend/mocks/answer-international-hi.json", encoding="utf-8"))
if en_int["claims"][0]["evidence_ids"] != hi_int["claims"][0]["evidence_ids"]:
    errors.append("FAIL: International EN/HI mock citation parity mismatch")

# 6. Required CSS classes & no trailing whitespace in CSS
css = open("frontend/css/sakti.css", encoding="utf-8").read()
for cls in [".evidence-status-badge", ".status-pending", ".status-approved", ".status-stale", ".status-rejected", ".evidence-title", ".evidence-excerpt"]:
    if cls not in css:
        errors.append(f"FAIL: sakti.css missing {cls}")
tw = [i + 1 for i, l in enumerate(css.split("\n")) if l != l.rstrip()]
if tw:
    errors.append(f"FAIL: sakti.css has trailing whitespace on lines {tw}")

print(f"A-02 checks run. Errors: {len(errors)}")
for e in errors:
    print(e)
sys.exit(1 if errors else 0)
