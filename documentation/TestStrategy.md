# Test Strategy

## 1. Principles
- **Real application, real source.** Expectations come from the Juice Shop source code and UI of v20.3.0 (e.g. address mobile range
  `1000000..9999999999` in `models/address.ts`), not from invention.
- **Test pyramid.** Many fast unit and API checks, fewer integration checks, a limited number of slow browser scenarios.
- **Independent tests.** Every test creates its own account; no test depends on another.
- **Honest outcomes.** Passed, Failed, Blocked (could not run) and Not run are four different states.
- **Findings vs regular checks.** A test marked `finding` encodes a requirement the source suggests is unmet. Failing is informative
  (candidate defect) and is verified manually before reporting.
- **Safety.** Local target only; no exploitation; no destructive actions beyond data created by the tests themselves.

## 2. Levels
| Level | Approach |
|---|---|
| Unit | TypeScript `node:test` inside a source checkout; real functions of `lib/insecurity.ts`, `lib/utils.ts`, `routes/*`; mocks (`mock.method`) replace the database and Express objects; c8 coverage; path coverage of `quantityCheck` |
| API | `requests`; positive, invalid, boundary, error/state; documented endpoint, method, data, expected; contract tests (OpenAPI schema from `swagger.yml`, plus stated assumption schemas) |
| Integration | multi-component workflows through the real API and database (registration → basket → checkout → order history → wallet), read-only SQLite checks |
| Browser | Selenium (WebDriver) and Playwright with the same scenarios (`TC-SEL-nnn` ↔ `TC-PW-nnn`): login, registration, search, basket multi-step, checkout multi-step, feedback, guarded page, logout; Playwright adds address creation, purchase limit message, decision table, product review |
| System/acceptance | user-story tests; smoke/sanity/regression |
| Non-functional | performance (k6 + pytest timing), accessibility (axe-core + keyboard), usability (measurable checks + manual checklist), compatibility, reliability, deployment, security-related |

## 3. Design techniques
Detailed in `TestDesignTechniques.md`: EP, BVA, decision tables, state transition, path testing, error guessing, exploratory charters.

## 4. Smoke / sanity / regression definitions used
- **Smoke:** 5 broad availability checks; run first; stop if they fail.
- **Sanity:** narrow checks for one area (auth, search, basket, checkout) after a change there.
- **Regression:** the whole set of stable checks (`-m regression`) plus a baseline comparison of catalogue, delivery methods, status codes.

## 5. Automation framework
`conftest.py` provides the API client fixture (skips as BLOCKED if the app is down), disposable customers, redacted HTTP logging
and a JSON execution record per run. Page objects in `framework/ui/` keep selectors in one place per browser tool.
Waits are explicit (WebDriverWait, Playwright auto-wait/expect); there are no fixed sleeps.

## 6. Entry/exit, defects, metrics
As in `TestPlan.md`. Defects: ID, summary, reproduction, severity (impact) and priority (urgency) with written reasoning.

## 7. Assumptions
- A usability step budget (≤ 5 checkout pages) and response-time thresholds (p95 ≤ 1000 ms, page load ≤ 5 s) are our own
  assumptions for a local development machine; Juice Shop publishes no such requirement.
- Acceptance stories are written by the student, not by a real customer.
- Expectations in `finding` tests come from general good practice (OWASP ASVS/API Top 10 ideas) and from consistency between
  UI and server rules.

## 8. Limitations
Tests cover a sample of behaviour; passing tests do not prove absence of defects. Only English UI, one operating system, one
version. Accessibility automation finds only a subset of WCAG problems. Performance numbers depend on the laptop.
