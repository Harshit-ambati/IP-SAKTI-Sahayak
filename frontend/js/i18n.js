/**
 * i18n.js — Trilingual UI String Loader & Language Switcher (A-02 / D-04)
 *
 * Loads Deepshika's D-02/D-04 dictionaries:
 *   - data/translations/ui_strings_en.json
 *   - data/translations/ui_strings_hi.json
 *   - data/translations/ui_strings_te.json
 *
 * Language selection travels strictly via URL query parameter (?lang=en|hi|te) and
 * synchronized navigation links — without retained browser storage.
 * Never stores personal formulation or query data.
 */

import { withPreservedMode, syncModeLinks } from "./api.js";
import { getLanguageFromUrl, normalizeLanguage, withLanguageParam } from "./state.js";
import { getStrings } from "./strings.js";

const _cache = {};
let _langChangeSeq = 0;

const FALLBACK_DICTIONARIES = {
  en: {
    brand: { title: "IP-SAKTI Sahayak", subtitle: "IP & regulatory information for Ayurveda" },
    nav: {
      home: "Home",
      intake: "Formulation Intake",
      answer: "Cited Guidance",
      sources: "Knowledge Sources",
      referral: "Referral Dossier",
      language_selector_label: "Select Interface Language",
    },
    disclaimer: {
      banner: "Informational guidance only. Not legal advice or regulatory certification.",
      footer_full:
        "IP-SAKTI Sahayak provides information, not legal advice. Consult a qualified professional for specific decisions.",
    },
    referral: {
      title: "Professional Referral Dossier",
      subtitle:
        "Structured dossier prepared for consultation with an AYUSH regulatory consultant, registered patent agent, or legal counsel.",
      download_btn: "Download Referral Packet (JSON)",
      unresolved_issues_title: "Unresolved Factual & Regulatory Points",
      suggested_practitioners_title: "Official Facilitation & Regulatory Contact Points",
      practitioners_list: {
        ip_facilitator: "IP India Patent Facilitation Center & TIFAC",
        ayush_licensing: "State Licensing Authority (SLA) for AYUSH Drugs",
        nba_helpdesk: "National Biodiversity Authority (NBA) Helpdesk for ABS Form 7/8",
        fssai_licensing: "FSSAI Central / State Licensing Authority (Ayurveda Aahara Division)",
        tkdl_portal: "CSIR-TKDL (Traditional Knowledge Digital Library) Public Information Portal",
      },
      disclaimer:
        "The referral packet summarizes user declarations and system findings. It is not an application for registration or official communication.",
    },
    accessibility: {
      skip_to_content: "Skip to main content",
    },
  },
  hi: {
    brand: { title: "IP-SAKTI Sahayak (आईपी-शक्ति सहायक)", subtitle: "आयुर्वेद में बौद्धिक संपदा और विनियामक जानकारी" },
    nav: {
      home: "होम (Home)",
      intake: "फॉर्मूलेशन प्रविष्टि (Intake)",
      answer: "उद्धृत मार्गदर्शन (Cited Guidance)",
      sources: "ज्ञान स्रोत (Knowledge Sources)",
      referral: "परामर्श पैकेट (Referral Dossier)",
      language_selector_label: "इंटरफ़ेस भाषा चुनें",
    },
    disclaimer: {
      banner: "केवल सूचनात्मक मार्गदर्शन। कानूनी सलाह या विनियामक अनुमोदन नहीं।",
      footer_full:
        "आईपी-शक्ति सहायक (IP-SAKTI Sahayak) सार्वजनिक विनियामक ग्रंथों पर आधारित सूचनात्मक मार्गदर्शन प्रदान करता है। यह कानूनी सलाह या विनियामक स्वीकृति नहीं है।",
    },
    referral: {
      title: "मानव विशेषज्ञ परामर्श पैकेट (Referral Dossier)",
      subtitle:
        "आयुष (AYUSH) विनियामक सलाहकार, पंजीकृत पेटेंट एजेंट, या कानूनी वकील के साथ परामर्श के लिए तैयार किया गया संरचित डोजियर।",
      download_btn: "परामर्श पैकेट डाउनलोड करें (JSON)",
      unresolved_issues_title: "अनसुलझे तथ्यात्मक एवं विनियामक मुद्दे (Unresolved Issues)",
      suggested_practitioners_title: "आधिकारिक सुविधा केंद्र और विनियामक संपर्क बिंदु",
      practitioners_list: {
        ip_facilitator: "आईपी इंडिया पेटेंट सुविधा केंद्र और TIFAC",
        ayush_licensing: "आयुष (AYUSH) दवाओं के लिए राज्य लाइसेंसिंग प्राधिकरण (SLA)",
        nba_helpdesk: "एबीएस फॉर्म 7/8 (ABS Form 7/8) के लिए राष्ट्रीय जैव विविधता प्राधिकरण (NBA) हेल्पडेस्क",
        fssai_licensing: "FSSAI केंद्रीय / राज्य लाइसेंसिंग प्राधिकरण (आयुर्वेद आहार प्रभाग - Ayurveda Aahara Division)",
        tkdl_portal: "CSIR-TKDL (पारंपरिक ज्ञान डिजिटल पुस्तकालय) सार्वजनिक सूचना पोर्टल",
      },
      disclaimer:
        "परामर्श पैकेट उपयोगकर्ता घोषणाओं और सिस्टम निष्कर्षों का सारांश प्रस्तुत करता है। यह पंजीकरण के लिए आवेदन या आधिकारिक पत्राचार नहीं है।",
    },
    accessibility: {
      skip_to_content: "मुख्य सामग्री पर जाएं",
    },
  },
  te: {
    brand: { title: "IP-SAKTI Sahayak (ఐపీ-శక్తి సహాయక్)", subtitle: "ఆయుర్వేదంలో మేధో సంపత్తి (IP) మరియు నియంత్రణ సమాచారం" },
    nav: {
      home: "హోమ్ (Home)",
      intake: "సమ్మేళన నమోదు (Intake)",
      answer: "ఆధార-సహిత మార్గదర్శనం (Cited Guidance)",
      sources: "అధికారిక వనరులు (Knowledge Sources)",
      referral: "నిపుణుల సంప్రదింపు నివేదిక (Referral Dossier)",
      language_selector_label: "ఇంటర్‌ఫేస్ భాషను ఎంచుకోండి",
    },
    disclaimer: {
      banner: "సమాచార మార్గదర్శనం మాత్రమే. ఇది చట్టపరమైన సలహా లేదా నియంత్రణ ఆమోదం కాదు.",
      footer_full:
        "IP-SAKTI Sahayak (ఐపీ-శక్తి సహాయక్) బహిరంగ చట్టపరమైన గ్రంథాల ఆధారంగా సమాచార మార్గదర్శనాన్ని అందిస్తుంది. ఇది చట్టపరమైన సలహా లేదా నియంత్రణ ఆమోదం కాదు.",
    },
    referral: {
      title: "నిపుణుల సంప్రదింపు నివేదిక (Referral Dossier)",
      subtitle:
        "AYUSH నియంత్రణ సలహాదారు, నమోదిత పేటెంట్ ఏజెంట్ లేదా న్యాయవాదితో సంప్రదించడానికి సిద్ధం చేసిన నిర్మాణాత్మక నివేదిక.",
      download_btn: "సంప్రదింపు నివేదిక డౌన్‌లోడ్ చేయండి (JSON)",
      unresolved_issues_title: "పరిష్కారం కాని వాస్తవ & నియంత్రణ అంశాలు",
      suggested_practitioners_title: "అధికారిక సహాయక కేంద్రాలు మరియు నియంత్రణ సంప్రదింపు వివరాలు",
      practitioners_list: {
        ip_facilitator: "IP ఇండియా పేటెంట్ ఫెసిలిటేషన్ సెంటర్ & TIFAC",
        ayush_licensing: "AYUSH ఔషధాల కోసం రాష్ట్ర లైసెన్సింగ్ అథారిటీ (SLA)",
        nba_helpdesk: "ABS Form 7/8 కోసం జాతీయ జీవవైవిధ్య ప్రాధికార సంస్థ (NBA) హెల్ప్‌డెస్క్",
        fssai_licensing: "FSSAI కేంద్ర / రాష్ట్ర లైసెన్సింగ్ అథారిటీ (Ayurveda Aahara విభాగం)",
        tkdl_portal: "CSIR-TKDL (సాంప్రదాయ విజ్ఞాన డిజిటల్ లైబ్రరీ) పబ్లిక్ సమాచార పోర్టల్",
      },
      disclaimer:
        "సంప్రదింపు నివేదిక వినియోగదారు ప్రకటనలు మరియు వ్యవస్థ ఫలితాలను సంగ్రహిస్తుంది. ఇది నమోదు దరఖాస్తు లేదా అధికారిక ఆమోదం కాదు.",
    },
    accessibility: {
      skip_to_content: "ప్రధాన విషయానికి వెళ్ళండి",
    },
  },
};

export function hasUrlLanguageParam() {
  try {
    return new URLSearchParams(window.location.search).has("lang");
  } catch (_) {
    return false;
  }
}

export function getSavedLanguage() {
  return getLanguageFromUrl();
}

export function syncLanguageLinks(lang) {
  const code = normalizeLanguage(lang);
  document.querySelectorAll?.('.site-nav a[href], a[data-preserve-lang="true"][href]')?.forEach((a) => {
    const rawHref = a.getAttribute("href") || a.href;
    if (!rawHref || rawHref.startsWith("#") || /^[a-z]+:/i.test(rawHref)) return;
    const base = rawHref.split("?")[0];
    const nextHref = withPreservedMode(withLanguageParam(base, code));
    a.href = nextHref;
    a.setAttribute?.("href", nextHref);
  });
  try {
    const u = new URL(window.location.href);
    if (u.searchParams.get("lang") !== code) {
      u.searchParams.set("lang", code);
      window.history?.replaceState?.({}, "", u.toString());
    }
  } catch (_) {}
}

export function saveLanguage(lang) {
  const normalized = normalizeLanguage(lang);
  if (document?.documentElement) {
    document.documentElement.lang = normalized;
  }
  syncLanguageLinks(normalized);
  return normalized;
}

export async function loadStrings(lang = getSavedLanguage()) {
  const code = normalizeLanguage(lang);
  if (_cache[code]) return _cache[code];

  const candidates = [
    `../../data/translations/ui_strings_${code}.json`,
    `/data/translations/ui_strings_${code}.json`,
  ];
  for (const path of candidates) {
    try {
      const resp = await fetch(path);
      if (resp && resp.ok) {
        const data = await resp.json();
        _cache[code] = data;
        return data;
      }
    } catch (_) {
      /* try next candidate or fallback */
    }
  }

  return FALLBACK_DICTIONARIES[code] || FALLBACK_DICTIONARIES.en;
}

/**
 * Resolve a dot-separated key path (e.g. "nav.home") from a loaded string dictionary.
 */
export function t(dict, keyPath, fallback = "") {
  return keyPath.split(".").reduce((obj, k) => (obj && obj[k] !== undefined ? obj[k] : undefined), dict) ?? fallback;
}

/**
 * Apply [data-i18n] attributes across the document and update nav/header/URL links.
 */
export function applyI18n(dict, lang) {
  const code = normalizeLanguage(lang);
  if (document?.documentElement) {
    document.documentElement.lang = code;
  }
  const selectEl = document.getElementById?.("lang-select");
  if (selectEl && selectEl.value !== code) {
    selectEl.value = code;
  }
  document.querySelectorAll?.("[data-i18n]")?.forEach((el) => {
    const key = el.getAttribute("data-i18n");
    const val = t(dict, key);
    if (typeof val === "string") el.textContent = val;
  });
  document.querySelectorAll?.("[data-i18n-placeholder]")?.forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    const val = t(dict, key);
    if (typeof val === "string") el.setAttribute("placeholder", val);
  });
  const noticeEl = document.getElementById?.("regional-review-notice");
  const noticeTextEl = document.getElementById?.("regional-review-notice-text");
  if (noticeEl && noticeTextEl) {
    const reviewNotice = getStrings(code).regional_review_notice;
    if (reviewNotice) {
      noticeTextEl.textContent = reviewNotice;
      noticeEl.hidden = false;
    } else {
      noticeTextEl.textContent = "";
      noticeEl.hidden = true;
    }
  }

  syncLanguageLinks(code);
  syncModeLinks();
}

/**
 * Apply a language change with a monotonic sequence guard so a slower
 * dictionary fetch cannot overwrite a newer language selection.
 */
export async function applyLanguageChange(lang, onChange = null) {
  const seq = ++_langChangeSeq;
  const next = saveLanguage(lang);
  const dict = await loadStrings(next);
  if (seq !== _langChangeSeq || getSavedLanguage() !== next) {
    return null;
  }
  applyI18n(dict, next);
  if (onChange) await onChange(next, dict);
  return { lang: next, dict };
}

export function syncModeBanner(mockActive, lang = getSavedLanguage()) {
  const banner = document.getElementById("synthetic-banner") || document.querySelector?.(".synthetic-banner");
  if (!banner) return;
  const isHi = lang === "hi";
  const isTe = lang === "te";
  if (mockActive) {
    banner.textContent = isHi
      ? "⚠ फ़िक्स्चर मोड (?mock=1) — SYNTHETIC SAMPLE DATA — सिंथेटिक नमूना डेटा — कोई वास्तविक खोज या कानूनी सामग्री नहीं।"
      : isTe ? "⚠ నమూనా మోడ్ (?mock=1) — SYNTHETIC SAMPLE DATA — సింథటిక్ నమూనా డేటా — వాస్తవ శోధన లేదా న్యాయ సలహా కాదు." : "⚠ FIXTURE MODE (?mock=1) — SYNTHETIC SAMPLE DATA — No real retrieval. No legal content.";
  } else {
    banner.textContent = isHi
      ? "ℹ लाइव API मोड — केवल सूचनात्मक मार्गदर्शन, कानूनी सलाह नहीं।"
      : isTe ? "ℹ లైవ్ API మోడ్ — సమాచార మార్గదర్శకత్వం మాత్రమే, న్యాయ సలహా కాదు." : "ℹ LIVE API MODE — Informational guidance only, not legal advice.";
  }
}

/**
 * Wire up a <select id="lang-select"> element to switch EN/HI/TE dynamically.
 */
export function bindLanguageSelector(selectEl, onChange) {
  if (!selectEl) return;
  const current = getSavedLanguage();
  selectEl.value = current;
  selectEl.addEventListener("change", async function () {
    await applyLanguageChange(this.value, onChange);
  });
}
