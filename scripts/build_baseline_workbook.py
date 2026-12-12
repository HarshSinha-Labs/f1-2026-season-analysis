from __future__ import annotations
import csv
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vendor'))
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / 'data' / 'processed'
OUT = ROOT / 'outputs' / 'F1_2026_Baseline_Analysis.xlsx'

def read_csv(filename):
    with (PROCESSED / filename).open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def read_external_csv(path):
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def sheet_from_rows(ws, rows):
    if not rows:
        ws.append(['No rows available'])
        return
    headers = list(rows[0].keys())
    ws.append(headers)
    for row in rows:
        ws.append([row.get(h, '') for h in headers])
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='17365D')
        cell.alignment = Alignment(wrap_text=True)
    for col in ws.columns:
        letter = col[0].column_letter
        max_len = min(36, max(10, max(len(str(c.value or '')) for c in col[:200]) + 2))
        ws.column_dimensions[letter].width = max_len
    if ws.max_row > 1:
        ref = ws.dimensions
        name = ''.join(ch for ch in ws.title if ch.isalnum())[:20] + 'Table'
        table = Table(displayName=name, ref=ref)
        table.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=True, showColumnStripes=False)
        ws.add_table(table)

race = read_csv('race_results_2026.csv')
qual = read_csv('qualifying_results_2026.csv')
sprint = read_csv('sprint_results_2026.csv')
drivers = read_csv('driver_standings_snapshot_2026.csv')
teams = read_csv('constructor_standings_snapshot_2026.csv')
research_dir = ROOT / 'data' / 'research'
regulations = read_external_csv(research_dir / 'regulation_change_log_2026.csv')
driver_views = read_external_csv(research_dir / 'driver_rule_views_2026.csv')
audience_finance = read_external_csv(research_dir / 'audience_commercial_baseline.csv')
driver_prog = read_csv('driver_points_progression_2026.csv')
team_prog = read_csv('constructor_points_progression_2026.csv')
grid_change = read_csv('grid_to_finish_delta_2026.csv')

wins = Counter(x['driver_code'] for x in race if x['position'] == '1')
win_names = {x['driver_code']: x['driver_name'] for x in race}
for row in drivers:
    row['race_wins_from_results'] = str(wins.get(row['driver_code'], 0))

wb = Workbook()
summary = wb.active
summary.title = 'Executive Summary'
summary['A1'] = '2026 Formula 1 — baseline analysis'
summary['A1'].font = Font(size=18, bold=True, color='FFFFFF')
summary['A1'].fill = PatternFill('solid', fgColor='17365D')
summary.merge_cells('A1:H1')
summary['A2'] = 'Snapshot: 27 November 2026 (Asia/Calcutta), after Las Vegas and before Qatar.'
summary.merge_cells('A2:H2')
summary['A4'] = 'Research question'
summary['B4'] = 'How are 2026 technical and sporting changes shaping performance, strategy, and the viewing experience, and what do the available data imply about race outcomes and championship margins?'
summary.merge_cells('B4:H4')
summary['A6'] = 'Key verified facts'
summary['A6'].font = Font(bold=True, color='FFFFFF')
summary['A6'].fill = PatternFill('solid', fgColor='17365D')
summary['A7'] = 'Completed Grands Prix'; summary['B7'] = 21
summary['A8'] = 'Race result rows'; summary['B8'] = len(race)
summary['A9'] = 'Qualifying rows'; summary['B9'] = len(qual)
summary['A10'] = 'Sprint result rows'; summary['B10'] = len(sprint)
summary['A11'] = 'Driver points leader'; summary['B11'] = drivers[0]['driver_name']; summary['C11'] = int(float(drivers[0]['points']))
summary['A12'] = 'Driver title status'; summary['B12'] = 'Mathematically decided at snapshot'; summary.merge_cells('B12:H12')
summary['A13'] = 'Constructor leader'; summary['B13'] = teams[0]['constructor']; summary['C13'] = int(float(teams[0]['points']))
summary['A14'] = 'Constructor title status'; summary['B14'] = 'Mathematically decided at snapshot'; summary.merge_cells('B14:H14')
summary['A16'] = 'Interpretation guardrails'
summary['A16'].font = Font(bold=True, color='FFFFFF'); summary['A16'].fill = PatternFill('solid', fgColor='17365D')
summary['A17'] = 'The 2026 Drivers’ and Constructors’ titles are locked in given the two remaining ordinary race weekends and current point margins. The project will analyze final margins and race performance, not forecast an undecided champion.'
summary.merge_cells('A17:H18')
summary['A20'] = 'This workbook is an initial results/standings workbook. Detailed session timing, tyre, weather, pit execution, FIA decisions, driver views, and season audience data are still being collected.'
summary.merge_cells('A20:H21')
summary['A23'] = 'Data lineage and row-level checks'; summary['B23'] = 'See source-register.csv, data_dictionary.md, and validation_report.md.'
for row in (4,17,20,23):
    summary[f'A{row}'].font = Font(bold=True)
for cell in summary[1]:
    cell.alignment = Alignment(vertical='center')
summary.row_dimensions[1].height = 30
summary.row_dimensions[17].height = 34
summary.row_dimensions[18].height = 24
summary.row_dimensions[20].height = 32
summary.row_dimensions[21].height = 24
summary.column_dimensions['A'].width = 31
summary.column_dimensions['B'].width = 42
summary.column_dimensions['C'].width = 16
for c in 'DEFGH': summary.column_dimensions[c].width = 14

# Chart staging data on the visible summary sheet.
summary['J1'] = 'Driver'; summary['K1'] = 'Points'
for i, row in enumerate(drivers[:8], start=2):
    summary.cell(i, 10, row['driver_code']); summary.cell(i, 11, int(float(row['points'])))
chart = BarChart(); chart.type = 'bar'; chart.style = 10; chart.title = 'Drivers’ points at round 21'; chart.y_axis.title = 'Driver'; chart.x_axis.title = 'Points'; chart.height = 7; chart.width = 13
chart.add_data(Reference(summary, min_col=11, min_row=1, max_row=9), titles_from_data=True)
chart.set_categories(Reference(summary, min_col=10, min_row=2, max_row=9)); chart.legend = None
summary.add_chart(chart, 'J11')
summary['M1'] = 'Constructor'; summary['N1'] = 'Points'
for i, row in enumerate(teams, start=2):
    summary.cell(i, 13, row['constructor']); summary.cell(i, 14, int(float(row['points'])))
chart2 = BarChart(); chart2.type = 'bar'; chart2.style = 11; chart2.title = 'Constructors’ points at round 21'; chart2.y_axis.title = 'Constructor'; chart2.x_axis.title = 'Points'; chart2.height = 7; chart2.width = 13
chart2.add_data(Reference(summary, min_col=14, min_row=1, max_row=12), titles_from_data=True)
chart2.set_categories(Reference(summary, min_col=13, min_row=2, max_row=12)); chart2.legend = None
summary.add_chart(chart2, 'M15')

for title, rows in [
    ('Race Results', race), ('Qualifying', qual), ('Sprint Results', sprint),
    ('Driver Standings', drivers), ('Constructor Standings', teams),
    ('Grid-Finish Change', grid_change), ('Driver Points Progression', driver_prog),
    ('Team Points Progression', team_prog), ('Regulation Changes', regulations),
    ('Driver Views', driver_views), ('Audience & Finance', audience_finance)
]:
    ws = wb.create_sheet(title)
    sheet_from_rows(ws, rows)

trend = wb.create_sheet('Trend View')
trend.append(['Round'] + [d['driver_code'] for d in drivers[:6]])
trend_map = {}
for row in driver_prog:
    trend_map[(int(row['round']), row['driver_code'])] = float(row['cumulative_points'])
for rnd in range(1, 22):
    trend.append([rnd] + [trend_map.get((rnd, d['driver_code']), 0) for d in drivers[:6]])
trend.freeze_panes = 'B2'
for cell in trend[1]:
    cell.font = Font(bold=True, color='FFFFFF'); cell.fill = PatternFill('solid', fgColor='17365D')
line = LineChart(); line.title = 'Driver points progression'; line.style = 13; line.y_axis.title = 'Cumulative points'; line.x_axis.title = 'Round'; line.height = 9; line.width = 17
line.add_data(Reference(trend, min_col=2, max_col=7, min_row=1, max_row=22), titles_from_data=True)
line.set_categories(Reference(trend, min_col=1, min_row=2, max_row=22)); line.legend.position = 'b'
trend.add_chart(line, 'I2')
team_trend = wb.create_sheet('Team Trend View')
team_trend.append(['Round'] + [t['constructor_id'] for t in teams[:5]])
team_map = {}
for row in team_prog:
    team_map[(int(row['round']), row['constructor_id'])] = float(row['cumulative_points'])
for rnd in range(1, 22):
    team_trend.append([rnd] + [team_map.get((rnd, t['constructor_id']), 0) for t in teams[:5]])
team_trend.freeze_panes = 'B2'
for cell in team_trend[1]:
    cell.font = Font(bold=True, color='FFFFFF'); cell.fill = PatternFill('solid', fgColor='17365D')
line2 = LineChart(); line2.title = 'Constructor points progression'; line2.style = 13; line2.y_axis.title = 'Cumulative points'; line2.x_axis.title = 'Round'; line2.height = 9; line2.width = 17
line2.add_data(Reference(team_trend, min_col=2, max_col=6, min_row=1, max_row=22), titles_from_data=True)
line2.set_categories(Reference(team_trend, min_col=1, min_row=2, max_row=22)); line2.legend.position = 'b'
team_trend.add_chart(line2, 'H2')

context = wb.create_sheet('Sources and Notes')
notes = [
    ['Topic','Current evidence / status'],
    ['Result data','2026 Jolpica-F1 JSON snapshots, preserved in data/raw and flattened to data/processed.'],
    ['Official checks','Race result summaries and standings cross-checked to Formula1.com; points reconcile exactly at round 21.'],
    ['2026 rules','Active Aero and Overtake Mode replace traditional DRS; compare descriptive patterns, not isolated causal effects.'],
    ['Qatar pre-event','Pirelli selected C1/C2/C3; maximum 27 laps per set; minimum two stops over 57 laps. This is pre-race context, not observed strategy.'],
    ['Weather/tyres/pits','Session-level data not yet loaded into this workbook. No causal claim about weather, degradation, or pit errors is made here.'],
    ['Audience','Public 2025 F1 figures are context only; 2026 audience collection and comparability remain open.'],
    ['Research sources','See source-register.csv and validation_report.md for links, limitations, and checks.'],
]
for row in notes: context.append(row)
sheet_from_rows(context, [])
# Rebuild notes sheet as a styled table without replacing its content.
for cell in context[1]:
    cell.font = Font(bold=True, color='FFFFFF'); cell.fill = PatternFill('solid', fgColor='17365D')
context.freeze_panes = 'A2'; context.column_dimensions['A'].width = 28; context.column_dimensions['B'].width = 110
context.auto_filter.ref = context.dimensions

OUT.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUT)
# Structural verification of the artifact after save.
check = load_workbook(OUT, read_only=False, data_only=False)
assert check['Race Results'].max_row == 463
assert check['Qualifying'].max_row == 458
assert check['Sprint Results'].max_row == 133
assert len(check['Executive Summary']._charts) == 2
assert len(check['Trend View']._charts) == 1
assert len(check['Team Trend View']._charts) == 1
assert check['Regulation Changes'].max_row == 7
assert check['Driver Views'].max_row == 6
assert check['Audience & Finance'].max_row == 15
print(f'Created {OUT}')
print('Sheets:', ', '.join(check.sheetnames))
print(f'Validated rows: race={check["Race Results"].max_row-1}, qualifying={check["Qualifying"].max_row-1}, sprint={check["Sprint Results"].max_row-1}')
