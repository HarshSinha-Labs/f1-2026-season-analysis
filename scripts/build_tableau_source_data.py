"""Build a typed, documented Excel source workbook for Tableau Desktop."""

from __future__ import annotations

import csv
import re
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs" / "f1_2026_portfolio" / "F1_2026_Tableau_Source_Data.xlsx"
SOURCES = [
    ("Forecast Drivers", "data/powerbi_ready/f1_2026_forecast_event_driver.csv", "Frozen forecast snapshot; analyst-ranked race winners and projected event points, not probabilities."),
    ("Projected Standings", "data/powerbi_ready/f1_2026_projected_final_standings.csv", "Frozen final-points scenarios; bands are sensitivity scenarios, not statistical intervals."),
    ("Audience YoY", "data/powerbi_ready/audience_yoy_comparison.csv", "2025 vs 2026 matched-period audience indexes; units and scopes vary by metric."),
    ("Regulation Changes", "data/research/regulation_change_log_2026.csv", "Rule change log with status, effective date, reason, analysis use, and source."),
    ("Driver Rule Views", "data/research/driver_rule_views_2026.csv", "Attributed driver statements; qualitative evidence, not representative polling."),
    ("Season Comparison", "data/processed/season_comparison_event_2025_2026.csv", "Event-level 2025 and 2026 race performance comparison."),
    ("Pit Weather", "data/processed/pit_weather_context_2025_2026.csv", "Pit-stop and stint context joined to the nearest weather sample; inspect offsets and nulls."),
    ("Winner Backtest", "data/processed/race_winner_backtest_2026.csv", "Historical ranking predictions and actual winners."),
    ("Backtest Metrics", "data/processed/race_winner_backtest_metrics_2026.csv", "Historical exact-winner and top-three benchmark metrics."),
]


def typed(value: str, column: str):
    if value == "":
        return None
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    if re.fullmatch(r"-?(?:\d+\.\d*|\d*\.\d+)(?:[eE][+-]?\d+)?", value):
        return float(value)
    if column.lower().endswith(("date", "_date")) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    if "timestamp" in column.lower() or column.lower().endswith("_utc"):
        if "T" in value and not (value.endswith("Z") or "+" in value[10:]):
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                pass
    return value


def add_guide(workbook: Workbook) -> None:
    sheet = workbook.active
    sheet.title = "Read Me"
    rows = [
        ["F1 2026 Tableau source data"],
        ["Purpose", "Tableau-friendly workbook built from preserved processed, research, and Power BI-ready project datasets."],
        ["Forecast cutoff", "2026-11-27 19:51:24 UTC. Forecasts are frozen analyst rankings, not probabilities."],
        ["Use", "Connect Tableau Desktop to this workbook and select one subject worksheet at a time to avoid invalid cross-domain aggregation."],
        ["Pit and weather", "Weather is the nearest sample to a pit timestamp. Check signed and absolute offsets and null stationary-stop duration; a temporal join is not a same-instant measurement."],
        ["Audience", "Indexes have distinct units and scopes. Compare only within the stated metric and matched period. Attendance is not unique people or viewers."],
        ["Rules and driver views", "Rule effects are descriptive with overlapping interventions. Driver views are attributed qualitative statements, not polling."],
        ["Source preservation", "Original source payloads and CSVs remain in the project data folders; source URLs and limitations are retained in the source tables."],
    ]
    for row in rows:
        sheet.append(row)
    sheet.column_dimensions["A"].width = 28
    sheet.column_dimensions["B"].width = 110
    sheet.freeze_panes = "A2"
    sheet.sheet_view.showGridLines = False
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF", size=16)
        cell.fill = PatternFill("solid", fgColor="17324D")
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for row_num in range(2, sheet.max_row + 1):
        sheet.row_dimensions[row_num].height = 36


def add_source_sheet(workbook: Workbook, title: str, source: Path) -> None:
    with source.open(encoding="utf-8-sig", newline="") as source_file:
        reader = csv.reader(source_file)
        headers = next(reader)
        rows = list(reader)

    sheet = workbook.create_sheet(title)
    sheet.append(headers)
    for row in rows:
        sheet.append([typed(value, header) for header, value in zip(headers, row)])

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    table_name = "T_" + re.sub(r"[^A-Za-z0-9]", "", title)
    table = Table(displayName=table_name, ref=sheet.dimensions)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showRowStripes=True,
        showColumnStripes=False,
        showFirstColumn=False,
        showLastColumn=False,
    )
    sheet.add_table(table)
    sheet.sheet_view.showGridLines = False
    sheet.row_dimensions[1].height = 30
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="17324D")
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for index, column in enumerate(sheet.columns, start=1):
        sample = [str(cell.value or "") for cell in list(column)[:500]]
        width = min(48, max(12, max((len(item) for item in sample), default=10) + 2))
        sheet.column_dimensions[get_column_letter(index)].width = width


def main() -> None:
    workbook = Workbook()
    add_guide(workbook)
    for title, relative_path, _ in SOURCES:
        add_source_sheet(workbook, title, ROOT / relative_path)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUTPUT)
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
