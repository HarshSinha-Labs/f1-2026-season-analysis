"""Create a print PDF from the maintained Qatar error-review DOCX content.

This project renderer preserves paragraph order and tables. It uses ReportLab
instead of a LibreOffice dependency and does not edit the source DOCX.
"""
from __future__ import annotations

import re
from html import escape
from pathlib import Path

from docx import Document
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "f1_2026_portfolio"
SOURCE = OUT / "F1_2026_Qatar_Error_Review_and_Abu_Dhabi_Model_Gate_2026-12-01.docx"
OUTPUT = OUT / "F1_2026_Qatar_Error_Review_and_Abu_Dhabi_Model_Gate_2026-12-01.pdf"


def safe(text: str) -> str:
    return (text.replace("—", "-").replace("–", "-").replace("−", "-")
            .replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"'))


def text_from_paragraph(p: DocxParagraph) -> str:
    return "".join(node.text or "" for node in p._p.iter() if node.tag.endswith("}t"))


def blocks(document):
    for child in document.element.body.iterchildren():
        if isinstance(child, CT_P):
            yield DocxParagraph(child, document)
        elif isinstance(child, CT_Tbl):
            yield DocxTable(child, document)


def make_story(document):
    base = getSampleStyleSheet()
    title = ParagraphStyle("ReviewTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=17, leading=20, textColor=colors.HexColor("#15324B"), alignment=TA_CENTER, spaceAfter=7)
    subtitle = ParagraphStyle("ReviewSubtitle", parent=base["Normal"], fontName="Helvetica", fontSize=8.5, leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#59636D"), spaceAfter=8)
    h1 = ParagraphStyle("ReviewH1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=12, leading=14, textColor=colors.HexColor("#15324B"), spaceBefore=7, spaceAfter=3)
    h2 = ParagraphStyle("ReviewH2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=10, leading=12, textColor=colors.HexColor("#15324B"), spaceBefore=5, spaceAfter=2)
    body = ParagraphStyle("ReviewBody", parent=base["BodyText"], fontName="Helvetica", fontSize=8.2, leading=10.5, spaceAfter=4)
    bullet = ParagraphStyle("ReviewBullet", parent=body, leftIndent=11, firstLineIndent=-7, spaceAfter=2)
    small = ParagraphStyle("ReviewCell", parent=body, fontSize=7.2, leading=8.5, spaceAfter=0)
    head = ParagraphStyle("ReviewCellHead", parent=small, fontName="Helvetica-Bold", textColor=colors.white)
    story = []
    pending_heading = None
    for block in blocks(document):
        if isinstance(block, DocxParagraph):
            text = safe(text_from_paragraph(block)).strip()
            if not text:
                continue
            if block.paragraph_format.page_break_before:
                story.append(PageBreak())
            style_name = block.style.name if block.style else "Normal"
            if style_name == "Title":
                flow = Paragraph(escape(text), title)
            elif style_name.startswith("Heading 1"):
                pending_heading = Paragraph(escape(text), h1)
                continue
            elif style_name.startswith("Heading 2"):
                pending_heading = Paragraph(escape(text), h2)
                continue
            elif "Bullet" in style_name:
                flow = Paragraph("&#8226; " + escape(text), bullet)
            else:
                flow = Paragraph(escape(text), subtitle if len(story) < 2 else body)
            if pending_heading:
                story.append(KeepTogether([pending_heading, flow]))
                pending_heading = None
            else:
                story.append(flow)
        else:
            data = []
            for ri, row in enumerate(block.rows):
                values = []
                for cell in row.cells:
                    parts = [escape(safe(text_from_paragraph(p)).strip()) for p in cell.paragraphs if text_from_paragraph(p).strip()]
                    values.append(Paragraph("<br/>".join(parts), head if ri == 0 else small))
                data.append(values)
            ncols = max((len(r) for r in data), default=1)
            widths = [174 * mm / ncols] * ncols
            tab = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
            tab.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
                ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#C9D2DA")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EFF4F8")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            if pending_heading:
                story.append(KeepTogether([pending_heading, tab]))
                pending_heading = None
            else:
                story.extend([tab, Spacer(1, 4)])
    if pending_heading:
        story.append(pending_heading)
    return story


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#59636D"))
    canvas.drawString(18 * mm, 11 * mm, "F1 2026 forecast review - 1 December 2026")
    canvas.drawRightString(192 * mm, 11 * mm, str(doc.page))
    canvas.restoreState()


def main():
    document = Document(SOURCE)
    pdf = SimpleDocTemplate(str(OUTPUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm, bottomMargin=17 * mm, title="Qatar Forecast Error Review and Abu Dhabi Model Gate")
    pdf.build(make_story(document), onFirstPage=footer, onLaterPages=footer)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
