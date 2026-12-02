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

# 2. home.html probes healthCheck()
home_html = open("frontend/screens/home.html", encoding="utf-8").read()
for token in ["healthCheck", "status-health", "status-db", "isMockMode"]:
    if token not in home_html:
        errors.append(f"FAIL: home.html missing {token}")

# 3. sources.html wires lookupProvision
src_html = open("frontend/screens/sources.html", encoding="utf-8").read()
for token in ["lookupProvision", "btn-provision-lookup", "provision-lookup-result"]:
    if token not in src_html:
        errors.append(f"FAIL: sources.html missing {token}")

# 4. End-to-end live-API fetch contract check in Node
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
console.log('End-to-end live API interface check (9 endpoints): PASS');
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
