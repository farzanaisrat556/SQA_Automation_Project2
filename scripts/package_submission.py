"""Build StudentID_SQA_Project.zip in the layout required by the assignment.

  python scripts/package_submission.py --student-id 2024123

Layout: README.md, TestPlan.pdf, requirements.txt, tests/, non_functional/, test-results/,
        defect-register.xlsx, evidence/, FinalReport.pdf (+ framework/, conftest.py, pytest.ini, scripts/,
        dataset docs and performance/ so the tests can run).
Never included: .venv, .env, caches, Playwright traces (they hold typed test passwords unless you add
--include-traces after checking), the private beginner guide.
Create TestPlan.pdf and FinalReport.pdf first (scripts/make_pdf.py). Missing items are listed, not invented.
"""
from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NON_FUNCTIONAL = ["accessibility", "usability", "compatibility", "reliability", "deployment", "security",
                  "performance_checks"]
SKIP_PARTS = {".venv", "__pycache__", ".pytest_cache", "node_modules", ".git", "htmlcov"}


def wanted(path: Path) -> bool:
    return not (SKIP_PARTS & set(path.parts)) and path.suffix != ".pyc" and path.name != ".env"


def add_tree(archive, source: Path, target: str, skip=lambda p: False):
    for path in sorted(source.rglob("*")):
        if path.is_file() and wanted(path.relative_to(source)) and not skip(path):
            archive.write(path, f"{target}/{path.relative_to(source).as_posix()}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--student-id", required=True)
    parser.add_argument("--include-traces", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[\w-]+", args.student_id):
        raise SystemExit("student id may only contain letters, digits, - and _")
    name = f"{args.student_id}_SQA_Project"
    out = ROOT / "dist" / f"{name}.zip"
    out.parent.mkdir(exist_ok=True)
    missing = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        def single(source: Path, target: str):
            if source.exists():
                z.write(source, f"{name}/{target}")
            else:
                missing.append(target)

        single(ROOT / "README.md", "README.md")
        single(ROOT / "documentation" / "TestPlan.pdf", "TestPlan.pdf")
        single(ROOT / "documentation" / "FinalReport.pdf", "FinalReport.pdf")
        single(ROOT / "requirements.txt", "requirements.txt")
        single(ROOT / "documentation" / "DefectRegister.xlsx", "defect-register.xlsx")
        add_tree(z, ROOT / "tests", f"{name}/tests", skip=lambda p: p.relative_to(ROOT / "tests").parts[0] in NON_FUNCTIONAL)
        for folder in NON_FUNCTIONAL:
            add_tree(z, ROOT / "tests" / folder, f"{name}/non_functional/{folder}")
        add_tree(z, ROOT / "performance", f"{name}/non_functional/performance")
        add_tree(z, ROOT / "reports", f"{name}/test-results")
        add_tree(z, ROOT / "evidence", f"{name}/evidence",
                 skip=lambda p: (not args.include_traces) and "traces" in p.relative_to(ROOT / "evidence").parts)
        for folder in ("framework", "scripts", "application", "dataset", "config", "documentation"):
            if (ROOT / folder).exists():
                add_tree(z, ROOT / folder, f"{name}/{folder}",
                         skip=lambda p, f=folder: f == "dataset" and p.name != "README.md" and (
                             "raw" in p.parts or "processed" in p.parts))
        for item in ("conftest.py", ".env.example"):
            single(ROOT / item, item)
        ini = (ROOT / "pytest.ini").read_text(encoding="utf-8").replace("testpaths = tests", "testpaths = tests non_functional")
        z.writestr(f"{name}/pytest.ini", ini)
    print(f"Wrote {out}")
    if missing:
        print("NOT included because they do not exist yet:", ", ".join(missing))
    print("Before submitting: open the ZIP and check that no password/token appears in reports or evidence. "
          "The raw/processed dataset files are left out on purpose (re-create them with scripts/prepare_dataset.py).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
