"""Create the UNEXECUTED planning workbooks from the test source files (nothing is run).

  documentation/TestCases.xlsx          all planned test cases, status 'NOT RUN - AWAITING USER EXECUTION'
  documentation/DefectRegister.xlsx     empty register with the required columns
  documentation/UsabilityChecklist.xlsx manual usability checklist
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from framework import casecatalog, workbooks  # noqa: E402

if __name__ == "__main__":
    docs = ROOT / "documentation"
    cases = casecatalog.collect()
    workbooks.build_test_cases(docs / "TestCases.xlsx", cases)
    workbooks.build_defect_register(docs / "DefectRegister.xlsx")
    workbooks.build_usability_checklist(docs / "UsabilityChecklist.xlsx")
    print(f"Wrote {len(cases)} planned test cases and 2 other workbooks to {docs}")
