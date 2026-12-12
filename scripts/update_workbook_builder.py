from pathlib import Path
p = Path(__file__).resolve().parent / 'build_baseline_workbook.py'
s = p.read_text(encoding='utf-8-sig')
s = s.replace('from openpyxl.chart import BarChart, Reference', 'from openpyxl.chart import BarChart, LineChart, Reference')
s = s.replace("teams = read_csv('constructor_standings_snapshot_2026.csv')", "teams = read_csv('constructor_standings_snapshot_2026.csv')\ndriver_prog = read_csv('driver_points_progression_2026.csv')\nteam_prog = read_csv('constructor_points_progression_2026.csv')\ngrid_change = read_csv('grid_to_finish_delta_2026.csv')")
s = s.replace("('Driver Standings', drivers), ('Constructor Standings', teams)\n]", "('Driver Standings', drivers), ('Constructor Standings', teams),\n    ('Grid-Finish Change', grid_change), ('Driver Points Progression', driver_prog),\n    ('Team Points Progression', team_prog)\n]")
needle = "context = wb.create_sheet('Sources and Notes')"
insert = r'''trend = wb.create_sheet('Trend View')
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

'''
s = s.replace(needle, insert + needle)
s = s.replace("assert len(check['Executive Summary']._charts) == 2", "assert len(check['Executive Summary']._charts) == 2\nassert len(check['Trend View']._charts) == 1\nassert len(check['Team Trend View']._charts) == 1")
s = s.replace("'Sprint Results': check['Sprint Results'].max_row-1}", "'Sprint Results': check['Sprint Results'].max_row-1, 'Driver progression': check['Driver Points Progression'].max_row-1, 'Grid-change rows': check['Grid-Finish Change'].max_row-1}")
p.write_text(s, encoding='utf-8')
