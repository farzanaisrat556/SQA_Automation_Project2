# Final Report: SQA of OWASP Juice Shop v20.3.0

Student: [name, ID] · Course: [course] · Date: [date]
*Template: replace every [bracket] with your own findings from `reports/final/metrics.md`, `TestCases_Executed.xlsx` and your defect
register. Do not copy numbers from anywhere else. Target length 5–8 pages without appendices. Never paste passwords, tokens or card numbers.*

## 1. Executive summary
[3–5 sentences: what was tested, how many test cases executed, pass rate, number of defects by severity, the most important finding, main limitation.]

## 2. Application under test
OWASP Juice Shop v20.3.0 (commit f189f52…), run locally on [OS, Node version]. Why chosen: real, complete, open-source shop that is safe to test locally.

## 3. Dataset
UCI Online Retail (CC BY 4.0). [Real figures from `dataset/analysis/quality_report.md`: rows, duplicates, cancellations, missing values.] How used and why it is
not imported into Juice Shop: see DatasetDocumentation.md.

## 4. Test strategy and methodology
[One paragraph + the table of levels from TestStrategy.md: unit, API, integration, browser, non-functional; techniques EP, BVA, decision table, state transition, path.]

## 5. Coverage
| Requirement | Planned | Evidence |
|---|---|---|
| Unit ≥ 8 | [n] | TC-UNIT-… |
| API ≥ 8 (2 success, 2 invalid, 2 boundary, 2 error/state) | [n] | TC-API-… |
| Integration ≥ 4 | [n] | TC-INT-… |
| Selenium ≥ 5 (+/-; 2 multi-step) | [n] | TC-SEL-… |
| Playwright ≥ 5 | [n] | TC-PW-… |
| Non-functional ≥ 4 checks, ≥ 2 attributes | [n] | performance, accessibility, … |
Code coverage (c8, files under test only): [statements/branches/functions/lines from metrics.md].

## 6. Execution summary
| Suite | Planned | Executed | Passed | Failed | Blocked | Not run | Execution rate | Pass rate |
|---|---|---|---|---|---|---|---|---|
| Unit | | | | | | | | |
| API | | | | | | | | |
| Integration | | | | | | | | |
| Selenium | | | | | | | | |
| Playwright | | | | | | | | |
Selenium and Playwright are reported separately. Explain every blocked or not-run item.

## 7. Defect analysis
| Severity | P1 | P2 | P3 | Total |
|---|---|---|---|---|
| Critical | | | | |
| High | | | | |
| Medium | | | | |
| Low | | | | |
For the most important defects: summary, steps, expected/actual, **why this severity, why this priority**, evidence file.
Say which failed tests were *not* defects (test problem, environment, stock exhausted).

## 8. Performance results
[k6 table from metrics.md: requests, throughput, error %, p95, VUs per scenario; machine details; interpretation; limits.]

## 9. Other non-functional results
Accessibility [axe violations by rule and impact; keyboard results; no conformance claim]; usability [measured items + manual checklist observations, n]; compatibility
[browsers + versions, viewports]; reliability [repeat count and outcome]; deployment [version check, tools]; security-related [which findings, framed as candidates verified manually].

## 10. Quality evaluation
[Your judgement: for each quality attribute, what the evidence supports and what it does not. Be specific.]

## 11. Limitations
- A high pass rate does **not** mean the software is defect-free: tests only check what was written, with the data used, on one version and one machine; untested paths and unknown risks remain.
- Execution rate shows how much of the plan ran, not how much of the product was covered.
- `finding` tests reflect requirements inferred from the UI/source/good practice; verify each manually.
- Performance on a shared laptop is indicative only. Automated accessibility checks find only some issues.
- [Anything that was blocked, flaky or not executed.]

## 12. Recommendations
[Prioritised list tied to defects and evidence; process suggestions such as server-side validation matching UI rules.]

## 13. Conclusion
[Short, evidence-based conclusion.]

## Appendices
A. Test case register (TestCases_Executed.xlsx) · B. Defect register · C. Environment record · D. Selected screenshots · E. Commands used
