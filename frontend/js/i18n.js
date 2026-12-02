/**
 * i18n.js — Bilingual UI String Loader & Language Switcher (Task A-02)
 *
 * Loads Deepshika's D-02 dictionaries:
 *   - data/translations/ui_strings_en.json
 *   - data/translations/ui_strings_hi.json
 *
 * Stores ONLY the UI language preference ("en" | "hi") in sessionStorage("sakti_lang")
 * — never stores personal formulation or query data.
 */

const LANG_KEY = "sakti_lang";
const _cache = {};
let _langChangeSeq = 0;

const FALLBACK_NAV = {
  en: {
    home: "Home",
    intake: "Formulation Intake",
    answer: "Cited Guidance",
    sources: "Knowledge Sources",
    referral: "Referral Dossier",
    language_selector_label: "Select Interface Language",
  },
  hi: {
    home: "मुख्य पृष्ठ",
    intake: "फ़ॉर्मूलेशन विवरण",
    answer: "संदर्भित मार्गदर्शन",
    sources: "ज्ञान स्रोत",
    referral: "रेफरल डोज़ियर",
    language_selector_label: "इंटरफ़ेस भाषा चुनें",
  },
};

export function getSavedLanguage() {
  try {
    const val = sessionStorage.getItem(LANG_KEY);
    return val === "hi" ? "hi" : "en";
  } catch (_) {
    return "en";
  }
}

export function saveLanguage(lang) {
  const normalized = lang === "hi" ? "hi" : "en";
  try {
    sessionStorage.setItem(LANG_KEY, normalized);
  } catch (_) {}
  document.documentElement.lang = normalized;
  return normalized;
}

export async function loadStrings(lang = getSavedLanguage()) {
  const code = lang === "hi" ? "hi" : "en";
  if (_cache[code]) return _cache[code];

  const candidates = [
    `../../data/translations/ui_strings_${code}.json`,
    `/data/translations/ui_strings_${code}.json`,
  ];
  for (const path of candidates) {
    try {
      const resp = await fetch(path);
      if (resp.ok) {
        const data = await resp.json();
        _cache[code] = data;
        return data;
      }
    } catch (_) {
      /* try next candidate or fallback */
    }
  }

  return {
    brand: { title: "IP-SAKTI Sahayak", subtitle: "IP & regulatory information for Ayurveda" },
    nav: FALLBACK_NAV[code],
    disclaimer: {
      banner:
        code === "hi"
          ? "केवल सूचनात्मक मार्गदर्शन। कानूनी सलाह या नियामक प्रमाणन नहीं।"
          : "Informational guidance only. Not legal advice or regulatory certification.",
    },
  };
}

/**
 * Resolve a dot-separated key path (e.g. "nav.home") from a loaded string dictionary.
 */
export function t(dict, keyPath, fallback = "") {
  return keyPath.split(".").reduce((obj, k) => (obj && obj[k] !== undefined ? obj[k] : undefined), dict) ?? fallback;
}

/**
 * Apply [data-i18n] attributes across the document and update nav/header labels.
 */
export function applyI18n(dict, lang) {
  document.documentElement.lang = lang === "hi" ? "hi" : "en";
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    const val = t(dict, key);
    if (typeof val === "string") el.textContent = val;
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    const val = t(dict, key);
    if (typeof val === "string") el.setAttribute("placeholder", val);
  });
}

/**
 * Apply a language change with a monotonic sequence guard so a slower
 * dictionary fetch (e.g. Hindi resolving after a newer English selection)
 * cannot overwrite the newer language state or trigger stale callbacks.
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
  const banner = document.querySelector(".synthetic-banner");
  if (!banner) return;
  const isHi = lang === "hi";
  if (mockActive) {
    banner.textContent = isHi
      ? "⚠ फ़िक्स्चर मोड (?mock=1) — सिंथेटिक नमूना डेटा — कोई वास्तविक खोज या कानूनी सामग्री नहीं।"
      : "⚠ FIXTURE MODE (?mock=1) — SYNTHETIC SAMPLE DATA — No real retrieval. No legal content.";
  } else {
    banner.textContent = isHi
      ? "ℹ लाइव API मोड — केवल सूचनात्मक मार्गदर्शन, कानूनी सलाह नहीं।"
      : "ℹ LIVE API MODE — Informational guidance only, not legal advice.";
  }
}

/**
 * Wire up a <select id="lang-select"> element to switch EN/HI dynamically.
 */
export function bindLanguageSelector(selectEl, onChange) {
  if (!selectEl) return;
  const current = getSavedLanguage();
  selectEl.value = current;
  selectEl.addEventListener("change", async function () {
    if (this.value === "regional") {
      let notice = selectEl.parentElement?.querySelector(".lang-inline-notice");
      if (!notice && selectEl.parentElement) {
        notice = document.createElement("span");
        notice.className = "lang-inline-notice text-sm";
        notice.setAttribute("role", "status");
        notice.setAttribute("aria-live", "polite");
        notice.style.marginLeft = "0.5rem";
        selectEl.parentElement.appendChild(notice);
      }
      if (notice) {
        notice.textContent = "Regional language will be enabled once confirmed at kickoff.";
      }
      this.value = getSavedLanguage();
      return;
    }
    const existingNotice = selectEl.parentElement?.querySelector(".lang-inline-notice");
    if (existingNotice) existingNotice.textContent = "";
    await applyLanguageChange(this.value, onChange);
  });
}
