// SOAK (endurance) test: moderate, constant load for a long time to reveal leaks and slow degradation.
// Safe default 3 VUs for 10 minutes (a real soak lasts hours: use -e DURATION=2h only on your own machine).
//   k6 run performance/soak/soak.js
import { assertLocal, browseJourney, thresholds, summarise } from '../lib/common.js';

export const options = {
  stages: [
    { duration: '30s', target: Number(__ENV.VUS || 3) },
    { duration: __ENV.DURATION || '10m', target: Number(__ENV.VUS || 3) },
    { duration: '30s', target: 0 },
  ],
  thresholds: thresholds(),
};
export function setup() { assertLocal(); }
export default function () { browseJourney(2); }
export function handleSummary(data) { return summarise('soak', data); }
