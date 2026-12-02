"""Run one test suite (or several) and save HTML + JUnit reports under reports/<suite>/.

Examples:
  python scripts/run_tests.py smoke
  python scripts/run_tests.py api integration
  python scripts/run_tests.py selenium -- -k login        (everything after -- goes to pytest)
  python scripts/run_tests.py --list
This script only STARTS the tests; it never decides or prints whether the application is "good".
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PYTEST_SUITES: dict[str, list[str]] = {
    "smoke": ["tests/smoke"],
    "sanity": ["tests/sanity"],
    "unit-framework": ["tests/unit/framework"],
    "api": ["tests/api"],
    "integration": ["tests/integration", "tests/database"],
    "functional": ["tests/api", "tests/integration", "tests/acceptance", "tests/selenium", "tests/playwright"],
    "selenium": ["tests/selenium"],
    "playwright": ["tests/playwright"],
    "boundary": ["tests/boundary"],
    "equivalence": ["tests/equivalence_partitioning"],
    "decision-table": ["tests/decision_table"],
    "state-transition": ["tests/state_transition"],
    "path": ["tests/path_testing"],
    "invalid-data": ["tests/invalid_data"],
    "batch": ["tests/batch"],
    "data-quality": ["tests/data_quality"],
    "regression": ["-m", "regression", "tests"],
    "acceptance": ["tests/acceptance"],
    "accessibility": ["tests/accessibility"],
    "usability": ["tests/usability"],
    "compatibility": ["tests/compatibility"],
    "reliability": ["tests/reliability"],
    "deployment": ["tests/deployment"],
    "security": ["tests/security"],
    "performance-checks": ["tests/performance_checks"],
}
SPECIAL = {"unit": "TypeScript unit + path tests in a Juice Shop source checkout (scripts/run_unit_tests.py)",
           "mutation": "mutation check (scripts/mutation_check.py)"}
#: A sensible order for the `all` shortcut: cheap and blocking checks first.
ORDER = ["smoke", "deployment", "unit", "unit-framework", "api", "integration", "boundary", "equivalence",
         "decision-table", "state-transition", "path", "invalid-data", "security", "data-quality", "batch",
         "acceptance", "sanity", "reliability", "selenium", "playwright", "accessibility", "usability",
         "compatibility", "performance-checks", "regression"]


def run_pytest(name: str, extra: list[str]) -> int:
    folder = ROOT / "reports" / name
    folder.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-m", "pytest", *PYTEST_SUITES[name],
               f"--junitxml={folder / 'junit.xml'}", f"--html={folder / (name + '_report.html')}",
               "--self-contained-html", *extra]
    print("\n>>>", " ".join(command))
    return subprocess.run(command, cwd=ROOT).returncode


def run_special(name: str, extra: list[str]) -> int:
    script = "run_unit_tests.py" if name == "unit" else "mutation_check.py"
    command = [sys.executable, str(ROOT / "scripts" / script), *extra]
    print("\n>>>", " ".join(command))
    return subprocess.run(command, cwd=ROOT).returncode


def main() -> int:
    argv = sys.argv[1:]
    extra: list[str] = []
    if "--" in argv:
        split = argv.index("--")
        argv, extra = argv[:split], argv[split + 1:]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("suites", nargs="*", help="suite names, or 'all'")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--keep-going", action="store_true", help="with 'all': continue after a non-zero exit")
    args = parser.parse_args(argv)
    if args.list or not args.suites:
        print("pytest suites:", ", ".join(PYTEST_SUITES))
        for key, text in SPECIAL.items():
            print(f"{key:>10}: {text}")
        return 0
    names = ORDER if args.suites == ["all"] else args.suites
    unknown = [n for n in names if n not in PYTEST_SUITES and n not in SPECIAL]
    if unknown:
        print("Unknown suite(s):", ", ".join(unknown), "- use --list")
        return 2
    codes = {}
    for name in names:
        codes[name] = run_special(name, extra) if name in SPECIAL else run_pytest(name, extra)
        if codes[name] not in (0, 1, 5) and not args.keep_going and args.suites != ["all"]:
            break
    print("\nExit codes (0 = all selected tests passed, 1 = at least one failed, 5 = nothing collected, "
          "2-4 = pytest/usage problem):")
    for name, code in codes.items():
        print(f"  {name:<20} {code}")
    return 0 if all(c == 0 for c in codes.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
