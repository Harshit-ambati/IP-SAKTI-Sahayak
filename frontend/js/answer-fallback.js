/**
 * answer-fallback.js — Bilingual fallback detection and language metadata helpers for answer.html.
 *
 * Ensures English answers or abstentions returned for non-English requests (e.g. language="hi")
 * are never mislabeled as Hindi ("HI" or lang="hi") and always surface an explicit fallback notice.
 */

export function isEnglishFallbackResponse(data, requestedLang = "en") {
  const req = String(data?.requested_language || requestedLang || "en").toLowerCase();
  const actual = String(data?.language || "en").toLowerCase();
  if (data?.language_fallback) {
    return actual !== req;
  }
  if (req !== "en" && actual === "en") {
    return true;
  }
  if (req === "hi") {
    const lims = Array.isArray(data?.limitations) ? data.limitations.join(" ") : "";
    const claimsText = Array.isArray(data?.claims)
      ? data.claims.map((c) => c?.claim_text || c?.text || "").join(" ")
      : "";
    const combined = `${data?.answer_text || ""} ${claimsText} ${lims}`;
    return combined.trim().length > 0 && !/[\u0900-\u097F]/.test(combined);
  }
  return false;
}

export function getAnswerContentLang(data, requestedLang = "en") {
  if (isEnglishFallbackResponse(data, requestedLang)) {
    return "en";
  }
  const actual = String(data?.language || requestedLang || "en").trim().toLowerCase();
  return /^[a-z]{2,3}$/.test(actual) ? actual : "en";
}

export function formatAnswerLanguageLabel(data, requestedLang = "en") {
  const actual = getAnswerContentLang(data, requestedLang);
  const req = String(data?.requested_language || requestedLang || actual).trim().toLowerCase();
  if (isEnglishFallbackResponse(data, requestedLang) && req !== actual) {
    return `${actual.toUpperCase()} (English fallback for ${req.toUpperCase()})`;
  }
  return actual.toUpperCase();
}

export function buildAnswerFallbackBanner(data, requestedLang = "en") {
  const req = String(data?.requested_language || requestedLang || "en").trim().toLowerCase();
  const status = String(data?.status || "answered").toLowerCase();
  if (req === "hi") {
    return status === "answered"
      ? "हिंदी उत्तर संश्लेषण अभी लाइव बैकएंड में उपलब्ध नहीं है; नीचे अंग्रेज़ी मार्गदर्शन दिखाया गया है। (Requested language 'hi' fell back to English 'en' output.)"
      : "हिंदी उत्तर संश्लेषण अभी लाइव बैकएंड में उपलब्ध नहीं है; नीचे अंग्रेज़ी संदेश दिखाया गया है। (Requested language 'hi' fell back to English 'en' output.)";
  }
  return `Requested language '${req}' is unavailable for live backend synthesis; displaying English ('en') output below.`;
}
