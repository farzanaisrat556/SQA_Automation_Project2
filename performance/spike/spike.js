// SPIKE test: a sudden jump in users, then a fast return to normal. Checks both survival and recovery.
// Safe default: 2 VUs baseline, jump to 15 VUs for 30 s. Raise SPIKE_VUS gradually.
//   k6 run performance/spike/spike.js
import { assertLocal, browseJourney, thresholds, summarise } from '../lib/common.js';

const BASE = Number(__ENV.BASE_VUS || 2);
export const options = {
  stages: [
    { duration: '30s', target: BASE },                          // normal
    { duration: '5s', target: Number(__ENV.SPIKE_VUS || 15) },  // sudden spike
    { duration: '30s', target: Number(__ENV.SPIKE_VUS || 15) },
    { duration: '5s', target: BASE },                           // drop
    { duration: '60s', target: BASE },                          // recovery period
    { duration: '10s', target: 0 },
  ],
  thresholds: thresholds(),
};
export function setup() { assertLocal(); }
export default function () { browseJourney(0.5); }
export function handleSummary(data) { return summarise('spike', data); }
