from __future__ import annotations

import csv
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "f1_2026_portfolio"
DATA = ROOT / "data" / "research" / "qatar_fp1_indicators_2026.csv"
MD = OUT / "F1_2026_Qatar_FP1_Update.md"
PDF = OUT / "F1_2026_Qatar_FP1_Update.pdf"

with DATA.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

summary = [
    ("Performance", "Mercedes locked out the top two. Antonelli was 0.507 seconds ahead of Russell; Hadjar was third, 0.661 seconds behind the fastest time."),
    ("Tyres and event rules", "The FIA/F1 reports identify Antonelli's fastest lap as set on the Medium compound. Each tyre set was subject to a 27-lap cap. F1 reports teams conserved new tyres in the opening session."),
    ("Weather and track evolution", "The session began around sunset and the reports describe improving track conditions. No timestamped FP1 weather observations were verified, so temperature, wind and rainfall are not imputed."),
    ("Operational details", "FIA Document 18 found a procedural error in Hadjar's pit release: the car began to leave while a mechanic was still working because a brake-cooling blower remained in place. After video and in-car review the team was fined €30,000 with €20,000 suspended for 12 months. FIA Document 17 lists 32 track-noncompliance entries with lap times deleted; some rows are PIT or NEXT LAP markers, not ordinary flying laps. These findings are event-specific. F1 also reported a Russell wide moment and front-wing preference; other reported excursions included Hulkenberg, Stroll, Leclerc, Sainz and Albon."),
    ("Data availability", "The public OpenF1 session query returned HTTP 401. This update therefore uses selected indicators from official FIA/F1 published documents, not full lap, tyre-stint or weather telemetry."),
]

refs = [
    ("FIA Practice 1 classification", "https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_free_practice_1_classification.pdf"),
    ("Formula 1 session report", "https://www.formula1.com/en/latest/article/fp1-antonelli-leads-russell-in-qatar-as-mercedes-control-opening-practice.3v7t8Oja9vAGkic9TxN7FR"),
    ("FIA session report", "https://api.fia.com/news/f1-antonelli-leads-mercedes-one-two-qatar-opening-practice"),
    ("FIA Hadjar pit-exit decision", "https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_infringement_-_car_6_-_unsafe_act.pdf"),
    ("FIA FP1 deleted lap-times decision", "https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_infringement_-_free_practice_1_deleted_lap_times.pdf"),
]

OUT.mkdir(parents=True, exist_ok=True)
lines = [
    "# Qatar Grand Prix 2026 — FP1 evidence update",
    "",
    "**Evidence cutoff:** 27 November 2026, after FP1 and publication of FIA Documents 17–18. **Status:** Qatar FP2, qualifying and race are not included.",
    "",
    "This is a time-stamped supplement to the Las Vegas pre-Qatar portfolio snapshot. It does not overwrite the frozen race dataset, championship forecast, or leakage-safe backtest.",
    "",
]
for heading, body in summary:
    lines.extend([f"## {heading}", "", body, ""])
lines.extend(["## Early analytical read", "", "FP1 puts Mercedes at the front of the first Qatar session and provides a small, specific tyre signal: Antonelli's benchmark was achieved on Medium. The session alone cannot show race pace, tyre degradation, qualifying order, strategy, or the likely winner. The 27-lap set cap is a strategic constraint for the weekend, while the changing light and track conditions reduce comparability between runs. FIA Documents 17 and 18 confirm specific lap-time deletions and the Hadjar pit-release penalty. They do not quantify any pace loss or establish fault in unrelated sessions and pit stops.", "", "## Source record", ""])
for title, url in refs:
    lines.append(f"- [{title}]({url})")
lines.extend(["", "## Next evidence needed", "", "After qualifying and the Grand Prix, collect official classifications and final decisions; refresh observed session weather; capture tyre compounds and stint/lap records from a verified source; update strategy and winner scenarios with the actual grid; then keep the FP1 snapshot as a historical feature rather than mixing it into pre-event backtesting.", ""])
MD.write_text("\n".join(lines), encoding="utf-8")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="F1Title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=colors.HexColor("#15324B"), alignment=TA_CENTER, spaceAfter=5*mm))
styles.add(ParagraphStyle(name="F1Sub", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#516579"), alignment=TA_CENTER, spaceAfter=5*mm))
styles.add(ParagraphStyle(name="F1Head", parent=styles["Heading2"], fontSize=12, leading=15, textColor=colors.HexColor("#15324B"), spaceBefore=4*mm, spaceAfter=1.5*mm))
styles.add(ParagraphStyle(name="F1TableHeader", parent=styles["BodyText"], fontSize=9, leading=12, textColor=colors.white, fontName="Helvetica-Bold"))
styles.add(ParagraphStyle(name="F1Body", parent=styles["BodyText"], fontSize=9, leading=13, spaceAfter=2*mm))
story = [Paragraph("Qatar Grand Prix 2026 — FP1 Evidence Update", styles["F1Title"]), Paragraph("Portfolio addendum | Evidence cutoff: 27 Nov 2026, after FP1 and FIA Docs 17–18", styles["F1Sub"]), Paragraph("This update supplements the frozen pre-Qatar snapshot. It does not overwrite race results, the pre-event forecast, or the backtest.", styles["F1Body"])]
table_data = [[Paragraph("Area", styles["F1TableHeader"]), Paragraph("Observed evidence and limits", styles["F1TableHeader"])]]
for heading, body in summary:
    table_data.append([Paragraph(f"<b>{heading}</b>", styles["F1Body"]), Paragraph(body, styles["F1Body"])])
table = Table(table_data, colWidths=[35*mm, 135*mm], repeatRows=1, hAlign="LEFT")
table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#15324B")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("BACKGROUND", (0,1), (0,-1), colors.HexColor("#EEF3F6")),
    ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#CFD9E0")),
    ("VALIGN", (0,0), (-1,-1), "TOP"),
    ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6),
    ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5),
]))
story.extend([table, Spacer(1, 4*mm), Paragraph("Early analytical read", styles["F1Head"]), Paragraph("FP1 puts Mercedes at the front of the first Qatar session and provides a specific tyre signal: Antonelli's benchmark was achieved on Medium. The session alone cannot show race pace, tyre degradation, qualifying order, strategy, or the likely winner. The 27-lap set cap is a strategic constraint for the weekend, while changing light and track conditions reduce comparability between runs. FIA Documents 17 and 18 confirm specific lap-time deletions and the Hadjar pit-release penalty. They do not quantify pace loss or establish fault in unrelated sessions and stops.", styles["F1Body"]), Paragraph("Next evidence needed", styles["F1Head"]), Paragraph("After qualifying and the Grand Prix, collect official classifications and final decisions; refresh observed session weather; capture tyre compounds and stint/lap records from a verified source; update scenarios with the actual grid; and preserve FP1 as a historical feature outside pre-event backtesting.", styles["F1Body"]), Paragraph("Sources", styles["F1Head"])] )
for title, url in refs:
    story.append(Paragraph(f'• <link href="{url}" color="#176B87">{title}</link>', styles["F1Body"]))

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#627586"))
    canvas.drawString(18*mm, 10*mm, "2026 F1 analysis · selected published indicators · not a full telemetry dataset")
    canvas.drawRightString(A4[0]-18*mm, 10*mm, f"Page {doc.page}")
    canvas.restoreState()

SimpleDocTemplate(str(PDF), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=17*mm, bottomMargin=17*mm, title="Qatar FP1 Evidence Update").build(story, onFirstPage=footer, onLaterPages=footer)
print(f"Created {MD} and {PDF} from {len(rows)} selected indicators")
