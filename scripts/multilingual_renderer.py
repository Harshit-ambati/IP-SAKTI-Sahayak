#!/usr/bin/env python3
"""
multilingual_renderer.py
Reference Multilingual Rendering & Hindi Display Engine for IP-SAKTI Sahayak (Task D-03).
Demonstrates:
- Language switching (en <-> hi).
- 100% preservation of evidence IDs, source IDs, locators, and URIs.
- Dual-script statutory notation for key legal entities.
- Safe dynamic translation fallback banner injection for unreviewed provisions.

Author: Deepshika Palepu (Multilingual experience, terminology, and translation quality)
"""

import html
from typing import Dict, Any, List

UNREVIEWED_FALLBACK_BANNER_HI = "इस प्रावधान का अनुवाद समीक्षाधीन है। कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।"
UNREVIEWED_FALLBACK_BANNER_EN = "Translation of this statutory provision is unreviewed; please refer to the original English text and official sources."

def render_claim_html(claim: Dict[str, Any], lang: str) -> str:
    """Renders a claim with citation pills linking to evidence passages."""
    claim_text = html.escape(claim.get("text", ""))
    evidence_ids = claim.get("evidence_ids", [])

    pills = []
    for eid in evidence_ids:
        # Passage IDs are ID_IMMUTABLE: always rendered in exact Latin alphanumeric characters
        pills.append(
            f'<button type="button" class="citation-pill" data-passage-id="{html.escape(eid)}" '
            f'aria-label="View citation {html.escape(eid)}">{html.escape(eid)}</button>'
        )
    pills_html = " ".join(pills)
    return f'<li class="claim-item"><span class="claim-text">{claim_text}</span> <span class="claim-citations">{pills_html}</span></li>'


def render_evidence_passage_html(evidence: Dict[str, Any], lang: str) -> str:
    """Renders an evidence passage drawer/card retaining source anchors and locators unchanged."""
    pid = html.escape(evidence.get("passage_id", ""))
    sid = html.escape(evidence.get("source_id", ""))
    title = html.escape(evidence.get("source_title", ""))
    locator = html.escape(evidence.get("locator", ""))
    url = html.escape(evidence.get("source_url", ""))
    text = html.escape(evidence.get("text", ""))
    jurisdiction = html.escape(evidence.get("jurisdiction", ""))

    rev_status = evidence.get("review_status", "pending")
    if rev_status == "approved":
        status_label = "समीक्षित एवं स्वीकृत (Approved)" if lang == "hi" else "Reviewed & Approved"
    elif rev_status == "pending":
        status_label = "प्रदर्शनात्मक - सक्रियण लंबित (Pending)" if lang == "hi" else "Demonstration Only - Pending Activation"
    elif rev_status == "stale":
        status_label = "संशोधन लंबित / पुराना (Stale)" if lang == "hi" else "Superseded / Amendment Pending"
    else:
        status_label = "कॉर्पस से अस्वीकृत (Rejected)" if lang == "hi" else "Rejected from Corpus"

    # Locators and IDs are NUMBER_IMMUTABLE and ID_IMMUTABLE
    return (
        f'<div class="evidence-card" id="evidence-{pid}" data-passage-id="{pid}" data-source-id="{sid}">\n'
        f'  <div class="evidence-header">\n'
        f'    <span class="evidence-id-badge">{pid}</span>\n'
        f'    <span class="evidence-source-id">{sid}</span>\n'
        f'    <span class="evidence-locator">{locator}</span>\n'
        f'    <span class="evidence-jurisdiction">{jurisdiction}</span>\n'
        f'    <span class="evidence-status-badge status-{rev_status}">{status_label}</span>\n'
        f'  </div>\n'
        f'  <h4 class="evidence-title"><a href="{url}" target="_blank" rel="noopener noreferrer">{title}</a></h4>\n'
        f'  <blockquote class="evidence-excerpt">{text}</blockquote>\n'
        f'</div>'
    )


def render_answer_html(answer: Dict[str, Any]) -> str:
    """Renders complete AnswerResult with dual-script support and safety fallback banners."""
    lang = answer.get("language", "en")
    status = answer.get("status", "answered")
    route = answer.get("route", "unknown")
    jurisdiction = answer.get("jurisdiction", "India")

    out = []
    out.append(f'<article class="answer-container" lang="{lang}" data-route="{route}" data-jurisdiction="{jurisdiction}">')

    # Check for unreviewed translation fallback banner in limitations
    limitations = answer.get("limitations", [])
    has_fallback = any(
        UNREVIEWED_FALLBACK_BANNER_HI in lim or UNREVIEWED_FALLBACK_BANNER_EN in lim
        for lim in limitations
    )

    if has_fallback:
        banner_text = UNREVIEWED_FALLBACK_BANNER_HI if lang == "hi" else UNREVIEWED_FALLBACK_BANNER_EN
        out.append(
            f'  <aside class="safety-fallback-banner" role="alert" aria-live="polite">\n'
            f'    <span class="alert-icon" aria-hidden="true">⚠️</span>\n'
            f'    <strong class="alert-text">{html.escape(banner_text)}</strong>\n'
            f'  </aside>'
        )

    # Check if evidence contains unactivated / pending passages and display demonstration notice
    evidence = answer.get("evidence", [])
    has_pending = any(ep.get("review_status") == "pending" for ep in evidence)
    if has_pending:
        demo_msg = (
            "[प्रदर्शनात्मक नमूना - कॉर्पस सक्रियण लंबित] उद्धृत प्रावधान असक्रिय कॉर्पस अंशों (review_status: pending) से हैं। ये केवल बहुभाषी लेआउट और अनुवाद समतुल्यता परीक्षण हेतु हैं और स्वीकृत उत्तर साक्ष्य नहीं हैं।"
            if lang == "hi"
            else "[DEMONSTRATION FIXTURE - PENDING CORPUS ACTIVATION] The cited provisions below are from unactivated corpus excerpts (review_status: pending). They illustrate multilingual layout and translation parity only and do not constitute approved answer evidence."
        )
        out.append(
            f'  <aside class="demonstration-pending-notice" role="status" aria-live="polite">\n'
            f'    <span class="alert-icon" aria-hidden="true">ℹ️</span>\n'
            f'    <strong class="alert-text">{html.escape(demo_msg)}</strong>\n'
            f'  </aside>'
        )

    # Render assumptions if present
    assumptions = answer.get("assumptions", [])
    if assumptions:
        out.append('  <section class="answer-assumptions">')
        out.append(f'    <h3>{"अनुमान और प्रारंभिक संदर्भ" if lang == "hi" else "Assumptions and Scope"}</h3>')
        out.append('    <ul>')
        for a in assumptions:
            out.append(f'      <li>{html.escape(a)}</li>')
        out.append('    </ul>')
        out.append('  </section>')

    # Render claims
    claims = answer.get("claims", [])
    if claims:
        out.append('  <section class="answer-claims">')
        out.append(f'    <h3>{"साक्ष्य-समर्थित निष्कर्ष" if lang == "hi" else "Evidence-Supported Findings"}</h3>')
        out.append('    <ul class="claims-list">')
        for c in claims:
            out.append("      " + render_claim_html(c, lang))
        out.append('    </ul>')
        out.append('  </section>')

    # Render limitations
    if limitations:
        out.append('  <section class="answer-limitations">')
        out.append(f'    <h3>{"वैधानिक सीमाएं और अस्वीकरण" if lang == "hi" else "Statutory Limitations & Disclaimers"}</h3>')
        out.append('    <ul class="limitations-list">')
        for lim in limitations:
            # Skip repeating the fallback banner if already rendered as top alert
            if lim in {UNREVIEWED_FALLBACK_BANNER_HI, UNREVIEWED_FALLBACK_BANNER_EN}:
                continue
            out.append(f'      <li>{html.escape(lim)}</li>')
        out.append('    </ul>')
        out.append('  </section>')

    # Render evidence passages
    if evidence:
        drawer_title = (
            ("प्रदर्शनात्मक वैधानिक प्रावधान (सक्रियण लंबित)" if lang == "hi" else "Demonstration Statutory Provisions (Pending Activation)")
            if has_pending
            else ("उद्धृत वैधानिक प्रावधान एवं संधियां (Cited Provisions)" if lang == "hi" else "Cited Statutory Provisions & Treaties")
        )
        out.append('  <section class="answer-evidence-sources">')
        out.append(f'    <h3>{drawer_title}</h3>')
        for ep in evidence:
            out.append("    " + render_evidence_passage_html(ep, lang))
        out.append('  </section>')

    out.append('</article>')
    return "\n".join(out)


if __name__ == "__main__":
    import json
    from pathlib import Path
    fixtures_file = Path(__file__).resolve().parent.parent / "data" / "translations" / "paired_answer_fixtures.json"
    with open(fixtures_file, "r", encoding="utf-8") as f:
        fixtures = json.load(f)

    print(f"Loaded {len(fixtures)} fixtures. Rendering Pair 1 (PAIR-001) in Hindi:")
    hi_html = render_answer_html(fixtures[0]["hi"])
    print(hi_html[:500] + "\n...")
    print("\nRendering Pair 4 (PAIR-004 - Unreviewed Fallback) in Hindi:")
    hi_fallback_html = render_answer_html(fixtures[3]["hi"])
    print(hi_fallback_html[:600] + "\n...")
