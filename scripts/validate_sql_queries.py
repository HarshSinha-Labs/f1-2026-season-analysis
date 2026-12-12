"""Execute every semicolon-terminated analysis query against the built SQLite DB."""
from pathlib import Path
import re, sqlite3

ROOT=Path(__file__).resolve().parents[1]
sql=(ROOT/'analysis_queries.sql').read_text(encoding='utf-8')
sql='\n'.join(line for line in sql.splitlines() if not line.lstrip().startswith('--'))
queries=[q.strip() for q in sql.split(';') if q.strip()]
db=ROOT/'outputs'/'f1_2026_portfolio'/'f1_2026_analysis.sqlite'
with sqlite3.connect(db) as conn:
    for idx,query in enumerate(queries,1):
        try: conn.execute(query).fetchall()
        except sqlite3.Error as exc: raise SystemExit(f'Q{idx:02d} failed: {exc}\n{query}')
print(f'Executed successfully: {len(queries)} queries')
