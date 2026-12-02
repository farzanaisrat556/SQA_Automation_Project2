// VOLUME test: effect of a large amount of DATA (not of many users). A few VUs create many records
// (feedback entries and customer accounts) in the LOCAL database, then the lists are read again.
// Default 100 records per VU iteration budget is small on purpose. Records stay in the local database
// until Juice Shop is restarted (a restart resets it).
//   k6 run performance/volume/volume.js
//   k6 run -e RECORDS=1000 -e VUS=3 performance/volume/volume.js
import http from 'k6/http';
import { check, sleep } from 'k6';
import { BASE_URL, assertLocal, thresholds, summarise } from '../lib/common.js';

const RECORDS = Number(__ENV.RECORDS || 100);
const VUS = Number(__ENV.VUS || 2);
export const options = {
  scenarios: {
    fill: { executor: 'shared-iterations', vus: VUS, iterations: RECORDS, maxDuration: '10m' },
  },
  thresholds: thresholds({ 'http_req_duration{kind:read}': [`p(95)<${Number(__ENV.P95_READ_MS || 2000)}`] }),
};
export function setup() { assertLocal(); }

export default function () {
  const json = { headers: { 'Content-Type': 'application/json' } };
  const captcha = http.get(`${BASE_URL}/rest/captcha`).json();
  const posted = http.post(`${BASE_URL}/api/Feedbacks`, JSON.stringify({
    comment: `k6 volume record ${__ITER}`, rating: 1 + (__ITER % 5),
    captchaId: captcha.captchaId, captcha: captcha.answer,
  }), json);
  check(posted, { 'feedback created 201': (r) => r.status === 201 });
  if (__ITER % 10 === 0) {
    const registered = http.post(`${BASE_URL}/api/Users`, JSON.stringify({
      email: `k6.${__VU}.${__ITER}.${Date.now()}@example.test`, password: 'K6volume!pass1', passwordRepeat: 'K6volume!pass1',
    }), json);
    check(registered, { 'user created 201': (r) => r.status === 201 });
  }
  const list = http.get(`${BASE_URL}/api/Feedbacks`, { tags: { kind: 'read' } });
  check(list, { 'feedback list 200': (r) => r.status === 200 });
  sleep(0.2);
}
export function handleSummary(data) { return summarise('volume', data); }
