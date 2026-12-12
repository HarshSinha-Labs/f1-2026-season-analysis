from pathlib import Path
p = Path(__file__).resolve().parent / 'build_baseline_workbook.py'
s = p.read_text(encoding='utf-8-sig')
needle = "def sheet_from_rows(ws, rows):"
insert = "def read_external_csv(path):\n    with path.open('r', encoding='utf-8-sig', newline='') as f:\n        return list(csv.DictReader(f))\n\n"
s = s.replace(needle, insert + needle)
needle2 = "teams = read_csv('constructor_standings_snapshot_2026.csv')"
repl2 = needle2 + "\nresearch_dir = ROOT / 'data' / 'research'\nregulations = read_external_csv(research_dir / 'regulation_change_log_2026.csv')\ndriver_views = read_external_csv(research_dir / 'driver_rule_views_2026.csv')\naudience_finance = read_external_csv(research_dir / 'audience_commercial_baseline.csv')"
s = s.replace(needle2, repl2)
needle3 = "('Team Points Progression', team_prog)\n]"
repl3 = "('Team Points Progression', team_prog), ('Regulation Changes', regulations),\n    ('Driver Views', driver_views), ('Audience & Finance', audience_finance)\n]"
s = s.replace(needle3, repl3)
needle4 = "assert len(check['Team Trend View']._charts) == 1"
repl4 = needle4 + "\nassert check['Regulation Changes'].max_row == 7\nassert check['Driver Views'].max_row == 6\nassert check['Audience & Finance'].max_row == 16"
s = s.replace(needle4, repl4)
p.write_text(s, encoding='utf-8')
