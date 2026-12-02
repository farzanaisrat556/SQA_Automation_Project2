# Video presentation outline (5–7 minutes)

| Time | Slide / screen | What to say and show |
|---|---|---|
| 0:00–0:30 | Title | Project, name, application (Juice Shop v20.3.0), local only |
| 0:30–1:15 | Why Juice Shop + dataset | real app; UCI dataset is test data, not imported; honest mapping |
| 1:15–2:00 | Strategy | pyramid, techniques (BVA/EP/DT/state/path), 4 outcome states (passed, failed, blocked, not run) |
| 2:00–3:15 | Live demo | start Juice Shop; run `python scripts\run_tests.py smoke`; then one Selenium and one Playwright test with `HEADLESS=false`; open the HTML report |
| 3:15–4:00 | Results | `reports\final\metrics.md`: execution rate, pass rate (Selenium and Playwright separately), coverage |
| 4:00–4:45 | Defects | 1–2 defects with reproduction, severity and priority reasoning; a failed test that was *not* a defect |
| 4:45–5:30 | Non-functional | k6 chart or table, axe result, compatibility browsers |
| 5:30–6:15 | Limitations | why a high pass rate ≠ defect-free; blocked/not-run items; local machine effects |
| 6:15–7:00 | Conclusion | what the evidence supports; recommendation; what you learned |

Tips: rehearse with a stopwatch; keep terminal font large; do not show passwords (they are random and redacted anyway); show real
numbers only; if something failed live, say so and show the evidence.
