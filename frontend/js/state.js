/**
 * state.js — minimal session state for A-01 skeleton
 *
 * Privacy policy (MASTER_PLAN §5):
 * - No persistent browser storage (no localStorage, no cookies, no retained sessionStorage).
 * - Page-to-page handoff between intake.html and answer.html uses a short-lived
 *   sessionStorage key ("sakti_answer_ctx") written only at navigation time and
 *   removed immediately on answer.html load (and on intake.html load / edit / pagehide).
 * - User formulation data is never logged or persisted.
 */

const _state = {
  jurisdiction: "India", // "India" | "International"  — matches JurisdictionEnum (FIX-JUR)
  language: "en",        // "en" | "hi" | "regional"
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
  Object.assign(_state, patch);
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
