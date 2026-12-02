// Shared helpers for all k6 scripts. No remote imports: everything is local.
// Environment variables (set with `k6 run -e NAME=value ...`):
//   BASE_URL   target, default http://127.0.0.1:3000 (must be local; see assertLocal)
//   P95_MS     threshold for the 95th percentile response time (default 1000)
//   ERROR_RATE allowed share of failed requests (default 0.01 = 1 %)
import http from 'k6/http';
import { check, sleep } from 'k6';

export const BASE_URL = (__ENV.BASE_URL || 'http://127.0.0.1:3000').replace(/\/$/, '');
export const P95_MS = Number(__ENV.P95_MS || 1000);
export const ERROR_RATE = Number(__ENV.ERROR_RATE || 0.01);

// Refuses any target that is not on this computer, unless SQA_AUTHORIZED_HOST names it explicitly.
export function assertLocal() {
  const host = BASE_URL.replace(/^https?:\/\//, '').split(/[:/]/)[0];
  const allowed = ['localhost', '127.0.0.1', '[::1]'];
  if (__ENV.SQA_AUTHORIZED_HOST) allowed.push(__ENV.SQA_AUTHORIZED_HOST);
  if (!allowed.includes(host)) {
    throw new Error(`Refusing to load-test '${host}'. Only local or explicitly authorised targets are allowed.`);
  }
}

export function thresholds(extra) {
  return Object.assign({
    http_req_failed: [`rate<${ERROR_RATE}`],
    http_req_duration: [`p(95)<${P95_MS}`],
    checks: ['rate>0.99'],
  }, extra || {});
}

// A realistic read-only user journey: home page, catalogue, search, one product.
export function browseJourney(pause) {
  const words = ['juice', 'apple', 'lemon', 'banana', 'melon'];
  const word = words[Math.floor(Math.random() * words.length)];
  check(http.get(`${BASE_URL}/rest/admin/application-version`), { 'version 200': (r) => r.status === 200 });
  check(http.get(`${BASE_URL}/api/Products`), { 'catalogue 200': (r) => r.status === 200 });
  check(http.get(`${BASE_URL}/rest/products/search?q=${word}`), { 'search 200': (r) => r.status === 200 });
  check(http.get(`${BASE_URL}/api/Products/1`), { 'product 200': (r) => r.status === 200 });
  sleep(pause === undefined ? 1 : pause);
}

// Writes a small summary file under reports/performance (paths are relative to where you run k6: the project root).
// handleSummary cannot import k6's textSummary remotely, so a short readable summary is produced here.
export function summarise(name, data) {
  const m = data.metrics;
  const val = (metric, key) => (m[metric] && m[metric].values[key] !== undefined ? m[metric].values[key] : NaN);
  const lines = [
    `Scenario: ${name}`,
    `Requests: ${val('http_reqs', 'count')}  rate: ${val('http_reqs', 'rate').toFixed(1)}/s`,
    `Failed requests: ${(val('http_req_failed', 'rate') * 100).toFixed(2)} %`,
    `Response time ms  avg ${val('http_req_duration', 'avg').toFixed(0)}  p95 ${val('http_req_duration', 'p(95)').toFixed(0)}  max ${val('http_req_duration', 'max').toFixed(0)}`,
    `Peak virtual users: ${val('vus_max', 'max')}`,
    `Checks passed: ${(val('checks', 'rate') * 100).toFixed(2)} %`,
  ];
  return {
    stdout: lines.join('\n') + '\n',
    [`reports/performance/${name}_summary.json`]: JSON.stringify(data, null, 2),
  };
}
