"""Convert a simple Markdown file (headings, paragraphs, bullets, tables, code blocks) to PDF with reportlab.

Usage: python scripts/make_pdf.py documentation/TestPlan.md documentation/TestPlan.pdf
Used for TestPlan.pdf and FinalReport.pdf. Only plain Markdown is supported (no images).
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (ListFlowable, ListItem, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

STYLES = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=STYLES["BodyText"], fontSize=9.5, leading=13, alignment=TA_LEFT)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8, leading=10)
CODE = ParagraphStyle("code", parent=STYLES["Code"], fontSize=8, leading=10, backColor=colors.whitesmoke)
HEADS = {1: ParagraphStyle("h1", parent=STYLES["Heading1"], fontSize=18, spaceAfter=8),
         2: ParagraphStyle("h2", parent=STYLES["Heading2"], fontSize=13.5, spaceBefore=10, spaceAfter=4),
         3: ParagraphStyle("h3", parent=STYLES["Heading3"], fontSize=11, spaceBefore=6, spaceAfter=3)}


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", text)
    return re.sub(r"`([^`]+)`", r"<font face='Courier'>\1</font>", text)


def table(rows: list[list[str]], width: float):
    columns = max(len(r) for r in rows)
    data = [[Paragraph(inline(c), CELL) for c in r + [""] * (columns - len(r))] for r in rows]
    t = Table(data, colWidths=[width / columns] * columns, repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t


def convert(source: Path, target: Path):
    doc = SimpleDocTemplate(str(target), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=1.8 * cm, title=source.stem, author="SQA student project")
    width = A4[0] - 4 * cm
    flow, lines, i = [], source.read_text(encoding="utf-8").splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            flow.append(Preformatted("\n".join(block), CODE))
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            flow.append(table(rows, width))
            flow.append(Spacer(1, 6))
            continue
        elif re.match(r"^#{1,3} ", line):
            level = len(line) - len(line.lstrip("#"))
            flow.append(Paragraph(inline(line[level:].strip()), HEADS[level]))
        elif re.match(r"^\s*([-*]|\d+\.) ", line):
            items = []
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.) ", lines[i]):
                items.append(ListItem(Paragraph(inline(re.sub(r"^\s*([-*]|\d+\.) ", "", lines[i])), BODY)))
                i += 1
            flow.append(ListFlowable(items, bulletType="bullet", start="•", leftIndent=14))
            continue
        elif line.strip() == "<!-- pagebreak -->":
            flow.append(PageBreak())
        elif line.strip():
            para = [line.strip()]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||```|\s*([-*]|\d+\.) )", lines[i + 1]):
                i += 1
                para.append(lines[i].strip())
            flow.append(Paragraph(inline(" ".join(para)), BODY))
        i += 1
    doc.build(flow)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    convert(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"Wrote {sys.argv[2]}")
