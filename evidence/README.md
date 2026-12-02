Evidence folders are filled by your own test runs:

- `screenshots/` one PNG per browser test (`SCREENSHOTS=all`) or per failed test (`SCREENSHOTS=failure`)
- `logs/` redacted HTTP exchanges of failed API tests and axe-core results
- `execution_records/` one JSON per pytest run (real outcomes, durations, environment, browser versions)
- `traces/` Playwright traces if `PLAYWRIGHT_TRACE=true` (contain typed text: check before submitting)

Passwords, tokens and card numbers are redacted by the framework (`framework/api_client.py: redact`). Check files
yourself before you submit them.
