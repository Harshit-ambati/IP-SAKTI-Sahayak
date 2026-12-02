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

const MOCK_MODE = true; // ← flip to false when connecting to Su-01 backend
const API_BASE_URL = "http://127.0.0.1:8000"; // matches backend/README.md uvicorn --host 127.0.0.1 --port 8000
const MOCK_BASE_URL = "../mocks";
const MOCK_DELAY_MS = 800; // simulate network latency in mock mode

export function isMockMode() {
  return MOCK_MODE;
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
  if (MOCK_MODE) return fetchMock("classify.json");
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
  if (MOCK_MODE) {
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
  if (MOCK_MODE) return fetchMock("source-list.json");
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
  if (MOCK_MODE) {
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
  if (MOCK_MODE) return fetchMock("passages.json");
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
  if (MOCK_MODE) {
    const data = await fetchMock("passages.json");
    return (data.items || []).find((p) => p.passage_id === passageId) || null;
  }
  return fetchReal("GET", `/api/v1/passages/${encodeURIComponent(passageId)}`, null);
}

/**
 * exportReferral — POST /api/v1/referral/export
 * Body: Intake schema
 * Returns: ReferralPacket JSON (download/display)
 *
 * NOT a GET — Suresh review finding: referral export is POST, not GET /referral/{session_id}.
 *
 * @param {Object} intakePayload — Intake schema object
 * @returns {Promise<ReferralPacket>}
 */
export async function exportReferral(intakePayload) {
  if (MOCK_MODE) {
    await delay(MOCK_DELAY_MS);
    const jur = intakePayload?.jurisdiction === "International" ? "International" : "India";
    return {
      _notice: "SYNTHETIC MOCK referral packet — not a real export.",
      packet_id: "MOCK-REF-001",
      query_summary: "[SYNTHETIC] Mock referral summary for A-01 skeleton testing.",
      provisional_route: null,
      jurisdiction: jur,
      assumptions: ["[SYNTHETIC] No real intake data processed."],
      cited_provisions: ["MOCK-PROV-001 (Synthetic Placeholder — not a real provision)"],
      unresolved_issues: ["[SYNTHETIC] This is a mock packet — connect to Su-01 for real export."],
      export_timestamp: new Date().toISOString(),
      disclaimer:
        "This informational packet was generated by IP-SAKTI Sahayak for user consultation with a qualified expert. It does not constitute legal counsel.",
    };
  }
  return fetchReal("POST", "/api/v1/referral/export", intakePayload);
}

/**
 * healthCheck — GET /api/v1/health
 */
export async function healthCheck() {
  if (MOCK_MODE) {
    await delay(200);
    return { status: "mock", note: "MOCK_MODE — no real backend connection" };
  }
  return fetchReal("GET", "/api/v1/health", null);
}
