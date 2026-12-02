# SQA Automation Project: OWASP Juice Shop

An MSc-level Software Quality Assurance project that tests the real **OWASP Juice Shop** web shop with
automated and manual techniques: unit, API, integration, browser (Selenium and Playwright), design-technique
suites (boundary, equivalence, decision table, state transition, path), smoke/sanity/regression, data quality,
batch, performance (k6), accessibility, usability, compatibility, reliability, deployment and security-related checks.

> **Status of this package.** All code, data pipelines, test cases and documents were written and statically
> checked (syntax, imports, structure, selector and endpoint review against the Juice Shop source). **No test suite has
> been executed by the author of this package.** Every result you will see in `reports/` and `evidence/` comes from
> your own runs. Until you run something, its status is `NOT RUN — AWAITING USER EXECUTION`.

## 1. Application under test

| Item | Value |
|---|---|
| Application | OWASP Juice Shop (deliberately vulnerable web shop, Angular front end, Node/Express/SQLite back end) |
| Repository | https://github.com/juice-shop/juice-shop |
| Version used | **v20.3.0**, commit `f189f521266f42c6bd05884468292000cee852ed` |
| Licence | MIT |
| Where tests run | Your **local** instance only, `http://127.0.0.1:3000` |

The application is not modified and its source is not copied into this project. Juice Shop contains intentional
security weaknesses; this project reports them neutrally as *candidate defects*.

## 2. Dataset

**UCI Online Retail** (https://archive.ics.uci.edu/dataset/352/online+retail): 541,909 invoice lines, licence CC BY 4.0.
It is not part of Juice Shop and Juice Shop cannot import it. It is used honestly as a source of realistic *test
data values* (product descriptions → search terms and comments, countries → address country, quantities → basket
quantity patterns) and for a dataset data-quality analysis. Details: `dataset/README.md`,
`documentation/DatasetDocumentation.md`.

## 3. Folder architecture

```
README.md  requirements.txt  pytest.ini  .env.example  conftest.py
application/    how to install and start Juice Shop locally
dataset/        data documentation; raw/processed/analysis are filled by scripts/prepare_dataset.py
framework/      shared code: configuration, API client, test data factory, accounts, page objects, dataset rules
tests/
  unit/juice_shop/          TypeScript unit + path tests of real Juice Shop functions (+ framework self-tests in unit/framework)
  api/ integration/ database/ boundary/ equivalence_partitioning/ decision_table/ state_transition/
  path_testing/ invalid_data/ batch/ data_quality/ smoke/ sanity/ regression/ acceptance/
  selenium/ playwright/     browser scenarios (comparable)
  accessibility/ usability/ compatibility/ reliability/ deployment/ security/ performance_checks/
performance/    k6 scripts: load, stress, soak, volume, spike (+ lib)
scripts/        setup, runners, dataset pipeline, report generation, PDF and ZIP builders, mutation check
documentation/  TestPlan, TestStrategy, TestDesignTechniques, TestCases.xlsx, DefectRegister.xlsx, FinalReport template, ...
reports/        created by your runs (HTML, JUnit, coverage, k6, final metrics)
evidence/       created by your runs (screenshots, logs, execution records)
```

## 4. Dependencies

Python 3.12 to 3.14 (Windows tested package availability for 3.14), Node.js 22–26 (Juice Shop needs it), Git, k6,
and the packages in `requirements.txt`. Browsers: Chrome (Selenium) and Playwright's Chromium/Firefox/WebKit.

## 5. Setup (Windows, PowerShell, VS Code terminal, project folder)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_environment.ps1
```

This reuses an existing `.venv` (it never deletes one), installs the packages, installs the Playwright browsers and
creates `.env` from `.env.example`. Then install and start Juice Shop: `application/juice_shop_setup.md`.
Activate the environment in each new terminal: `.\.venv\Scripts\Activate.ps1`.

Prepare the dataset (downloads from the official UCI site, analyses, cleans a copy, derives test data):

```powershell
python scripts\prepare_dataset.py all
```

## 6. Run the tests

All commands run from the project folder with the environment active and Juice Shop running (except where noted).
`python scripts\run_tests.py --list` shows every suite name. Reports go to `reports\<suite>\`.

| Category | Command |
|---|---|
| Smoke | `python scripts\run_tests.py smoke` |
| Sanity (one area) | `python -m pytest tests\sanity -k auth` |
| Unit (Juice Shop TypeScript, with coverage; needs the source checkout) | `python scripts\run_tests.py unit` |
| Framework self-tests | `python scripts\run_tests.py unit-framework` |
| API | `python scripts\run_tests.py api` |
| Integration (+ database) | `python scripts\run_tests.py integration` |
| Functional (API + integration + acceptance + both browser suites) | `python scripts\run_tests.py functional` |
| Selenium | `python scripts\run_tests.py selenium` |
| Playwright | `python scripts\run_tests.py playwright` |
| Boundary / Equivalence / Decision table / State transition | `... boundary` / `equivalence` / `decision-table` / `state-transition` |
| Path testing | `python scripts\run_tests.py path` (API paths) and `unit` (code paths with coverage) |
| Invalid data / error guessing | `python scripts\run_tests.py invalid-data` |
| Batch | `python scripts\run_tests.py batch` |
| Data quality | `python scripts\run_tests.py data-quality` |
| Regression | `python scripts\create_baseline.py` once, then `python scripts\run_tests.py regression` |
| Acceptance | `python scripts\run_tests.py acceptance` |
| Accessibility / Usability / Compatibility | `... accessibility` / `usability` / `compatibility` |
| Reliability / Deployment / Security-related | `... reliability` / `deployment` / `security` |
| Response-time checks (pytest) | `python scripts\run_tests.py performance-checks` |
| Performance (k6) | `k6 run performance\load\load.js` (see `performance\README.md`) |
| Mutation check | `python scripts\run_tests.py mutation` |
| Everything | `powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tests.ps1` |

## 7. Reports and metrics

```powershell
python scripts\generate_reports.py
```

Writes `reports\final\metrics.md/json` (execution rate, pass rate, blocked and not-run kept separate, per category and
per required suite, coverage, k6 numbers), `TestCases_Executed.xlsx` (filled copy of the test-case register from your real
results) and `defect_candidates.md`. `documentation\TestCases.xlsx` stays the unexecuted plan.
Turn Markdown into PDF with `python scripts\make_pdf.py documentation\TestPlan.md documentation\TestPlan.pdf`.
Build the assignment ZIP with `python scripts\package_submission.py --student-id <your id>`.

Metrics: **Execution Rate** = Executed / Planned × 100. **Pass Rate** = Passed / (Passed + Failed) × 100.

## 8. Important notes and limitations

- **Local only.** The framework refuses any target except localhost unless you explicitly authorise a host
  (`SQA_AUTHORIZED_HOST`). Never run load, stress or security tests against a public Juice Shop.
- **Restart Juice Shop before a full run.** Tests create accounts, baskets and orders; stock is limited and a restart resets it.
  Tests that need unavailable data report *BLOCKED*, not *passed*.
- **`finding` tests.** They state a requirement (e.g. "server-side validation matches the form") that source review
  suggests might not be met. A failure is a *candidate defect* to reproduce manually, not a verdict.
- **A high pass rate does not mean defect-free software.** Tests only check what they were written to check.
- **Passwords and tokens** are random per run and redacted from logs. Playwright traces (off by default) contain typed
  text; review before submitting.
- Cross-platform and data-migration testing do not apply (see `documentation/CategoryMatrix.md`).
- **CFR testing** is intentionally not implemented because the term is ambiguous: see `documentation/CFR_Clarification.md`.
- Third-party code: axe-core 4.12.0 (MPL-2.0) is vendored in `tests/accessibility/vendor/`.

## 9. Documentation index

`documentation/` TestPlan.md, TestStrategy.md, TestDesignTechniques.md, CategoryMatrix.md, TestCases.xlsx,
DefectRegister.xlsx, UsabilityChecklist.xlsx, ExploratoryCharters.md, DatasetDocumentation.md, FinalReport.md,
PresentationOutline.md, CFR_Clarification.md.
