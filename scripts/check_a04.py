"""
scripts/check_a04.py — A-04 real API wiring & end-to-end interface check
"""
import re
import subprocess
import sys

errors = []

# 1. api.js defaults to live API (MOCK_MODE = false) with ?mock=1 opt-in & H-02 lookupProvision
api_js = open("frontend/js/api.js", encoding="utf-8").read()
if not re.search(r"^\s*const MOCK_MODE\s*=\s*false", api_js, re.MULTILINE):
    errors.append("FAIL: api.js must default to MOCK_MODE = false for A-04")
for token in ["lookupProvision", "/api/v1/provisions/lookup", "international_overview", 'params.get("mock")']:
    if token not in api_js:
        errors.append(f"FAIL: api.js missing {token}")

# 2. All 5 screens sync mode banner dynamically
for screen in ["home.html", "intake.html", "answer.html", "sources.html", "referral.html"]:
    c = open(f"frontend/screens/{screen}", encoding="utf-8").read()
    if "syncModeBanner(" not in c:
        errors.append(f"FAIL: {screen} missing syncModeBanner() call")

# 3. home.html probes healthCheck() before claiming Connected
home_html = open("frontend/screens/home.html", encoding="utf-8").read()
for token in ["healthCheck", "Checking backend", "Connected", "status-health", "status-db", "isMockMode"]:
    if token not in home_html:
        errors.append(f"FAIL: home.html missing {token}")

# 4. sources.html wires lookupProvision + extractProvisionLookupPassage -> openSourceDrawer + race guard
src_html = open("frontend/screens/sources.html", encoding="utf-8").read()
for token in [
    "lookupProvision",
    "extractProvisionLookupPassage",
    "openSourceDrawer(matched",
    "btn-provision-lookup",
    "_lookupSeq",
    "currentJur !== targetJur",
    "matchedJur !== targetJur",
]:
    if token not in src_html:
        errors.append(f"FAIL: sources.html missing {token}")

# 5. answer.html has English fallback labeling (answered + abstain/clarify/referral) & International referral guard
ans_html = open("frontend/screens/answer.html", encoding="utf-8").read()
for token in [
    "isEnglishFallbackForLang",
    "answer-lang-fallback-banner",
    "abstain-lang-fallback-banner",
    "English fallback",
    'setAttribute("lang", enFallback ? "en"',
]:
    if token not in ans_html:
        errors.append(f"FAIL: answer.html missing {token}")

# 5b. Check referral.html International practitioner scoping, Su-03 normalization, & strict JSON export
ref_html = open("frontend/screens/referral.html", encoding="utf-8").read()
for token in ["ref-practitioners-intl", "normalizeReferralPacket", "toStrictReferralPacketJson", "resolvePlainTextExport"]:
    if token not in ref_html:
        errors.append(f"FAIL: referral.html missing {token}")
for gated_file, content in [("referral.html", ref_html), ("answer.html", ans_html), ("api.js", api_js)]:
    if "International referral export is gated" in content:
        errors.append(f"FAIL: {gated_file} still contains obsolete International referral gate")

# 5c. Check sources.html loads up to 100 sources/passages instead of backend default 20
src_html = open("frontend/screens/sources.html", encoding="utf-8").read()
if "getSources({ limit: 100 })" not in src_html or "getPassages({ limit: 100 })" not in src_html:
    errors.append("FAIL: sources.html must pass { limit: 100 } to getSources() and getPassages()")

# 6. End-to-end live-API fetch, H-02 lookup extraction, & International referral guard check in Node
node_script = """
const calls = [];
globalThis.fetch = async (url, opts = {}) => {
  calls.push({ url, method: opts.method || 'GET', body: opts.body ? JSON.parse(opts.body) : null });
  return {
    ok: true,
    json: async () => ({ status: 'ok', items: [], total: 0, claims: [], evidence: [], citations: [], limitations: ['x'] }),
  };
};
const api = await import('./frontend/js/api.js');
const { extractProvisionLookupPassage } = await import('./frontend/js/source-filter.js');
const { isApprovedPublicEvidence } = await import('./frontend/js/source-drawer.js');

if (api.isMockMode() !== false) throw new Error('Expected isMockMode() === false by default');

await api.healthCheck();
await api.classify({ formulation_title: 'Test', ingredients: ['Ashwagandha'], jurisdiction: 'India', language: 'en' });
await api.answer({ query: 'Test query for India', jurisdiction: 'India', language: 'en' });
await api.getSources({ limit: 10 });
await api.getSourceDetail('REAL-001');
await api.getPassages({ source_id: 'REAL-001' });
await api.getPassageDetail('PASS-002');
await api.lookupProvision('International', 'WIPO');
await api.exportReferral({ formulation_title: 'Test', ingredients: ['Ashwagandha'], jurisdiction: 'India', language: 'en' });

// Verify International referral export is enabled in live mode now that Su-03 (PR #29) is merged
const callsBeforeIntl = calls.length;
await api.exportReferral({ formulation_title: 'Test', ingredients: ['Ashwagandha'], jurisdiction: 'International', language: 'en' });
if (calls.length !== callsBeforeIntl + 1 || calls[callsBeforeIntl].url !== 'http://127.0.0.1:8000/api/v1/referral/export') {
  throw new Error('Expected live International referral export to POST /api/v1/referral/export');
}
calls.pop();

// Verify H-02 provision lookup extraction returns evidence[0] so drawer opens
const h02Response = {
  status: 'answered',
  evidence: [{
    passage_id: 'PASS-002',
    source_id: 'REAL-001',
    jurisdiction: 'India',
    source_title: 'The Patents Act, 1970',
    source_url: 'https://ipindia.gov.in/example',
    locator: 'Section 3(p)',
    text: 'Approved paraphrase',
    review_status: 'approved',
    corpus_version: 'h02-abc',
  }],
};
const extracted = extractProvisionLookupPassage(h02Response);
if (!extracted || extracted.passage_id !== 'PASS-002') {
  throw new Error('Expected PASS-002 from H-02 evidence[0], got ' + JSON.stringify(extracted));
}
if (extractProvisionLookupPassage({ status: 'abstained', evidence: [] }) !== null) {
  throw new Error('Expected null for abstained H-02 lookup');
}

const expected = [
  ['GET', 'http://127.0.0.1:8000/api/v1/health'],
  ['POST', 'http://127.0.0.1:8000/api/v1/classify'],
  ['POST', 'http://127.0.0.1:8000/api/v1/answer'],
  ['GET', 'http://127.0.0.1:8000/api/v1/sources?limit=10'],
  ['GET', 'http://127.0.0.1:8000/api/v1/sources/REAL-001'],
  ['GET', 'http://127.0.0.1:8000/api/v1/passages?source_id=REAL-001'],
  ['GET', 'http://127.0.0.1:8000/api/v1/passages/PASS-002'],
  ['POST', 'http://127.0.0.1:8000/api/v1/provisions/lookup'],
  ['POST', 'http://127.0.0.1:8000/api/v1/referral/export'],
];
if (calls.length !== expected.length) throw new Error('Call count mismatch: ' + calls.length);
for (let i = 0; i < expected.length; i++) {
  if (calls[i].method !== expected[i][0] || calls[i].url !== expected[i][1]) {
    throw new Error('Mismatch at ' + i + ': ' + JSON.stringify(calls[i]) + ' vs ' + JSON.stringify(expected[i]));
  }
}
if (calls[7].body.jurisdiction !== 'international_overview') {
  throw new Error('Expected international_overview mapping, got ' + calls[7].body.jurisdiction);
}

// Verify SourceRecord vs synthetic fixture gating in isApprovedPublicEvidence
if (isApprovedPublicEvidence({ source_id: 'REAL-001', verification_status: 'reviewed_t02_pending_activation', is_synthetic: false }) !== true) {
  throw new Error('Expected activated SourceRecord REAL-001 to pass isApprovedPublicEvidence');
}
if (isApprovedPublicEvidence({ source_id: 'MOCK-SRC-001', verification_status: 'synthetic-fixture', is_synthetic: true }) !== false) {
  throw new Error('Expected synthetic fixture MOCK-SRC-001 to fail isApprovedPublicEvidence');
}

// Regression: ?mock=1 and ?mock=0 must be honored even when sessionStorage is unavailable or throws
globalThis.window = { location: { search: '?mock=1' } };
delete globalThis.sessionStorage;
if (api.isMockMode() !== true) {
  throw new Error('Expected ?mock=1 to return true when sessionStorage is undefined');
}
globalThis.sessionStorage = {
  getItem() { throw new Error('SecurityError'); },
  setItem() { throw new Error('SecurityError'); },
  removeItem() { throw new Error('SecurityError'); },
};
if (api.isMockMode() !== true) {
  throw new Error('Expected ?mock=1 to return true when sessionStorage.setItem throws');
}
globalThis.window = { location: { search: '?mock=0' } };
if (api.isMockMode() !== false) {
  throw new Error('Expected ?mock=0 to return false when sessionStorage.removeItem throws');
}
// Mode and language must survive navigation even when all storage writes fail.
const { withLanguageParam } = await import('./frontend/js/state.js');
globalThis.window = { location: { search: '?mock=1&lang=hi', href: 'http://127.0.0.1:3000/frontend/screens/home.html?mock=1&lang=hi' } };
const nextUrl = new URL(withLanguageParam('intake.html', 'te'), window.location.href);
if (nextUrl.searchParams.get('mock') !== '1' || nextUrl.searchParams.get('lang') !== 'te') {
  throw new Error('Explicit fixture mode and selected language must survive navigation with blocked storage');
}
const explicitLive = new URL(withLanguageParam('intake.html?mock=0', 'hi'), window.location.href);
if (explicitLive.searchParams.get('mock') !== '0') throw new Error('Destination mode must take precedence');

// Regression: mock exportReferral() must strictly match ReferralPacket (no _notice extra property)
globalThis.window = { location: { search: '?mock=1' } };
const mockPacket = await api.exportReferral({ formulation_title: 'Test', ingredients: ['Ashwagandha'], jurisdiction: 'India', language: 'en' });
const allowedKeys = new Set(['contract_version', 'request_id', 'jurisdiction', 'language', 'question', 'route', 'assumptions', 'evidence_ids', 'unresolved_issues']);
for (const k of Object.keys(mockPacket)) {
  if (!allowedKeys.has(k)) throw new Error('Unexpected extra ReferralPacket property in mock exportReferral(): ' + k);
}
if (Object.keys(mockPacket).length !== allowedKeys.size) {
  throw new Error('Missing ReferralPacket properties in mock exportReferral()');
}

delete globalThis.window;
delete globalThis.sessionStorage;

console.log('End-to-end live API + H-02 drawer extraction + Intl referral guard + SourceRecord gate + mock query storage fallback: PASS');
"""
res = subprocess.run(["node", "--input-type=module", "-e", node_script], capture_output=True, text=True)
if res.returncode != 0:
    errors.append(f"FAIL: Node live API check failed: {res.stderr.strip() or res.stdout.strip()}")
else:
    print(res.stdout.strip())

print(f"A-04 checks run. Errors: {len(errors)}")
for e in errors:
    print(e)
sys.exit(1 if errors else 0)
