from pathlib import Path
p = Path(__file__).resolve().parent / 'build_sqlite_database.py'
s = p.read_text(encoding='utf-8-sig')
s = s.replace(" 'constructor_points_progression_2026':'constructor_points_progression_2026.csv',\n}", " 'constructor_points_progression_2026':'constructor_points_progression_2026.csv',\n 'regulation_change_log_2026':'research/regulation_change_log_2026.csv',\n 'driver_rule_views_2026':'research/driver_rule_views_2026.csv',\n 'audience_commercial_baseline':'research/audience_commercial_baseline.csv',\n}")
s = s.replace("with (DATA/filename).open('r',encoding='utf-8-sig',newline='') as f:", "source_path = (ROOT/'data'/filename) if filename.startswith('research/') else (DATA/filename)\n        with source_path.open('r',encoding='utf-8-sig',newline='') as f:")
p.write_text(s, encoding='utf-8')
