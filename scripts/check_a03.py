"""
scripts/check_a03.py — A-03 source/referral screens & core UI states verification
"""
import os
import sys

errors = []

# 1. All 5 HTML screens have core UI states and zero blocking alert()
screens = [
    "frontend/screens/home.html",
    "frontend/screens/intake.html",
    "frontend/screens/answer.html",
    "frontend/screens/sources.html",
    "frontend/screens/referral.html",
]
for s in screens:
    c = open(s, encoding="utf-8").read()
    if "alert(" in c:
        errors.append(f"FAIL: {s} uses blocking alert()")
    if 'role="status"' not in c and 'role="alert"' not in c:
        errors.append(f"FAIL: {s} missing ARIA status/alert live region")

# 2. sources.html A-03 deliverables
src_html = open("frontend/screens/sources.html", encoding="utf-8").read()
for token in [
    "topic-filter",
    "source-search",
    "btn-clear-filters",
    "getSourceDetail",
    "loading-state",
    "error-state",
    "empty-state",
]:
    if token not in src_html:
        errors.append(f"FAIL: sources.html missing A-03 token: {token}")

# 3. referral.html A-03 deliverables
ref_html = open("frontend/screens/referral.html", encoding="utf-8").read()
for token in [
    "ref-notes",
    "btn-download-json",
    "btn-download-txt",
    "btn-copy-summary",
    "ref-action-status",
    "loading-state",
    "error-state",
    "empty-state",
    "sessionStorage.removeItem(\"sakti_referral_ctx\")",
]:
    if token not in ref_html:
        errors.append(f"FAIL: referral.html missing A-03 token: {token}")

# 4. source-drawer.js mobile swipe-to-dismiss
sd = open("frontend/js/source-drawer.js", encoding="utf-8").read()
for token in ["touchstart", "touchend", "deltaY"]:
    if token not in sd:
        errors.append(f"FAIL: source-drawer.js missing mobile swipe-to-dismiss ({token})")

# 5. Zero trailing whitespace across all frontend files
for root, _, files in os.walk("frontend"):
    for f in files:
        if f.endswith((".html", ".css", ".js", ".json")):
            path = os.path.join(root, f)
            lines = open(path, encoding="utf-8").read().split("\n")
            tw = [i + 1 for i, l in enumerate(lines) if l != l.rstrip()]
            if tw:
                errors.append(f"FAIL: {path} has trailing whitespace on lines {tw[:5]}")

print(f"A-03 checks run. Errors: {len(errors)}")
for e in errors:
    print(e)
sys.exit(1 if errors else 0)
