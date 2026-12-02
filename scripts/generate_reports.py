"""Turn REAL run records into metrics and filled reports. Invents nothing: a test case without a recorded
result stays 'NOT RUN — AWAITING USER EXECUTION'.

Inputs (all written by your own test runs):
  evidence/execution_records/run_*.json   from every pytest run (newest result per test case wins)
  reports/unit/*.xml                      JUnit file of the TypeScript unit tests
  reports/unit/coverage/coverage-summary.json   c8 coverage of the Juice Shop code under test
  reports/performance/*_summary.json      k6 summaries
Outputs in reports/final/:
  metrics.json, metrics.md, TestCases_Executed.xlsx, defect_candidates.md

Usage: python scripts/generate_reports.py
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from framework import casecatalog, workbooks  # noqa: E402
from framework.api_client import redact  # noqa: E402
from framework.casecatalog import SUITE_OF  # noqa: E402

OUT = ROOT / "reports" / "final"
PRIORITY = ["failed", "blocked", "passed", "not_run"]


def combine(outcomes: list[str]) -> str:
    """One status for a test case that has several parametrised runs."""
    for name in PRIORITY:
        if name in outcomes:
            return name
    return "not_run"


def load_pytest_runs() -> tuple[dict[str, dict], int]:
    latest: dict[str, dict] = {}
    files = sorted((ROOT / "evidence" / "execution_records").glob("run_*.json"))
    for path in files:
        run = json.loads(path.read_text(encoding="utf-8"))
        grouped: dict[str, list[dict]] = defaultdict(list)
        for row in run["results"]:
            if row["tc_id"]:
                grouped[row["tc_id"]].append(row)
        for tc_id, rows in grouped.items():
            status = combine([r["outcome"] for r in rows])
            if status == "not_run":
                continue
            bad = next((r for r in rows if r["outcome"] == status), rows[0])
            latest[tc_id] = {"status": status, "message": bad["message"], "run": path.name,
                             "evidence": sorted({e for r in rows for e in r["evidence"]}),
                             "finished": run["finished"], "parametrised": len(rows)}
    return latest, len(files)


def load_unit_junit(latest: dict[str, dict]) -> int:
    files = sorted((ROOT / "reports" / "unit").glob("juice_shop_unit_*.xml"))
    if not files:
        return 0
    root = ET.parse(files[-1]).getroot()
    for case in root.iter("testcase"):
        match = re.search(r"TC-[A-Z0-9]+-\d{3}", case.get("name", ""))
        if not match:
            continue
        failure = case.find("failure")
        error = case.find("error")
        if case.find("skipped") is not None:
            continue
        problem = failure if failure is not None else error
        latest[match.group(0)] = {
            "status": "failed" if problem is not None else "passed",
            "message": (problem.get("message", "") if problem is not None else ""),
            "run": files[-1].name, "evidence": [files[-1].relative_to(ROOT).as_posix()],
            "finished": "", "parametrised": 1}
    return len(files)


def pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


def summarise(cases, latest):
    def tally(selected):
        counts = Counter(latest.get(c.id, {}).get("status", "not_run") for c in selected)
        executed = counts["passed"] + counts["failed"]
        return {"planned": len(selected), "passed": counts["passed"], "failed": counts["failed"],
                "blocked": counts["blocked"], "not_run": counts["not_run"], "executed": executed,
                "execution_rate_pct": round(100 * executed / len(selected), 1) if selected else None,
                "pass_rate_pct": round(100 * counts["passed"] / executed, 1) if executed else None}

    by_category = {name: tally([c for c in cases if c.category == name]) for name in dict.fromkeys(c.category for c in cases)}
    by_suite = {}
    for suite in ("unit", "api", "integration", "selenium", "playwright"):
        by_suite[suite] = tally([c for c in cases if SUITE_OF.get(c.code) == suite])
    return tally(cases), by_category, by_suite


def coverage_summary():
    path = ROOT / "reports" / "unit" / "coverage" / "coverage-summary.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    total = data["total"]
    files = {Path(k).as_posix().split("/juice-shop/")[-1]: {m: v["pct"] for m, v in vals.items()}
             for k, vals in data.items() if k != "total"}
    return {"total": {m: total[m]["pct"] for m in ("lines", "statements", "functions", "branches")}, "files": files,
            "scope": "Only the Juice Shop files imported by the unit tests (see scripts/run_unit_tests.py COVERED)"}


def performance_summaries():
    rows = {}
    for path in sorted((ROOT / "reports" / "performance").glob("*_summary.json")):
        metrics = json.loads(path.read_text(encoding="utf-8"))["metrics"]
        try:
            rows[path.stem.replace("_summary", "")] = {
                "requests": metrics["http_reqs"]["values"]["count"],
                "throughput_per_s": round(metrics["http_reqs"]["values"]["rate"], 2),
                "failed_pct": round(100 * metrics["http_req_failed"]["values"]["rate"], 3),
                "avg_ms": round(metrics["http_req_duration"]["values"]["avg"], 1),
                "p95_ms": round(metrics["http_req_duration"]["values"]["p(95)"], 1),
                "max_ms": round(metrics["http_req_duration"]["values"]["max"], 1),
                "max_vus": metrics["vus_max"]["values"]["max"],
                "source": path.name}
        except KeyError:
            rows[path.stem] = {"error": "summary file has an unexpected structure", "source": path.name}
    return rows


def write_workbook(cases, latest):
    results = {}
    for case in cases:
        entry = latest.get(case.id)
        if not entry:
            continue
        status = entry["status"]
        text = str(redact(entry["message"]))[-400:].replace("\n", " ") if entry["message"] else ""
        actual = {"passed": "Automated check passed: observed behaviour matched the expected result.",
                  "failed": f"Automated check failed. {text}", "blocked": f"Could not run. {text}"}[status]
        results[case.id] = {"status": status.upper(), "actual": actual, "evidence": "; ".join(entry["evidence"]),
                            "remarks": f"Source: {entry['run']}"}
    workbooks.build_test_cases(OUT / "TestCases_Executed.xlsx", cases, results)


def write_markdown(overall, by_category, by_suite, coverage, perf, runs, unit_files):
    def row(name, t):
        return (f"| {name} | {t['planned']} | {t['executed']} | {t['passed']} | {t['failed']} | {t['blocked']} | "
                f"{t['not_run']} | {pct(t['executed'], t['planned'])} | {pct(t['passed'], t['executed'])} |")

    header = ("| Group | Planned | Executed | Passed | Failed | Blocked | Not run | Execution rate | Pass rate |\n"
              "|---|---|---|---|---|---|---|---|---|")
    lines = [f"# Execution metrics (generated {dt.datetime.now():%Y-%m-%d %H:%M})", "",
             f"Run records read: {runs} pytest run file(s), {unit_files} unit JUnit file(s).", "",
             "Execution Rate = Executed / Planned x 100. Pass Rate = Passed / (Passed + Failed) x 100. "
             "Blocked and not-run cases are reported separately and excluded from the pass rate.", "",
             "## Overall", header, row("All planned test cases", overall), "", "## Required suites (reported separately)",
             header] + [row(n.capitalize(), t) for n, t in by_suite.items()] + ["", "## By category", header]
    lines += [row(n, t) for n, t in by_category.items()]
    lines += ["", "## Code coverage"]
    if coverage:
        total = coverage["total"]
        lines += [f"Statements {total['statements']}%, branches {total['branches']}%, functions {total['functions']}%, "
                  f"lines {total['lines']}%.", f"Scope: {coverage['scope']}.", "",
                  "| File | Statements | Branches | Functions | Lines |", "|---|---|---|---|---|"]
        lines += [f"| {f} | {v['statements']}% | {v['branches']}% | {v['functions']}% | {v['lines']}% |"
                  for f, v in coverage["files"].items()]
    else:
        lines.append("No coverage data yet. Run `python scripts/run_tests.py unit`.")
    lines += ["", "## Performance (k6)"]
    if perf:
        lines += ["| Test | Requests | Throughput/s | Failed % | Avg ms | p95 ms | Max ms | Max VUs |",
                  "|---|---|---|---|---|---|---|---|"]
        for name, p in perf.items():
            lines.append(f"| {name} | {p.get('requests', '')} | {p.get('throughput_per_s', '')} | {p.get('failed_pct', '')} | "
                         f"{p.get('avg_ms', '')} | {p.get('p95_ms', '')} | {p.get('max_ms', '')} | {p.get('max_vus', '')} |")
    else:
        lines.append("No k6 summaries yet (see performance/README.md).")
    lines += ["", "## Reading these numbers",
              "- A high pass rate does not mean the application is defect-free: tests only check what they were "
              "written to check, with the data they use, in one environment.",
              "- Tests marked `finding` express a quality or security requirement; a failure there is a candidate "
              "defect that must be reproduced manually before it goes in the defect register.",
              "- Framework self-tests (FWK) and data-quality tests (DQ) check this project's tools and the "
              "dataset, not Juice Shop."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "metrics.md").write_text("\n".join(lines), encoding="utf-8")


def write_candidates(cases, latest):
    failed = [c for c in cases if latest.get(c.id, {}).get("status") == "failed"]
    lines = ["# Failed test cases = defect CANDIDATES", "",
             "Reproduce each one manually, decide whether it is a real defect, then enter it in "
             "documentation/DefectRegister.xlsx with your own severity and priority reasoning.", ""]
    if not failed:
        lines.append("No failed test case is recorded.")
    for case in failed:
        entry = latest[case.id]
        kind = "finding probe (requirement-based expectation)" if case.finding else "regular check"
        lines += [f"## {case.id} - {case.scenario}", f"- Type: {kind}", f"- Expected: {case.expected}",
                  f"- Recorded message: `{str(redact(entry['message']))[-300:]}`".replace("\n", " "),
                  f"- Evidence: {', '.join(entry['evidence']) or 'none recorded'}", ""]
    (OUT / "defect_candidates.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    cases = casecatalog.collect()
    latest, runs = load_pytest_runs()
    unit_files = load_unit_junit(latest)
    overall, by_category, by_suite = summarise(cases, latest)
    coverage, perf = coverage_summary(), performance_summaries()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps(
        {"generated": dt.datetime.now().isoformat(timespec="seconds"), "overall": overall, "by_suite": by_suite,
         "by_category": by_category, "coverage": coverage, "performance": perf}, indent=2), encoding="utf-8")
    write_markdown(overall, by_category, by_suite, coverage, perf, runs, unit_files)
    write_workbook(cases, latest)
    write_candidates(cases, latest)
    print(f"Planned {overall['planned']}, executed {overall['executed']}, passed {overall['passed']}, "
          f"failed {overall['failed']}, blocked {overall['blocked']}, not run {overall['not_run']}")
    print(f"Reports written to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
