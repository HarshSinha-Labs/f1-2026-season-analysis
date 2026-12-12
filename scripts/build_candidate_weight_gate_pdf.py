"""Render the maintained Abu Dhabi model-gate Markdown note to a print PDF."""
from __future__ import annotations

import re
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "validation" / "abu_dhabi_candidate_weight_model_gate_2026-12-01.md"
OUTPUT = ROOT / "outputs" / "f1_2026_portfolio" / "F1_2026_Abu_Dhabi_Candidate_Weight_Model_Gate_2026-12-01.pdf"


def ascii_safe(text: str) -> str:
    return (text.replace("—", "-").replace("–", "-").replace("−", "-")
            .replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"'))


def inline(text: str) -> str:
    text = escape(ascii_safe(text))
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r'<font name="Courier" size="7">\1</font>', text)
    return text


def build_story(markdown: str):
    base = getSampleStyleSheet()
    title = ParagraphStyle("GateTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=19, leading=23, alignment=TA_LEFT, textColor=colors.HexColor("#15324B"), spaceAfter=7)
    meta = ParagraphStyle("GateMeta", parent=base["Normal"], fontName="Helvetica", fontSize=8, leading=9.5, textColor=colors.HexColor("#59636D"), spaceAfter=2)
    h1 = ParagraphStyle("GateH1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=11.5, leading=13.5, textColor=colors.HexColor("#15324B"), spaceBefore=6, spaceAfter=3)
    body = ParagraphStyle("GateBody", parent=base["BodyText"], fontName="Helvetica", fontSize=8.1, leading=10.4, alignment=TA_LEFT, spaceAfter=3)
    bullet = ParagraphStyle("GateBullet", parent=body, leftIndent=12, firstLineIndent=-8, bulletIndent=2, spaceAfter=1)
    cell = ParagraphStyle("GateCell", parent=body, fontSize=7, leading=8.2, spaceAfter=0)
    cell_head = ParagraphStyle("GateCellHead", parent=cell, fontName="Helvetica-Bold", textColor=colors.white)
    story = []
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i].strip()
        if not raw or raw.startswith("```"):
            i += 1
            continue
        if raw.startswith("| "):
            table_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[-: ]+", c or " ") for c in cells):
                    table_rows.append([Paragraph(inline(c), cell_head if not table_rows else cell) for c in cells])
                i += 1
            if table_rows:
                col_count = len(table_rows[0])
                widths = [174 * mm / col_count] * col_count
                table = Table(table_rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15324B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#C9D2DA")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F5F8")]),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                story.extend([table, Spacer(1, 4)])
            continue
        if raw.startswith("# "):
            story.append(Paragraph(inline(raw[2:]), title))
        elif raw.startswith("## "):
            story.append(Paragraph(inline(raw[3:]), h1))
        elif raw.startswith("**"):
            story.append(Paragraph(inline(raw), meta))
        elif raw.startswith("- "):
            story.append(Paragraph("&#8226; " + inline(raw[2:]), bullet))
        elif re.match(r"^\d+\.\s", raw):
            number, text = raw.split(". ", 1)
            story.append(Paragraph(f"<b>{number}.</b> {inline(text)}", bullet))
        else:
            paragraph_lines = [raw]
            i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].lstrip().startswith(("#", "|", "- ", "```", "**")) and not re.match(r"^\s*\d+\.\s", lines[i]):
                paragraph_lines.append(lines[i].strip())
                i += 1
            story.append(Paragraph(inline(" ".join(paragraph_lines)), body))
            continue
        i += 1
    return story


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#59636D"))
    canvas.drawString(18 * mm, 11 * mm, "F1 2026 season analysis - forecast model gate")
    canvas.drawRightString(192 * mm, 11 * mm, str(doc.page))
    canvas.restoreState()


def main() -> None:
    markdown = SOURCE.read_text(encoding="utf-8")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=13 * mm, bottomMargin=15 * mm, title="Abu Dhabi Candidate-Weight Model Gate")
    doc.build(build_story(markdown), onFirstPage=footer, onLaterPages=footer)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
