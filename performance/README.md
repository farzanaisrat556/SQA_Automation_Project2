# Performance tests with k6

Local only. `lib/common.js` stops the run unless the target is localhost (or the host in `SQA_AUTHORIZED_HOST`). Never aim
these scripts at a public Juice Shop. Scripts have no remote imports. Run them **from the project folder** (summaries are
written to `reports\performance\<name>_summary.json`). Install k6: `winget install k6 --source winget`.

| Type | Question it answers | Safe default | Command |
|---|---|---|---|
| Load | Does it meet targets under normal expected traffic? | ramp 30 s to 5 VUs, hold 1 min, ramp down | `k6 run performance\load\load.js` |
| Stress | Where does it start to degrade, and does it recover? | steps of 5 VUs up to 20, 45 s each, then recovery | `k6 run performance\stress\stress.js` |
| Soak | Does it stay stable over a long time (leaks, slowdown)? | 3 VUs for 10 min | `k6 run performance\soak\soak.js` |
| Spike | Does it survive a sudden jump and return to normal? | 2 → 15 VUs in 5 s, 30 s, back, 60 s recovery | `k6 run performance\spike\spike.js` |
| Volume | Does a large amount of data slow it down? | 100 feedback records (+ every 10th an account), 2 VUs | `k6 run performance\volume\volume.js` |

**Terms.** *VU* = virtual user running the script in a loop. *Ramp up/down* = gradual change of VUs. *Response time* =
`http_req_duration` (we judge the 95th percentile, p95: 95 % of requests were faster). *Throughput* = requests per second
(`http_reqs` rate). *Error rate* = `http_req_failed`. *Threshold* = pass/fail rule: defaults p95 < 1000 ms, errors < 1 %,
checks > 99 %; change with `-e P95_MS=1500 -e ERROR_RATE=0.02`.

**Configure** with `-e`: `VUS`, `HOLD`, `RAMP` (load); `MAX_VUS`, `STEP`, `DWELL` (stress); `VUS`, `DURATION` (soak);
`BASE_VUS`, `SPIKE_VUS` (spike); `RECORDS`, `VUS` (volume); `BASE_URL` (local only).
Example: `k6 run -e VUS=10 -e HOLD=2m performance\load\load.js`.

**Scale gradually.** Start with the defaults. Double VUs only if the previous run ended with no failed thresholds and your
CPU stays well below 80 % (Task Manager). Juice Shop runs on one Node process with SQLite, so a laptop saturates quickly; the
load generator and the app share the same machine, which distorts absolute numbers. Restart Juice Shop between big runs.

**Interpretation (apply to your own numbers).** Compare p95 and error rate with the thresholds; look at how p95 changes per
stress step (a sharp bend marks the knee point); in soak, compare the first and last minutes; in spike, check that response times
return to baseline in the recovery period. State the machine, Node version and Juice Shop version beside every number. Results from
a laptop are indicative, not capacity guarantees. The summary JSON is merged into `reports\final\metrics.md` by `generate_reports.py`.
Small in-pytest timing checks (`tests\performance_checks`) complement but do not replace k6.
