"""Builds the list of PLANNED test cases by reading the test source files (nothing is executed).

Python tests : the docstring (TC-XXX-nnn | Title / Pre / Data / Steps / Expected / Basis).
TypeScript   : the `// @tc ID | scenario | data | expected` comment (+ "[finding]" in the test name).
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

from framework.config import PROJECT_ROOT

TESTS = PROJECT_ROOT / "tests"

CATEGORIES = {
    "UNIT": "Unit (Juice Shop code)", "FWK": "Framework self-test (not a Juice Shop test)",
    "API": "API", "INT": "Integration", "DB": "Database integration", "BVA": "Boundary value analysis",
    "EP": "Equivalence partitioning", "DT": "Decision table", "ST": "State transition",
    "PATH": "Path testing", "INV": "Invalid data / error guessing", "BAT": "Batch (dataset-driven)",
    "DQ": "Data quality (dataset)", "SMK": "Smoke", "SAN": "Sanity", "REG": "Regression",
    "ACC": "Acceptance", "SEL": "Selenium", "PW": "Playwright", "A11Y": "Accessibility",
    "USA": "Usability", "CMP": "Compatibility", "REL": "Reliability", "DEP": "Deployment / installation",
    "SEC": "Security-related", "PERF": "Performance checks (pytest)",
}
#: Which category groups count towards the course minimums.
SUITE_OF = {"UNIT": "unit", "PATH": "unit", "API": "api", "INT": "integration", "DB": "integration",
            "SEL": "selenium", "PW": "playwright"}


@dataclass
class Case:
    id: str
    scenario: str = ""
    pre: str = ""
    data: str = ""
    steps: str = ""
    expected: str = ""
    finding: bool = False
    source: str = ""
    code: str = field(init=False, default="")

    def __post_init__(self):
        self.code = self.id.split("-")[1]

    @property
    def category(self) -> str:
        return CATEGORIES.get(self.code, self.code)


_FIELDS = ("Pre", "Data", "Steps", "Expected", "Basis")


def _parse_docstring(doc: str) -> dict[str, str]:
    lines = [line.strip() for line in doc.strip().splitlines()]
    head = lines[0]
    parts = {"head": head}
    current = None
    for line in lines[1:]:
        match = re.match(rf"^({'|'.join(_FIELDS)}):\s*(.*)$", line)
        if match:
            current = match.group(1)
            parts[current] = match.group(2)
        elif current and line:
            parts[current] += " " + line
    return parts


def _python_cases(path: Path) -> list[Case]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    cases = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or not node.name.startswith("test_"):
            continue
        doc = ast.get_docstring(node)
        match = re.match(r"(TC-[A-Z0-9]+-\d{3})\s*\|\s*(.*)", doc or "")
        if not match:
            continue
        parts = _parse_docstring(doc)
        marks = {ast.unparse(d) for d in node.decorator_list}
        expected = parts.get("Expected", "")
        if "Basis" in parts:
            expected += f" (Basis: {parts['Basis']})"
        cases.append(Case(match.group(1), match.group(2).strip(), parts.get("Pre", ""), parts.get("Data", ""),
                          parts.get("Steps", ""), expected,
                          finding=any("mark.finding" in m for m in marks),
                          source=path.relative_to(PROJECT_ROOT).as_posix()))
    return cases


def _typescript_cases(path: Path) -> list[Case]:
    lines = path.read_text(encoding="utf-8").splitlines()
    cases = []
    for number, line in enumerate(lines):
        match = re.match(r"\s*//\s*@tc\s+(TC-[A-Z0-9]+-\d{3})\s*\|(.*)", line)
        if not match:
            continue
        fields = [f.strip() for f in match.group(2).split("|")]
        fields += [""] * (3 - len(fields))
        following = " ".join(lines[number + 1:number + 3])
        cases.append(Case(match.group(1), fields[0], "Source checkout prepared (see setup guide)", fields[1],
                          "Run the unit test with node:test", fields[2], finding="[finding]" in following,
                          source=path.relative_to(PROJECT_ROOT).as_posix()))
    return cases


def collect() -> list[Case]:
    found: dict[str, Case] = {}
    for path in sorted(TESTS.rglob("*.py")):
        for case in _python_cases(path):
            found.setdefault(case.id, case)
    for path in sorted(TESTS.rglob("*.test.ts")):
        for case in _typescript_cases(path):
            found.setdefault(case.id, case)
    return sorted(found.values(), key=lambda c: (list(CATEGORIES).index(c.code) if c.code in CATEGORIES else 99, c.id))


def duplicates() -> list[str]:
    """IDs that are declared in more than one place (should be empty)."""
    seen, dup = set(), []
    for path in sorted(TESTS.rglob("*.py")):
        for case in _python_cases(path):
            (dup if case.id in seen else seen).add(case.id) if case.id in seen else seen.add(case.id)
    for path in sorted(TESTS.rglob("*.test.ts")):
        for case in _typescript_cases(path):
            if case.id in seen:
                dup.append(case.id)
            seen.add(case.id)
    return dup
