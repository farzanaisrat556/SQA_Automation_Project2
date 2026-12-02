# Test Plan: OWASP Juice Shop v20.3.0

Document status: plan written before execution. Results are not part of this plan (see FinalReport).

## 1. Objectives
1. Show, with automated and manual evidence, how well Juice Shop v20.3.0 behaves functionally and non-functionally.
2. Cover the assignment minimums: unit ≥ 8, API ≥ 8, integration ≥ 4, Selenium ≥ 5, Playwright ≥ 5, non-functional ≥ 4 checks over ≥ 2 attributes.
3. Apply recognised test-design techniques (EP, BVA, decision tables, state transition, path) to real rules found in the source.
4. Produce honest metrics, coverage, a defect register with severity/priority reasoning, and a final report.

## 2. Application under test
OWASP Juice Shop v20.3.0 (commit `f189f521266f42c6bd05884468292000cee852ed`): Angular front end, Express REST API, SQLite
database, MongoDB-like in-memory collection for reviews/orders. Chosen because it is a real, open-source, complete shop (accounts,
catalogue, search, basket, checkout, feedback, reviews) that can run locally without risk to anyone. It deliberately contains
vulnerabilities, so security-related findings are expected and are reported neutrally.

## 3. Scope
**In scope:** registration/login/password change, catalogue and search, basket, addresses, cards, checkout and orders, feedback,
product reviews, REST/API behaviour, UI flows, usability/accessibility/compatibility of key pages, response times on localhost,
installation/deployment checks, defensive security-related checks with own test accounts.
**Out of scope:** the Juice Shop "challenge" mechanics and score board, hacking exercises, real payment, OAuth/Google login,
blockchain/NFT/web3 features, chatbot, admin and accounting areas, any public or third-party deployment, denial-of-service beyond the
small local load profiles, and modifying application source.

## 4. Test environment
Windows 10/11, VS Code, PowerShell; Python 3.12–3.14 virtual environment; Node.js 22–26; local Juice Shop at
`http://127.0.0.1:3000`; Chrome (Selenium), Chromium/Firefox/WebKit (Playwright). Versions of OS, Python, browsers and Juice Shop are
recorded automatically in every `evidence/execution_records/run_*.json`. The framework refuses non-local targets.

## 5. Strategy and test types
See `TestStrategy.md` and `CategoryMatrix.md`. Summary of planned test cases (counted from the source files by `scripts/build_workbooks.py`):

| Group | Planned cases |
|---|---|
| Unit (TypeScript, real Juice Shop functions) | 51 (+ 19 path-testing cases of which 14 at unit level) |
| API | 50 |
| Integration (+ database) | 11 + 6 |
| Selenium / Playwright | 13 / 17 |
| BVA / EP / Decision table / State transition | 18 / 5 / 4 / 7 |
| Invalid data, Batch, Data quality | 14 / 6 / 14 |
| Smoke / Sanity / Regression / Acceptance | 5 / 4 / 1 (baseline compare, 6 parametrised checks) / 4 |
| Accessibility / Usability / Compatibility | 6 / 5 / 4 |
| Reliability / Deployment / Security-related / Pytest timing | 5 / 8 / 17 / 4 |
| Framework self-tests (not counted for Juice Shop) | 11 |

Performance (k6): load, stress, soak, spike, volume scripts. Manual: exploratory charters, usability checklist.

## 6. Tools
pytest 9.2, pytest-html, pytest-cov, requests, Selenium 4.54, Playwright 1.65, pandas, openpyxl, k6, axe-core 4.12.0,
Node `node:test` + tsx + c8 (unit tests and coverage of the TypeScript code), reportlab (PDF). Chosen because they are mainstream and
free; Selenium and Playwright are both required and give comparable scenarios.

## 7. Test data
Generated at run time (unique e-mails, random passwords, dummy card 4111…); UCI Online Retail for realistic text, country and
quantity values (see DatasetDocumentation.md). No real personal data and no committed credentials.

## 8. Roles
One student executes, analyses and reports. The supervisor reviews deliverables.

## 9. Schedule (suggested)
Day 1 setup and smoke; day 2 unit/API/integration; day 3 design-technique suites; day 4 browser suites; day 5 non-functional;
day 6 defect analysis; day 7 report and video.

## 10. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Stock or data used up by earlier runs → false failures | restart Juice Shop before runs; such tests report BLOCKED, never pass |
| UI selectors change with another version | pinned v20.3.0; `TC-DEP-001` checks the version |
| Browser timing flakiness | explicit waits only; repeat failed tests (`--lf`) and record flakiness |
| Local machine load distorts performance | small defaults; note machine details; indicative results only |
| Security checks interpreted as attacks | defensive checks on own accounts, local only, no exploitation |
| Dataset download blocked | manual download instructions in `dataset/raw/README.md` |
| Misreading a pass rate as quality | report explains limits (section 12 of the final report) |

## 11. Entry and exit criteria
**Entry:** Juice Shop v20.3.0 reachable locally; smoke suite has no blocked/failed essential check; dependencies installed; fresh restart.
**Exit:** all planned suites executed or consciously marked blocked with reason; execution rate and pass rate computed; every failure
analysed (defect, test problem or environment); defect register complete with severity/priority reasoning; evidence stored; report finished.
(Not required: 100 % pass, because findings are expected.)

## 12. Deliverables
README, requirements, test code, TestCases.xlsx, execution records, HTML/JUnit reports, coverage report, k6 summaries,
DefectRegister.xlsx, metrics (`reports/final`), TestPlan.pdf, FinalReport.pdf, 5–7 minute video, submission ZIP.

## 13. Metrics
Execution Rate = Executed / Planned × 100; Pass Rate = Passed / (Passed + Failed) × 100; blocked and not run reported separately;
defects by severity and priority; code coverage of the unit-tested Juice Shop files (c8).
