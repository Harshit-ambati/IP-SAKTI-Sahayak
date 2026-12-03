#!/usr/bin/env python3
"""
multilingual_renderer.py
Reference Trilingual Rendering Engine for IP-SAKTI Sahayak (Tasks D-03 & D-04).
Supports English ('en'), Hindi ('hi'), and Telugu ('te').
"""

import html
from typing import Dict, Any, Optional

UNREVIEWED_FALLBACK_BANNER_EN = (
    "Translation of this statutory provision is unreviewed; please refer to the original English text and official sources."
)
UNREVIEWED_FALLBACK_BANNER_HI = (
    "इस प्रावधान का अनुवाद समीक्षाधीन है। कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।"
)
UNREVIEWED_FALLBACK_BANNER_TE = (
    "ఈ చట్టపరమైన నిబంధన యొక్క అనువాదం సమీక్షలో ఉంది; దయచేసి మూల ఆంగ్ల పాఠ్యాన్ని మరియు అధికారిక వనరులను చూడండి."
)

FALLBACK_BANNERS = {
    "en": UNREVIEWED_FALLBACK_BANNER_EN,
    "hi": UNREVIEWED_FALLBACK_BANNER_HI,
    "te": UNREVIEWED_FALLBACK_BANNER_TE,
}

LOCALE_UI = {
    "en": {
        "approved": "Reviewed & Approved",
        "pending": "Demonstration Only - Pending Activation",
        "stale": "Superseded / Amendment Pending",
        "rejected": "Rejected from Corpus",
        "demo_notice": "[DEMONSTRATION FIXTURE - PENDING CORPUS ACTIVATION] The cited provisions below are from unactivated corpus excerpts (review_status: pending). They illustrate multilingual layout and translation parity only and do not constitute approved answer evidence.",
        "assumptions": "Assumptions and Scope",
        "claims": "Evidence-Supported Findings",
        "limitations": "Statutory Limitations & Disclaimers",
        "evidence_pending": "Demonstration Statutory Provisions (Pending Activation)",
        "evidence_cited": "Cited Statutory Provisions & Treaties",
        "citation_aria": "View citation",
        "fallback_english_claims_note": "Showing verified original English findings because the translated wording is unreviewed:",
        "suppressed_claim_notice": "Unreviewed translated findings have been suppressed because original English findings are unavailable; please review the cited official provisions below.",
    },
    "hi": {
        "approved": "समीक्षित एवं स्वीकृत (Approved)",
        "pending": "प्रदर्शनात्मक - सक्रियण लंबित (Pending)",
        "stale": "संशोधन लंबित / पुराना (Stale)",
        "rejected": "कॉर्पस से अस्वीकृत (Rejected)",
        "demo_notice": "[प्रदर्शनात्मक नमूना - कॉर्पस सक्रियण लंबित] उद्धृत प्रावधान असक्रिय कॉर्पस अंशों (review_status: pending) से हैं। ये केवल बहुभाषी लेआउट और अनुवाद समतुल्यता परीक्षण हेतु हैं और स्वीकृत उत्तर साक्ष्य नहीं हैं।",
        "assumptions": "अनुमान और प्रारंभिक संदर्भ",
        "claims": "साक्ष्य-समर्थित निष्कर्ष",
        "limitations": "वैधानिक सीमाएं और अस्वीकरण",
        "evidence_pending": "प्रదర్శनात्मक वैधानिक प्रावधान (सक्रियण लंबित)",
        "evidence_cited": "उद्धृत वैधानिक प्रावधान एवं संधियां (Cited Provisions)",
        "citation_aria": "साक्ष्य उद्धरण देखें",
        "fallback_english_claims_note": "अनुवाद समीक्षाधीन होने के कारण मूल अंग्रेज़ी निष्कर्ष दिखाए जा रहे हैं:",
        "suppressed_claim_notice": "समीक्षाधीन अनूदित निष्कर्ष छिपा दिए गए हैं क्योंकि मूल अंग्रेज़ी निष्कर्ष उपलब्ध नहीं हैं; कृपया नीचे उद्धृत आधिकारिक प्रावधान देखें।",
    },
    "te": {
        "approved": "సమీక్షించబడింది & ఆమోదించబడింది (Approved)",
        "pending": "ప్రదర్శన మాత్రమే - యాక్టివేషన్ పెండింగ్ (Pending)",
        "stale": "సవరణ పెండింగ్ / పాతది (Stale)",
        "rejected": "కార్పస్ నుండి తిరస్కరించబడింది (Rejected)",
        "demo_notice": "[ప్రదర్శన నమూనా - కార్పస్ యాక్టివేషన్ పెండింగ్] దిగువ ఉదహరించబడిన నిబంధనలు యాక్టివేట్ కాని కార్పస్ పేరాల (review_status: pending) నుండి తీసుకోబడ్డాయి. ఇవి బహుభాషా లేఅవుట్ మరియు సైటేషన్ సమానత్వాన్ని మాత్రమే చూపుతాయి; ఆమోదిత సమాధాన సాక్ష్యం కాదు.",
        "assumptions": "అంచనాలు & పరిధి",
        "claims": "సాక్ష్యాధార ఫలితాలు",
        "limitations": "చట్టపరమైన పరిమితులు & నిరాకరణలు",
        "evidence_pending": "ప్రదర్శన చట్టపరమైన నిబంధనలు (యాక్టివేషన్ పెండింగ్)",
        "evidence_cited": "ఉదహరించబడిన చట్టపరమైన నిబంధనలు & ఒప్పందాలు (Cited Provisions)",
        "citation_aria": "ఈ ఆధార ఉల్లేఖనాన్ని చూడండి",
        "fallback_english_claims_note": "అనువాదం సమీక్షలో ఉన్నందున మూల ఆంగ్ల ఫలితాలు చూపబడుతున్నాయి:",
        "suppressed_claim_notice": "మూల ఆంగ్ల ఫలితాలు అందుబాటులో లేనందున సమీక్షించని అనువాద వాక్యాలు నిరోధించబడ్డాయి; దయచేసి దిగువ ఉదహరించిన అధికారిక నిబంధనలను చూడండి.",
    },
}


def resolve_lang(lang: str) -> str:
    norm = str(lang or "en").strip().lower()
    if norm == "regional":
        return "te"
    return norm if norm in LOCALE_UI else "en"


def render_claim_html(claim: Dict[str, Any], lang: str) -> str:
    """Renders a claim with keyboard-accessible citation pills linking to evidence passages."""
    eff_lang = resolve_lang(lang)
    t = LOCALE_UI[eff_lang]
    claim_text = html.escape(claim.get("text", ""))
    evidence_ids = claim.get("evidence_ids", [])

    pills = []
    for eid in evidence_ids:
        esc_eid = html.escape(eid)
        pills.append(
            f'<button type="button" class="citation-pill" data-passage-id="{esc_eid}" '
            f'aria-label="{html.escape(t["citation_aria"])} {esc_eid}">{esc_eid}</button>'
        )
    pills_html = " ".join(pills)
    return f'<li class="claim-item"><span class="claim-text">{claim_text}</span> <span class="claim-citations">{pills_html}</span></li>'


def render_evidence_passage_html(evidence: Dict[str, Any], lang: str) -> str:
    """Renders an evidence passage drawer/card retaining source anchors and locators unchanged."""
    eff_lang = resolve_lang(lang)
    t = LOCALE_UI[eff_lang]
    pid = html.escape(evidence.get("passage_id", ""))
    sid = html.escape(evidence.get("source_id", ""))
    title = html.escape(evidence.get("source_title", ""))
    locator = html.escape(evidence.get("locator", ""))
    url = html.escape(evidence.get("source_url", ""))
    text = html.escape(evidence.get("text", ""))
    jurisdiction = html.escape(evidence.get("jurisdiction", ""))

    rev_status = evidence.get("review_status", "pending")
    status_label = t.get(rev_status, t["rejected"])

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
        f'  <blockquote class="evidence-excerpt" lang="en">{text}</blockquote>\n'
        f'</div>'
    )


def render_answer_html(
    answer: Dict[str, Any],
    english_answer: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Renders complete AnswerResult with trilingual support and safety fallback banners.
    When an unreviewed dynamic translation or unsupported language is encountered on
    non-English content, displays original English claims if supplied and suppresses
    the unreviewed claim text otherwise.
    """
    raw_lang = answer.get("language", "en")
    raw_lang_norm = str(raw_lang or "en").strip().lower()
    eff_lang = resolve_lang(raw_lang)
    t = LOCALE_UI[eff_lang]
    route = answer.get("route", "unknown")
    jurisdiction = answer.get("jurisdiction", "India")
    status = answer.get("status", "answered")

    out = [
        f'<article class="answer-container" lang="{eff_lang}" data-route="{route}" '
        f'data-status="{status}" data-jurisdiction="{jurisdiction}">'
    ]

    has_unsupported_lang = raw_lang_norm not in {"en", "hi", "te", "regional"}
    if has_unsupported_lang:
        out.append(
            f'  <aside class="safety-fallback-banner" role="alert" aria-live="polite">\n'
            f'    <span class="alert-icon" aria-hidden="true">⚠️</span>\n'
            f'    <strong class="alert-text">[UNCERTAINTY] No approved reviewer for language \'{html.escape(str(raw_lang))}\'; falling back to English.</strong>\n'
            f'  </aside>'
        )

    limitations = answer.get("limitations", [])
    all_banners = set(FALLBACK_BANNERS.values())
    has_fallback = (
        answer.get("unreviewed_dynamic_translation") is True
        or any(any(b in lim for b in all_banners) for lim in limitations)
    )

    if has_fallback:
        banner_text = FALLBACK_BANNERS[eff_lang]
        out.append(
            f'  <aside class="safety-fallback-banner" role="alert" aria-live="polite">\n'
            f'    <span class="alert-icon" aria-hidden="true">⚠️</span>\n'
            f'    <strong class="alert-text">{html.escape(banner_text)}</strong>\n'
            f'  </aside>'
        )

    evidence = answer.get("evidence", [])
    has_pending = any(ep.get("review_status") == "pending" for ep in evidence)
    if has_pending:
        out.append(
            f'  <aside class="demonstration-pending-notice" role="status" aria-live="polite">\n'
            f'    <span class="alert-icon" aria-hidden="true">ℹ️</span>\n'
            f'    <strong class="alert-text">{html.escape(t["demo_notice"])}</strong>\n'
            f'  </aside>'
        )

    assumptions = answer.get("assumptions", [])
    if assumptions:
        out.append('  <section class="answer-assumptions">')
        out.append(f'    <h3>{t["assumptions"]}</h3>')
        out.append('    <ul>')
        for a in assumptions:
            out.append(f'      <li>{html.escape(a)}</li>')
        out.append('    </ul>')
        out.append('  </section>')

    claims = answer.get("claims", [])
    suppress_unreviewed_claims = raw_lang_norm != "en" and (has_fallback or has_unsupported_lang)
    fallback_en = english_answer if isinstance(english_answer, dict) else answer.get("english_fallback")
    has_valid_english_claims = (
        isinstance(fallback_en, dict)
        and str(fallback_en.get("language", "")).strip().lower() == "en"
        and bool(fallback_en.get("claims"))
    )

    if suppress_unreviewed_claims:
        out.append('  <section class="answer-claims" data-fallback-mode="'
                   + ("english" if has_valid_english_claims else "suppressed") + '">')
        out.append(f'    <h3>{t["claims"]}</h3>')
        if has_valid_english_claims:
            out.append(f'    <p class="fallback-source-note">{html.escape(t["fallback_english_claims_note"])}</p>')
            out.append('    <ul class="claims-list" lang="en">')
            for c in fallback_en.get("claims", []):
                out.append("      " + render_claim_html(c, "en"))
            out.append('    </ul>')
        else:
            out.append(f'    <p class="suppressed-claims-notice" role="status">{html.escape(t["suppressed_claim_notice"])}</p>')
        out.append('  </section>')
    elif claims:
        out.append('  <section class="answer-claims">')
        out.append(f'    <h3>{t["claims"]}</h3>')
        out.append('    <ul class="claims-list">')
        for c in claims:
            out.append("      " + render_claim_html(c, eff_lang))
        out.append('    </ul>')
        out.append('  </section>')

    if limitations:
        out.append('  <section class="answer-limitations">')
        out.append(f'    <h3>{t["limitations"]}</h3>')
        out.append('    <ul class="limitations-list">')
        for lim in limitations:
            if lim in all_banners:
                continue
            out.append(f'      <li>{html.escape(lim)}</li>')
        out.append('    </ul>')
        out.append('  </section>')

    if evidence:
        drawer_title = t["evidence_pending"] if has_pending else t["evidence_cited"]
        out.append('  <section class="answer-evidence-sources">')
        out.append(f'    <h3>{drawer_title}</h3>')
        for ep in evidence:
            out.append("    " + render_evidence_passage_html(ep, eff_lang))
        out.append('  </section>')

    out.append('</article>')
    return "\n".join(out)


if __name__ == "__main__":
    import json
    from pathlib import Path

    fixtures_file = Path(__file__).resolve().parent.parent / "data" / "translations" / "paired_answer_fixtures.json"
    with open(fixtures_file, "r", encoding="utf-8") as f:
        fixtures = json.load(f)

    print(f"Loaded {len(fixtures)} fixtures. Rendering Pair 1 (PAIR-001) in Telugu (te):")
    te_html = render_answer_html(fixtures[0]["te"])
    print(te_html[:500] + "\n...")
    print("\nRendering Pair 4 (PAIR-004 - Unreviewed Fallback, Suppressed Claim) in Telugu (te):")
    te_suppressed_html = render_answer_html(fixtures[3]["te"])
    print(te_suppressed_html[:650] + "\n...")
    print("\nRendering Pair 4 (PAIR-004 - Unreviewed Fallback with English Source) in Telugu (te):")
    te_english_fb_html = render_answer_html(fixtures[3]["te"], english_answer=fixtures[3]["en"])
    print(te_english_fb_html[:650] + "\n...")
