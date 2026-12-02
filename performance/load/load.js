// LOAD test: expected, normal peak traffic. Default: ramp up to 5 virtual users (VUs), hold, ramp down.
// Scale gradually: run with VUS=5, then 10, 20 ... only while the local instance stays healthy.
//   k6 run performance/load/load.js
//   k6 run -e VUS=10 -e HOLD=2m performance/load/load.js
import { assertLocal, browseJourney, thresholds, summarise } from '../lib/common.js';

const VUS = Number(__ENV.VUS || 5);
const HOLD = __ENV.HOLD || '1m';
export const options = {
  stages: [
    { duration: __ENV.RAMP || '30s', target: VUS },   // ramp up
    { duration: HOLD, target: VUS },                  // steady load
    { duration: __ENV.RAMP || '30s', target: 0 },     // ramp down
  ],
  thresholds: thresholds(),
};
export function setup() { assertLocal(); }
export default function () { browseJourney(1); }
export function handleSummary(data) { return summarise('load', data); }
