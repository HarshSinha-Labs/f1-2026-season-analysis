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
INFILE = ROOT / "data" / "research" / "qatar_weather_forecast_snapshots_2026.csv"
BASELINE = ROOT / "data" / "research" / "race_weekend_weather_forecast_2026.csv"
OUT = ROOT / "outputs" / "f1_2026_portfolio"
MD = OUT / "F1_2026_Qatar_Weather_Forecast_Update.md"
PDF = OUT / "F1_2026_Qatar_Weather_Forecast_Update.pdf"

with INFILE.open(encoding="utf-8-sig", newline="") as f:
    forecasts = list(csv.DictReader(f))
with BASELINE.open(encoding="utf-8-sig", newline="") as f:
    baseline = next(csv.DictReader(f))
snapshot = forecasts[0]["retrieved_at_utc"]

OUT.mkdir(parents=True, exist_ok=True)
lines = [
    "# Qatar Grand Prix 2026 — session forecast snapshot",
    "",
    f"**Retrieved:** {snapshot}. **Source:** [F1Weather.com](https://f1weather.com/). **Status:** Forecast only; FP2 was in progress when retrieved.",
    "",
    "| Session | Start (UTC) | Air °C | Rain % | Humidity % | Wind km/h | Gust km/h | Direction |",
    "|---|---|---:|---:|---:|---:|---:|---|",
]
for r in forecasts:
    lines.append(f"| {r['session']} | {r['session_start_utc']} | {r['forecast_air_temperature_c']} | {r['rain_chance_percent']} | {r['humidity_percent']} | {r['wind_speed_kmh']} | {r['wind_gust_kmh']} | {r['wind_direction']} ({r['wind_direction_degrees']}°) |")
lines += [
    "",
    "## Interpretation and version control",
    "",
    "These are forecasts from the F1Weather page, which identifies Open-Meteo and OpenWeatherMap as its weather data sources. They are not observations from the circuit, tyre temperatures, or a substitute for timestamped race-session weather. Preserve the retrieval timestamp and do not use this forecast as a measured session value.",
    "",
    f"The earlier race-only snapshot in `race_weekend_weather_forecast_2026.csv` lists {baseline['forecast_air_temperature_c']} °C, {baseline['forecast_rain_chance_percent']}% rain chance, and {baseline['forecast_wind_speed_m_s']} m/s wind, but its retrieval time is not recorded. The 17:38 UTC snapshot lists a race forecast of {forecasts[-1]['forecast_air_temperature_c']} °C and {forecasts[-1]['wind_speed_kmh']} km/h. Retain both records; wind values need unit conversion and the untimed earlier capture cannot be placed precisely in a forecast revision sequence.",
    "",
    "After the weekend, compare this forecast with timestamped observed weather and report errors by variable. Do not grade a session forecast against a daily average.",
]
MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="WeatherTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=colors.HexColor("#15324B"), alignment=TA_CENTER, spaceAfter=3*mm))
styles.add(ParagraphStyle(name="WeatherSub", parent=styles["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#526575"), alignment=TA_CENTER, spaceAfter=5*mm))
styles.add(ParagraphStyle(name="WeatherHead", parent=styles["Heading2"], fontSize=11, leading=14, textColor=colors.HexColor("#15324B"), spaceBefore=3*mm, spaceAfter=1*mm))
styles.add(ParagraphStyle(name="WeatherBody", parent=styles["BodyText"], fontSize=8.6, leading=12, spaceAfter=2*mm))
styles.add(ParagraphStyle(name="WeatherCell", parent=styles["BodyText"], fontSize=7.3, leading=9.2))
head = ["Session", "Start UTC", "Air °C", "Rain %", "RH %", "Wind km/h", "Gust km/h", "Direction"]
data = [[Paragraph(f"<b>{x}</b>", styles["WeatherCell"]) for x in head]]
for r in forecasts:
    start = r["session_start_utc"].replace("T", " ").replace("Z", "")
    data.append([Paragraph(x, styles["WeatherCell"]) for x in [r["session"], start, r["forecast_air_temperature_c"], r["rain_chance_percent"], r["humidity_percent"], r["wind_speed_kmh"], r["wind_gust_kmh"], f"{r['wind_direction']} {r['wind_direction_degrees']}°"]])
table = Table(data, colWidths=[23*mm, 30*mm, 16*mm, 16*mm, 16*mm, 22*mm, 23*mm, 25*mm], repeatRows=1)
table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#15324B")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#CFD9E0")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F2F5F8")]),
    ("VALIGN", (0,0), (-1,-1), "TOP"),
    ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5),
]))
story = [
    Paragraph("Qatar GP 2026 — session forecast snapshot", styles["WeatherTitle"]),
    Paragraph(f"Retrieved {snapshot} | F1Weather.com | FP2 was in progress", styles["WeatherSub"]),
    table,
    Spacer(1, 3*mm),
    Paragraph("Interpretation and version control", styles["WeatherHead"]),
    Paragraph("This third-party forecast page identifies Open-Meteo and OpenWeatherMap as weather data sources. These values are not circuit observations, tyre temperatures, or a substitute for timestamped session weather. Preserve the retrieval time and do not use forecast values as measured conditions.", styles["WeatherBody"]),
    Paragraph(f"The earlier race-only snapshot lists {baseline['forecast_air_temperature_c']} °C, {baseline['forecast_rain_chance_percent']}% rain chance, and {baseline['forecast_wind_speed_m_s']} m/s wind, but has no retrieval time. This 17:38 UTC capture lists {forecasts[-1]['forecast_air_temperature_c']} °C and {forecasts[-1]['wind_speed_kmh']} km/h for the race. Retain both; convert wind units before comparing, and do not treat the untimed record as a precise forecast revision.", styles["WeatherBody"]),
    Paragraph("After the weekend, compare forecasts with timestamped observed weather. Grade session forecasts against session observations rather than daily averages.", styles["WeatherBody"]),
    Paragraph('<link href="https://f1weather.com/" color="#1E6A8D">Source: F1Weather.com</link>', styles["WeatherBody"]),
]

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#627586"))
    canvas.drawString(18*mm, 10*mm, "Forecast only · not observed track or tyre conditions")
    canvas.drawRightString(A4[0]-18*mm, 10*mm, f"Page {doc.page}")
    canvas.restoreState()

SimpleDocTemplate(str(PDF), pagesize=A4, rightMargin=17*mm, leftMargin=17*mm, topMargin=15*mm, bottomMargin=17*mm, title="Qatar Weather Forecast Update").build(story, onFirstPage=footer, onLaterPages=footer)
print(f"Created {MD} and {PDF} with {len(forecasts)} session forecasts")
