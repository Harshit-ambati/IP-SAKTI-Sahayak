/**
 * api.js — API adapter for IP-SAKTI Sahayak frontend
 *
 * Synced to Su-01 (PR #3, merged) and H-01 contracts (PR #5, merged).
 * Contract source: contracts/v1/sahayak.schema.json
 * Backend routes:  backend/app/api/routes/{classify,answer,sources,referral}.py
 *
 * MOCK_MODE = true loads from /frontend/mocks/*.json.
 * To wire real Su-01 endpoints (per backend/README.md & backend/app/config.py):
 *   1. Start the backend: python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
 *   2. Serve from the repository root on an allowed CORS origin (config.py CORS_ORIGINS):
 *      http://localhost:3000, http://127.0.0.1:3000, http://localhost:5173, or http://127.0.0.1:5173
 *      (e.g. python -m http.server 3000 — then open http://127.0.0.1:3000/frontend/screens/home.html)
 *   3. Set MOCK_MODE = false below (API_BASE_URL is already http://127.0.0.1:8000)
 *   4. Delete or archive /frontend/mocks/ files once integration tests pass.
 *
 * API ROUTES (Su-01, /api/v1 prefix — backend/app/api/routes/):
 *   POST /api/v1/classify          → ClassificationResult   (classify.py)
 *   POST /api/v1/answer            → AnswerResult           (answer.py)
 *   GET  /api/v1/sources           → SourceListResponse { total, items }  (sources.py)
 *   GET  /api/v1/sources/{id}      → SourceRecord           (sources.py)
 *   GET  /api/v1/passages          → PassageListResponse { total, items } (sources.py)
 *   GET  /api/v1/passages/{id}     → EvidencePassage        (sources.py)
 *   POST /api/v1/referral/export   → ReferralPacket (JSON)  (referral.py)
 *   GET  /api/v1/health            → HealthStatus           (health.py)
 *
 * KEY ENUM VALUES (must match JurisdictionEnum / ProvisionalRouteEnum in schemas.py):
 *   jurisdiction: "India" | "International"           (capital I — NOT lowercase "india")
 *   provisional_class (route): "classical_generic" | "patent_proprietary" |
 *     "novel_non_classical" | "phytopharmaceutical" | "ayurveda_aahara" |
 *     "cosmetic" | "unknown_ambiguous"
 *   evidence_status (top-level on AnswerResult): "supported" | "partial" | "insufficient"
 *
 * Do NOT embed legal decision logic here. Render what the API returns.
 */

const MOCK_MODE = false; // A-04: real API default; use ?mock=1 for offline fixture mode
const API_BASE_URL = "http://127.0.0.1:8000"; // matches backend/README.md uvicorn --host 127.0.0.1 --port 8000
const MOCK_BASE_URL = "../mocks";
const MOCK_DELAY_MS = 800; // simulate network latency in mock mode
const MODE_KEY = "sakti_mock_mode";

function getExplicitUrlMockParam() {
  if (typeof window !== "undefined" && window.location && window.location.search) {
    const params = new URLSearchParams(window.location.search);
    const val = params.get("mock");
    if (val === "0" || val === "1") return val;
  }
  return null;
}

function getEffectiveModeOverride() {
  const urlVal = getExplicitUrlMockParam();
  if (urlVal !== null) return urlVal;
  try {
    if (typeof sessionStorage !== "undefined") {
      const saved = sessionStorage.getItem(MODE_KEY);
      if (saved === "0" || saved === "1") return saved;
    }
  } catch (_) {}
  return null;
}

export function isMockMode() {
  const urlVal = getExplicitUrlMockParam();
  if (urlVal !== null) {
    try {
      if (typeof sessionStorage !== "undefined") sessionStorage.setItem(MODE_KEY, urlVal);
    } catch (_) {}
    return urlVal !== "0";
  }
  try {
    if (typeof sessionStorage !== "undefined") {
      const saved = sessionStorage.getItem(MODE_KEY);
      if (saved === "0") return false;
      if (saved === "1") return true;
    }
  } catch (_) {}
  return MOCK_MODE;
}

export function withPreservedMode(url) {
  const modeVal = getExplicitUrlMockParam();
  if (!modeVal || typeof url !== "string" || !url) return url;
  if (/^(https?:|mailto:|tel:|javascript:|#)/i.test(url)) return url;
  const [withoutHash, hashPart] = url.split("#");
  if (!/\.html(?:$|\?)/i.test(withoutHash)) return url;
  const [basePath, queryStr = ""] = withoutHash.split("?");
  const params = new URLSearchParams(queryStr);
  if (!params.has("mock")) {
    params.set("mock", modeVal);
  }
  const qs = params.toString();
  return `${basePath}${qs ? `?${qs}` : ""}${hashPart !== undefined ? `#${hashPart}` : ""}`;
}

export function syncModeLinks(root = typeof document !== "undefined" ? document : null) {
  const modeVal = getExplicitUrlMockParam();
  if (!modeVal || !root || typeof root.querySelectorAll !== "function") return;
  try {
    root.querySelectorAll("a[href]").forEach((anchor) => {
      const href = anchor.getAttribute("href");
      if (href) anchor.setAttribute("href", withPreservedMode(href));
    });
  } catch (_) {}
}

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchMock(file) {
  await delay(MOCK_DELAY_MS);
  const response = await fetch(`${MOCK_BASE_URL}/${file}`);
  if (!response.ok) throw new Error(`Mock fetch failed: ${file} (${response.status})`);
  return response.json();
}

async function fetchReal(method, path, body) {
  const opts = { method, headers: { "Content-Type": "application/json" } };
  if (body) opts.body = JSON.stringify(body);
  const response = await fetch(`${API_BASE_URL}${path}`, opts);
  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API error ${response.status}: ${text}`);
  }
  return response.json();
}

/**
 * classify — POST /api/v1/classify
 * Body: Intake schema (schemas.py)
 * Returns: ClassificationResult
 *
 * Required Intake fields (non-optional):
 *   formulation_title (str, 2-200 chars)
 *   ingredients       (str[], min 1 item)
 *   jurisdiction      "India" | "International"
 *   language          "en" | "hi" | "kn" | "ta" | "te"
 * Optional:
 *   classical_text_reference, processing_method, intended_use,
 *   claims_disease_treatment, claims_disease_cure, has_novel_ingredient,
 *   standardized_fraction, is_proprietary_branded, external_application_only,
 *   intake_id
 *
 * @param {Object} intakePayload — conforms to Intake schema
 * @returns {Promise<ClassificationResult>}
 */
export async function classify(intakePayload) {
  if (isMockMode()) return fetchMock("classify.json");
  return fetchReal("POST", "/api/v1/classify", intakePayload);
}

/**
 * answer — POST /api/v1/answer
 * Body: AnswerRequest schema (schemas.py)
 *   { query: str, jurisdiction: "India"|"International", language: str, intake?: Intake }
 * Returns: AnswerResult
 *   Includes top-level evidence_status ("supported"|"partial"|"insufficient")
 *   claims[].claim_id, claims[].claim_text, claims[].evidence_ids
 *   cited_provisions[], answer_text, provisional_class, assumptions[], limitations[]
 *
 * @param {Object} answerPayload — conforms to AnswerRequest schema
 * @returns {Promise<AnswerResult>}
 */
export async function answer(answerPayload) {
  if (isMockMode()) {
    // Keep India/International and EN/HI mock responses strictly separated
    const isIntl = answerPayload?.jurisdiction === "International";
    const isHi = answerPayload?.language === "hi";
    const mockFile = isIntl
      ? (isHi ? "answer-international-hi.json" : "answer-international.json")
      : (isHi ? "answer-hi.json" : "answer.json");
    return fetchMock(mockFile);
  }
  return fetchReal("POST", "/api/v1/answer", answerPayload);
}

/**
 * getSources — GET /api/v1/sources
 * Returns: SourceListResponse { total: int, items: SourceRecord[] }
 *   (NOT { sources: [...] } — that was the old incorrect shape)
 *
 * @param {Object} [params] — optional { topic, limit, offset }
 * @returns {Promise<{total: number, items: SourceRecord[]}>}
 */
export async function getSources(params = {}) {
  if (isMockMode()) return fetchMock("source-list.json");
  const qs = new URLSearchParams(
    Object.fromEntries(Object.entries(params).filter(([, v]) => v != null))
  ).toString();
  return fetchReal("GET", `/api/v1/sources${qs ? "?" + qs : ""}`, null);
}

/**
 * getSourceDetail — GET /api/v1/sources/{source_id}
 * Returns: SourceRecord
 *
 * @param {string} sourceId
 * @returns {Promise<SourceRecord>}
 */
export async function getSourceDetail(sourceId) {
  if (isMockMode()) {
    const list = await fetchMock("source-list.json");
    const matched = (list.items || []).find((s) => s.source_id === sourceId);
    if (matched) return matched;
    const fallback = await fetchMock("source-detail.json");
    return fallback?.source_id === sourceId ? fallback : null;
  }
  return fetchReal("GET", `/api/v1/sources/${encodeURIComponent(sourceId)}`, null);
}

/**
 * getPassages — GET /api/v1/passages
 * Returns: PassageListResponse { total: int, items: EvidencePassage[] }
 *
 * @param {Object} [params] — optional { source_id, limit, offset }
 * @returns {Promise<{total: number, items: EvidencePassage[]}>}
 */
export async function getPassages(params = {}) {
  if (isMockMode()) return fetchMock("passages.json");
  const qs = new URLSearchParams(
    Object.fromEntries(Object.entries(params).filter(([, v]) => v != null))
  ).toString();
  return fetchReal("GET", `/api/v1/passages${qs ? "?" + qs : ""}`, null);
}

/**
 * getPassageDetail — GET /api/v1/passages/{passage_id}
 * Returns: EvidencePassage (or null if not found in mock mode)
 *
 * @param {string} passageId
 * @returns {Promise<EvidencePassage|null>}
 */
export async function getPassageDetail(passageId) {
  if (isMockMode()) {
    const data = await fetchMock("passages.json");
    return (data.items || []).find((p) => p.passage_id === passageId) || null;
  }
  return fetchReal("GET", `/api/v1/passages/${encodeURIComponent(passageId)}`, null);
}

/**
 * lookupProvision — POST /api/v1/provisions/lookup (H-02)
 * Maps UI jurisdiction ("India" | "International") to H-02 Literal ("India" | "international_overview").
 *
 * @param {string} jurisdiction
 * @param {string} phrase
 * @returns {Promise<Object>}
 */
export async function lookupProvision(jurisdiction, phrase) {
  const mappedJur = /^india$/i.test(String(jurisdiction)) ? "India" : "international_overview";
  if (isMockMode()) {
    await delay(200);
    return {
      status: "mock_unavailable",
      jurisdiction: mappedJur,
      phrase,
      note: "Provision lookup requires live backend (H-02 /api/v1/provisions/lookup).",
    };
  }
  return fetchReal("POST", "/api/v1/provisions/lookup", {
    jurisdiction: mappedJur,
    phrase: String(phrase || "").trim(),
  });
}

/**
 * exportReferral — POST /api/v1/referral/export
 * Body: Intake schema
 * Returns: ReferralPacket JSON aligned with contracts/v1/sahayak.schema.json#/$defs/ReferralPacket
 *
 * NOT a GET — Suresh review finding: referral export is POST, not GET /referral/{session_id}.
 *
 * @param {Object} intakePayload — Intake schema object
 * @returns {Promise<ReferralPacket>}
 */
export async function exportReferral(intakePayload) {
  if (isMockMode()) {
    await delay(MOCK_DELAY_MS);
    const isIntl = /^international/i.test(String(intakePayload?.jurisdiction || ""));
    const jur = isIntl ? "international_overview" : "India";
    const lang = /^[a-z]{2,3}$/.test(String(intakePayload?.language || ""))
      ? String(intakePayload.language)
      : "en";
    // Conforms strictly to contracts/v1/sahayak.schema.json#/$defs/ReferralPacket (additionalProperties: false)
    return {
      contract_version: "1.0.0",
      request_id: intakePayload?.intake_id || "MOCK-REF-001",
      jurisdiction: jur,
      language: lang,
      question: intakePayload?.formulation_title
        ? `[SYNTHETIC] Referral summary for ${intakePayload.formulation_title}`
        : "[SYNTHETIC] Mock referral summary for A-04 fixture mode.",
      route: "unknown",
      assumptions: ["[SYNTHETIC] No real intake data processed."],
      evidence_ids: isIntl ? ["MOCK-PASS-INT-01"] : ["MOCK-PASS-IN-01"],
      unresolved_issues: ["[SYNTHETIC] This is a mock packet — connect to Su-03 backend for real export."],
    };
  }
  return fetchReal("POST", "/api/v1/referral/export", intakePayload);
}

/**
 * exportReferralText — POST /api/v1/referral/export/text
 * Body: Intake schema
 * Returns: UTF-8 plain text referral dossier
 *
 * @param {Object} intakePayload — Intake schema object
 * @returns {Promise<string>}
 */
export async function exportReferralText(intakePayload) {
  if (isMockMode()) {
    const packet = await exportReferral(intakePayload);
    return [
      `IP-SAKTI Sahayak — Referral Dossier (${packet.request_id})`,
      `Contract Version: ${packet.contract_version}`,
      `Jurisdiction: ${packet.jurisdiction}`,
      `Language: ${packet.language}`,
      `Provisional Route: ${packet.route}`,
      "",
      "Summary:",
      packet.question,
      "",
      "Unresolved Issues:",
      ...packet.unresolved_issues.map((item) => `- ${item}`),
    ].join("\n");
  }
  const response = await fetch(`${API_BASE_URL}/api/v1/referral/export/text`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(intakePayload),
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API error ${response.status}: ${text}`);
  }
  return response.text();
}

/**
 * healthCheck — GET /api/v1/health
 */
export async function healthCheck() {
  if (isMockMode()) {
    await delay(200);
    return { status: "mock", note: "Fixture mode (?mock=1) — no real backend connection" };
  }
  return fetchReal("GET", "/api/v1/health", null);
}
