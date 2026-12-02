"""Excel workbooks: test-case register, defect register, usability checklist."""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from framework.casecatalog import Case

NOT_RUN = "NOT RUN — AWAITING USER EXECUTION"
CASE_COLUMNS = ["Test Case ID", "Category", "Scenario", "Preconditions", "Test Data", "Steps",
                "Expected Result", "Actual Result", "Status", "Evidence", "Remarks"]
DEFECT_COLUMNS = ["Defect ID", "Summary", "Description", "Environment", "Preconditions", "Steps to Reproduce",
                  "Expected Result", "Actual Result", "Severity", "Priority", "Evidence", "Status", "Retest Notes"]
STATUS_COLOURS = {"PASSED": "C6EFCE", "FAILED": "FFC7CE", "BLOCKED": "FFEB9C", NOT_RUN: "E7E6E6"}


def _style(sheet, widths: list[int]):
    for index, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="305496")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    sheet.freeze_panes = "B2"
    sheet.auto_filter.ref = sheet.dimensions


def build_test_cases(path: Path, cases: list[Case], results: dict[str, dict] | None = None):
    """results: {tc_id: {status, actual, evidence}}; when None every case is NOT RUN."""
    results = results or {}
    book = Workbook()
    sheet = book.active
    sheet.title = "Test Cases"
    sheet.append(CASE_COLUMNS)
    for case in cases:
        result = results.get(case.id, {})
        remark = ("Finding probe: expectation comes from a quality/security requirement; a FAILED result is a "
                  "CANDIDATE defect to reproduce manually." if case.finding else "")
        sheet.append([case.id, case.category, case.scenario, case.pre, case.data, case.steps, case.expected,
                      result.get("actual", ""), result.get("status", NOT_RUN), result.get("evidence", ""),
                      (remark + " " + result.get("remarks", "")).strip()])
        colour = STATUS_COLOURS.get(sheet.cell(sheet.max_row, 9).value)
        if colour:
            sheet.cell(sheet.max_row, 9).fill = PatternFill("solid", fgColor=colour)
    _style(sheet, [14, 24, 36, 30, 30, 36, 40, 36, 20, 34, 40])
    notes = book.create_sheet("How to read")
    for line in [
        "Status values: PASSED, FAILED, BLOCKED (could not start: app/tool/data missing), "
        f"'{NOT_RUN}'.",
        "Blocked and not-run cases are counted separately and are NOT counted as passed or failed.",
        "Execution Rate = Executed / Planned x 100, Pass Rate = Passed / (Passed + Failed) x 100.",
        "Actual Result and Evidence are filled only by scripts/generate_reports.py from real run records.",
        "This file (TestCases.xlsx) is the unexecuted plan. The filled copy is reports/final/TestCases_Executed.xlsx.",
    ]:
        notes.append([line])
    notes.column_dimensions["A"].width = 120
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


def build_defect_register(path: Path, rows: list[list] | None = None):
    book = Workbook()
    sheet = book.active
    sheet.title = "Defect Register"
    sheet.append(DEFECT_COLUMNS)
    for row in rows or []:
        sheet.append(row)
    _style(sheet, [12, 36, 40, 30, 28, 40, 34, 34, 12, 12, 30, 14, 30])
    guide = book.create_sheet("Severity and priority")
    for row in [
        ["Severity (impact on the system)", "Meaning"],
        ["Critical", "Data loss, security breach of other users' data, or the main purchase flow is impossible"],
        ["High", "Major feature wrong or unusable, no reasonable workaround"],
        ["Medium", "Feature partly wrong, workaround exists"],
        ["Low", "Cosmetic or minor wording/consistency issue"],
        ["", ""],
        ["Priority (order of fixing)", "Meaning"],
        ["P1", "Fix immediately / blocks release"],
        ["P2", "Fix in the current cycle"],
        ["P3", "Fix when convenient"],
        ["", ""],
        ["Rule", "Only enter defects you reproduced yourself. A failed [finding] test is a candidate until you "
                 "reproduce it manually and write down why you chose this severity and priority."],
    ]:
        guide.append(row)
    guide.column_dimensions["A"].width = 34
    guide.column_dimensions["B"].width = 100
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


USABILITY_ITEMS = [
    ("Learnability", "Can a first-time visitor find the search box within 10 seconds?", "Time with a stopwatch, 3 people"),
    ("Learnability", "Can a first-time visitor add a product to the basket without help?", "Observe; note hesitations"),
    ("Efficiency", "How many clicks from the home page to a placed order?", "Count clicks (target <= 15, our assumption)"),
    ("Efficiency", "Is the checkout order (address, delivery, payment, review) logical?", "Walk through; note surprises"),
    ("Error prevention", "Are buttons disabled until the form is valid?", "Login, register, contact forms"),
    ("Error messages", "Does every error say what happened and what to do?", "Trigger 5 different errors; list wording"),
    ("Consistency", "Do similar screens (address, payment) use the same layout and button names?", "Compare screenshots"),
    ("Consistency", "Does the password counter match the stated rule (5-40 vs /20)?", "Registration page"),
    ("Feedback", "Does the shop confirm each action (added to basket, order placed)?", "Note the message and its duration"),
    ("Readability", "Is the text size and contrast readable at 100% zoom?", "Check with a contrast tool, record ratio"),
    ("Mobile", "Is the shop usable at 375 px width?", "Use browser device mode"),
    ("Help", "Is there guidance for what to do after an empty search?", "Search for nonsense"),
    ("Satisfaction", "Ask 3 classmates for a 1-5 rating after one task", "Record raw ratings, state n=3 (anecdotal)"),
]


def build_usability_checklist(path: Path):
    book = Workbook()
    sheet = book.active
    sheet.title = "Usability checklist"
    sheet.append(["ID", "Heuristic", "Question", "How to measure", "Observed (fill in)", "Rating 1-5", "Evidence", "Tester", "Date"])
    for number, (area, question, how) in enumerate(USABILITY_ITEMS, 1):
        sheet.append([f"UX-{number:02d}", area, question, how, "", "", "", "", ""])
    _style(sheet, [8, 18, 60, 44, 36, 10, 28, 14, 12])
    note = book.create_sheet("Note")
    note.append(["Ratings and opinions are subjective. Report them as observations with the number of people, not as measured facts."])
    note.column_dimensions["A"].width = 120
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)
