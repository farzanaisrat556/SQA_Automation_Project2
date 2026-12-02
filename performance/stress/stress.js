// STRESS test: increase load in steps to find where response time or errors start to degrade.
// Safe default tops out at 20 VUs on localhost. Raise MAX_VUS only in small steps and stop if the machine struggles.
// The thresholds are deliberately NOT abort-on-fail: the point is to observe the breaking region.
//   k6 run performance/stress/stress.js
//   k6 run -e MAX_VUS=40 -e STEP=10 performance/stress/stress.js
import { assertLocal, browseJourney, thresholds, summarise } from '../lib/common.js';

const MAX = Number(__ENV.MAX_VUS || 20);
const STEP = Number(__ENV.STEP || 5);
const DWELL = __ENV.DWELL || '45s';
const stages = [];
for (let level = STEP; level <= MAX; level += STEP) stages.push({ duration: DWELL, target: level });
stages.push({ duration: '30s', target: 0 }); // recovery: does the app return to normal?
export const options = { stages, thresholds: thresholds() };
export function setup() { assertLocal(); }
export default function () { browseJourney(0.5); }
export function handleSummary(data) { return summarise('stress', data); }
