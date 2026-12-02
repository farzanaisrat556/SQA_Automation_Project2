# Test category matrix

For every category: **Objective · Method · Test cases · Script/command · Expected behaviour · Evidence · Reporting · Limitations**.
Evidence for every category: `evidence/execution_records/run_*.json` (real outcomes) + `reports/<suite>/` HTML/JUnit.
Reporting for every category: `python scripts/generate_reports.py` → `reports/final/`. Command column assumes the project folder,
active environment and running Juice Shop (except unit/data quality).

## Core levels
| Category | Objective | Method | Cases | Command | Expected | Limitations |
|---|---|---|---|---|---|---|
| Unit | Verify real functions in isolation | node:test + tsx on a source checkout, mocks, c8 coverage | TC-UNIT-001..051 (tests/unit/juice_shop) | `run_tests.py unit` | Each function returns the documented value; `[finding]` tests encode quality expectations | Needs source checkout; covers only selected files; coverage ≠ quality |
| Framework self-test | Verify our own dataset rules | pytest on synthetic frames | TC-FWK-001..011 | `run_tests.py unit-framework` | Rules classify records correctly | Not a Juice Shop test; not counted toward the unit minimum |
| API | Verify endpoints | requests; 2 success/2 invalid/2 boundary/2 state minimum exceeded | TC-API-001..050 | `run_tests.py api` | Status codes and bodies as documented per case | Black-box; assumed schemas stated |
| Integration | Verify components together | workflow through API + read-only DB | TC-INT-001..011, TC-DB-001..006 | `run_tests.py integration` | Data consistent across components | DB tests need local file access |
| Functional | Verify features end to end | alias: API + integration + acceptance + Selenium + Playwright | see those rows | `run_tests.py functional` | as above | long run |
| Selenium | Browser verification (WebDriver) | page object, explicit waits | TC-SEL-001..013 | `run_tests.py selenium` | UI shows documented messages/states | needs Chrome/Edge/Firefox; selectors tied to v20.3.0 |
| Playwright | Same scenarios in Playwright | page object, auto-wait | TC-PW-001..017 | `run_tests.py playwright` | same as Selenium (+4 extra) | needs `playwright install` |

## Design techniques
| Category | Objective | Cases | Command | Notes |
|---|---|---|---|---|
| BVA | limits of input rules | TC-BVA-001..018 | `run_tests.py boundary` | values per `TestDesignTechniques.md`; UI-only limits checked at API as `finding` |
| EP | one value per class | TC-EP-001..005 | `run_tests.py equivalence` | |
| Decision table | rule combinations | TC-DT-001..004, TC-PW-016, TC-UNIT-036 | `run_tests.py decision-table` | |
| State transition | valid and invalid transitions | TC-ST-001..007 | `run_tests.py state-transition` | |
| Path testing | independent paths | TC-PATH-001..019 | `run_tests.py unit`, `path` | **no claim of full path coverage**; c8 numbers reported |
| Invalid data / error guessing | robustness against bad input | TC-INV-001..014 | `run_tests.py invalid-data` | 5xx on client errors reported as findings |
| Batch | volume of records via the single-record API | TC-BAT-001..006 | `run_tests.py batch` | Juice Shop has **no** bulk import: "batch" = client-side loops; blocked without prepared data |
| Data quality | quality of the UCI dataset | TC-DQ-001..014 | `run_tests.py data-quality` | tests the dataset, not Juice Shop; blocked until downloaded |

## Release checks
| Category | Objective | Cases | Command |
|---|---|---|---|
| Smoke | is the build testable | TC-SMK-001..005 | `run_tests.py smoke` |
| Sanity | narrow check after a change | TC-SAN-001..004 | `pytest tests/sanity -k basket` |
| Regression | nothing changed unexpectedly | TC-REG-001 + all `-m regression` | `create_baseline.py`, `run_tests.py regression` |
| Acceptance | user stories | TC-ACC-001..004 | `run_tests.py acceptance` |

## Non-functional
| Category | Objective | Method | Cases | Command | Limitations |
|---|---|---|---|---|---|
| Performance | response time, throughput, errors under load | k6 load/stress/soak/spike/volume + small pytest timings | performance/*, TC-PERF-001..004 | see performance/README.md | single machine, local; indicative |
| Accessibility | barriers for users with disabilities | axe-core (WCAG 2.x A/AA tags) + keyboard + structure | TC-A11Y-101..106 | `run_tests.py accessibility` | automation finds only a subset of issues; **not** a WCAG conformance claim; manual screen-reader check needed |
| Usability | ease of use | measurable checks + manual checklist (UsabilityChecklist.xlsx) | TC-USA-001..005 + UX-01..13 | `run_tests.py usability` | subjective items reported as observations with n |
| Compatibility | browsers and screen sizes | Playwright chromium/firefox/webkit; viewports 375×667, 768×1024, 1366×768; versions recorded | TC-CMP-001..004 | `run_tests.py compatibility` | WebKit on Windows is Playwright's build, not Safari |
| Reliability | repeatability and recovery | N repetitions, error burst then normal request | TC-REL-001..005 | `run_tests.py reliability` | not an MTBF estimate |
| Deployment / installation | the installed instance is complete | version, assets, seed data, dependency versions, tools | TC-DEP-001..008 | `run_tests.py deployment` | no installer exists for Juice Shop beyond npm/Docker |
| Security-related | defensive verification of access control, headers, error handling | local, own accounts, no exploitation | TC-SEC-001..017 | `run_tests.py security` | not a penetration test; functional negatives are separate (invalid data) |

## Additional categories
| Category | Where | Note |
|---|---|---|
| Error guessing | tests/invalid_data | see above |
| Exploratory | ExploratoryCharters.md | manual; no pre-filled results |
| Acceptance | tests/acceptance | student-written stories |
| Installation / configuration | TC-DEP-*, `.env`, `juice_shop_setup.md` | configuration via env vars; port change documented |
| Recovery | TC-REL-003 | recovery after error burst |
| Database | tests/database | read-only SQLite checks: registration and basket rows, stored password transformed, hash algorithm (finding), no row after failed validation, foreign-key consistency |
| API contract | TC-API-048..050 | OpenAPI schema (B2B, from swagger.yml) + assumed schemas |
| Repeated execution | TC-REL-001/002/004/005 | `RELIABILITY_REPEAT` |
| Environment | recorded in run JSON | OS, Python, browser versions, app version |
| Mutation testing | `scripts/mutation_check.py` | 8 mutants of `routes/basketItems.ts`; killed vs survived; run only on your source checkout |
| CFR | CFR_Clarification.md | **not implemented, awaiting clarification** |

## Not applicable
- **Data migration testing:** Juice Shop has no migration feature. Alternative: dataset cleaning is validated (cleaned + rejected = input) and
  database integrity is checked (TC-DB-*).
- **Cross-platform testing:** the app is tested on one OS (Windows). Alternative: cross-*browser* and viewport tests; the OS is recorded. Running
  on Linux/macOS or Docker is possible but not part of this submission.
- **Application-level batch import:** absent (see Batch).
