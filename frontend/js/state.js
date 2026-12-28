/**
 * state.js — minimal session state for IP-SAKTI Sahayak
 *
 * Privacy policy (MASTER_PLAN §5):
 * - No persistent browser storage (no localStorage, no cookies, no retained sessionStorage).
 * - Language selection persists across screens via URL query parameter (?lang=en|hi|te)
 *   and transient in-memory handoff.
 * - Page-to-page handoff between intake.html and answer.html uses a short-lived
 *   sessionStorage key ("sakti_answer_ctx") written only at navigation time and
 *   removed immediately on answer.html load (and on intake.html load / edit / pagehide).
 * - User formulation data is never logged or persisted.
 */

export const SUPPORTED_LANGUAGES = ["en", "hi", "te"];

export function normalizeLanguage(lang) {
  if (!lang) return "en";
  const lower = String(lang).trim().toLowerCase();
  if (lower === "regional") return "te";
  if (SUPPORTED_LANGUAGES.includes(lower)) return lower;
  return "en";
}

export function getLanguageFromUrl() {
  try {
    const params = new URLSearchParams(window.location.search);
    return normalizeLanguage(params.get("lang"));
  } catch (_) {
    return "en";
  }
}

export function withLanguageParam(url, lang) {
  const norm = normalizeLanguage(lang);
  try {
    const u = new URL(url, window.location.href);
    u.searchParams.set("lang", norm);
    // Explicit mode travels with navigation even if browser storage is blocked.
    const mode = new URLSearchParams(window.location.search).get("mock");
    if ((mode === "0" || mode === "1") && !u.searchParams.has("mock")) {
      u.searchParams.set("mock", mode);
    }
    return u.pathname + u.search + u.hash;
  } catch (_) {
    const sep = url.includes("?") ? "&" : "?";
    return `${url}${sep}lang=${encodeURIComponent(norm)}`;
  }
}

const _state = {
  jurisdiction: "India", // "India" | "International"
  language: "en",        // "en" | "hi" | "te"
  sessionId: null,
  currentScreen: "home", // "home" | "scope" | "intake" | "clarify" | "loading" | "answer" | "abstain" | "source"
  classifyResult: null,
  answerResult: null,
  selectedSourceId: null,
};

export function getState() {
  return { ..._state };
}

export function setState(patch) {
  const next = { ...patch };
  if ("language" in next) {
    next.language = normalizeLanguage(next.language);
  }
  Object.assign(_state, next);
  window.dispatchEvent(new CustomEvent("sakti:statechange", { detail: { ..._state } }));
}

export function resetSession() {
  try { sessionStorage.removeItem("sakti_answer_ctx"); } catch (_) {}
  setState({
    sessionId: null,
    currentScreen: "home",
    classifyResult: null,
    answerResult: null,
    selectedSourceId: null,
  });
}
