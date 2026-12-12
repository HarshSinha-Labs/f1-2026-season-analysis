from __future__ import annotations

import csv
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "validation"
CSV = DATA / "abu_dhabi_race_day_forecast_2026-12-06.csv"
PDF = DATA / "abu_dhabi_race_day_forecast_2026-12-06.pdf"

with CSV.open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream))
if len(rows) != 22:
    raise ValueError(f"Expected 22 forecast entries; got {len(rows)}")
if len({r["driver_number"] for r in rows}) != 22:
    raise ValueError("Driver numbers are not unique")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Compact", parent=styles["BodyText"], fontSize=8.1, leading=9.3, spaceAfter=0))
styles.add(ParagraphStyle(name="CompactSmall", parent=styles["BodyText"], fontSize=7.2, leading=8.2, spaceAfter=0))
doc = SimpleDocTemplate(str(PDF), pagesize=letter, rightMargin=.48*inch, leftMargin=.48*inch, topMargin=.42*inch, bottomMargin=.42*inch, title="Abu Dhabi 2026 Race-Day Forecast Freeze")
story = [
    Paragraph("Abu Dhabi Grand Prix 2026", styles["Title"]),
    Paragraph("Race-day forecast freeze — 6 December 2026", styles["Heading2"]),
    Paragraph("Frozen 2026-12-06 12:48:45 UTC | 18:18:45 Asia/Calcutta | before scheduled lights-out", styles["Compact"]),
    Spacer(1, 5),
    Paragraph("<b>Winner pick: Isack Hadjar</b> — published starting-grid baseline. Predicted finishing order equals the published grid. Benchmark ranking, not a calibrated win probability.", styles["Compact"]),
    Spacer(1, 5),
]
tdata = [["Pred.", "Grid", "Driver", "Team", "GP pts"]] + [[r["predicted_finish_position"], r["grid_position"], r["driver"], r["constructor"], r["forecast_event_points"]] for r in rows]
t = Table(tdata, colWidths=[.45*inch, .45*inch, 1.53*inch, 2.08*inch, .55*inch], repeatRows=1)
t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#12243A")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7.5),("LEADING",(0,0),(-1,-1),8.2),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F0F4F8")]),("GRID",(0,0),(-1,-1),.25,colors.HexColor("#B8C4D0")),("ALIGN",(0,0),(1,-1),"CENTER"),("ALIGN",(4,1),(4,-1),"RIGHT"),("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2)]))
story += [t, Spacer(1, 6), Paragraph("<b>Predicted podium:</b> Hadjar / Antonelli / Russell. <b>Top ten:</b> grid order. <b>Predicted GP points:</b> 101 total; event points only, not final championship standings.", styles["Compact"]), Spacer(1,5), Paragraph("Conditions at freeze",styles["Heading3"]), Paragraph("Dry baseline. Race-day forecast: about 26°C, zero rain chance and NW wind (published 10:20). UAE NCM city bulletin: 22–31°C, 30–85% humidity, SW–NW winds 10–20 km/h, gusting to 30 km/h. Pirelli nominated C3 hard / C4 medium / C5 soft; two different slick compounds required in dry conditions. Friday tyre assessment showed low, consistent degradation, some front graining, and C4/C5 attractiveness; one- and two-stop options remained open. Grid-only model makes no driver-specific tyre or pit-stop forecast.",styles["Compact"]), Spacer(1,5), Paragraph("Integrity and scoring",styles["Heading3"]), Paragraph("Preserve this prediction unchanged. The 65/35 shortlist remains reference-only after its retrospective underperformance. Score against the official classification in a separate file: winner hit, podium/top-ten coverage, exact places, and driver points errors. This one-race score is not generalized model accuracy. Source URLs and detailed assumptions are in the companion Markdown file.",styles["CompactSmall"])]
doc.build(story)
print(f"Wrote {PDF} ({PDF.stat().st_size} bytes)")
