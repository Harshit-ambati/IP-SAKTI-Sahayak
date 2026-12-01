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

# 3. Source drawer accessibility & gate checks
sd = open("frontend/js/source-drawer.js", encoding="utf-8").read()
for token in ['role="dialog"', 'aria-modal="true"', "Escape", "openSourceDrawer", "closeSourceDrawer"]:
    if token not in sd:
        errors.append(f"FAIL: source-drawer.js missing {token}")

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

# 6. No trailing whitespace in CSS
css = open("frontend/css/sakti.css", encoding="utf-8").read()
tw = [i + 1 for i, l in enumerate(css.split("\n")) if l != l.rstrip()]
if tw:
    errors.append(f"FAIL: sakti.css has trailing whitespace on lines {tw}")

print(f"A-02 checks run. Errors: {len(errors)}")
for e in errors:
    print(e)
sys.exit(1 if errors else 0)
