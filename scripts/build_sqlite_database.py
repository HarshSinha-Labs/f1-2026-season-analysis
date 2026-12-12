from __future__ import annotations
import csv, sqlite3, itertools
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'/'processed'
OUT=ROOT/'outputs'/'f1_2026_portfolio'/'f1_2026_analysis.sqlite'
TABLES={
 'race_results_2026':'race_results_2026.csv',
 'qualifying_results_2026':'qualifying_results_2026.csv',
 'sprint_results_2026':'sprint_results_2026.csv',
 'driver_standings_snapshot_2026':'driver_standings_snapshot_2026.csv',
 'constructor_standings_snapshot_2026':'constructor_standings_snapshot_2026.csv',
 'grid_to_finish_delta_2026':'grid_to_finish_delta_2026.csv',
 'driver_points_progression_2026':'driver_points_progression_2026.csv',
 'constructor_points_progression_2026':'constructor_points_progression_2026.csv',
 'race_results_2025':'race_results_2025.csv',
 'qualifying_results_2025':'qualifying_results_2025.csv',
 'sprint_results_2025':'sprint_results_2025.csv',
 'driver_standings_snapshot_2025':'driver_standings_snapshot_2025.csv',
 'constructor_standings_snapshot_2025':'constructor_standings_snapshot_2025.csv',
 'regulation_change_log_2026':'research/regulation_change_log_2026.csv',
 'driver_rule_views_2026':'research/driver_rule_views_2026.csv',
 'audience_commercial_baseline':'research/audience_commercial_baseline.csv',
 'race_session_manifest_2026':'race_session_manifest_2026.csv',
 'race_drivers_2026':'race_drivers_2026.csv',
 'race_laps_2026':'race_laps_2026.csv',
 'race_stints_2026':'race_stints_2026.csv',
 'pit_stops_2026':'race_pit_2026.csv',
 'race_weather_2026':'race_weather_2026.csv',
 'race_control_2026':'race_race_control_2026.csv',
 'race_positions_2026':'race_position_2026.csv',
 'race_intervals_2026':'race_intervals_2026.csv',
 'race_overtakes_2026':'race_overtakes_2026.csv',
 'race_session_results_2026':'race_session_result_2026.csv',
 'race_session_manifest_2025':'race_session_manifest_2025.csv',
 'race_drivers_2025':'race_drivers_2025.csv',
 'race_laps_2025':'race_laps_2025.csv',
 'race_stints_2025':'race_stints_2025.csv',
 'pit_stops_2025':'race_pit_2025.csv',
 'race_weather_2025':'race_weather_2025.csv',
 'race_control_2025':'race_race_control_2025.csv',
 'race_overtakes_2025':'race_overtakes_2025.csv',
 'season_comparison_event_2025_2026':'season_comparison_event_2025_2026.csv',
 'season_comparison_summary_2025_2026':'season_comparison_summary_2025_2026.csv',
 'regulation_phase_summary_2026':'regulation_phase_summary_2026.csv',
 'race_winner_backtest_2026':'race_winner_backtest_2026.csv',
 'race_winner_backtest_metrics_2026':'race_winner_backtest_metrics_2026.csv',
 'upcoming_race_form_candidates_2026':'upcoming_race_form_candidates_2026.csv',
 'race_weekend_weather_forecast_2026':'research/race_weekend_weather_forecast_2026.csv',
 'source_register':'source-register.csv',
 'pit_stop_review_candidates_2026':'pit_stop_review_candidates_2026.csv',
 'pit_lane_duration_exceptions_2026':'pit_lane_duration_exceptions_2026.csv',
 'qatar_fp1_indicators_2026':'research/qatar_fp1_indicators_2026.csv',
 'pit_weather_context_2025_2026':'pit_weather_context_2025_2026.csv',
 'qatar_weather_forecast_snapshots_2026':'research/qatar_weather_forecast_snapshots_2026.csv',
 'qatar_session_availability_2026':'research/qatar_session_availability_2026.csv',
 'qatar_event_steward_decisions_2026':'research/qatar_event_steward_decisions_2026.csv',
 'f1_2026_forecast_event_driver':'../powerbi_ready/f1_2026_forecast_event_driver.csv',
 'f1_2026_projected_final_standings':'../powerbi_ready/f1_2026_projected_final_standings.csv',
}
def infer(values):
    vals=[v for v in values if v not in ('',None)]
    if not vals: return 'TEXT'
    if all(v.lstrip('-').isdigit() for v in vals): return 'INTEGER'
    try:
        for v in vals: float(v)
        return 'REAL'
    except ValueError: return 'TEXT'

def q(s): return '"'+s.replace('"','""')+'"'

OUT.parent.mkdir(parents=True,exist_ok=True)
if OUT.exists(): OUT.unlink()
manifest=[]
with sqlite3.connect(OUT) as db:
    for table,filename in TABLES.items():
        source_path = (ROOT/'data'/filename) if filename.startswith('research/') else (ROOT/filename if table=='source_register' else DATA/filename)
        with source_path.open('r',encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f); headers=reader.fieldnames or []
            sample=list(itertools.islice(reader,2000))
            types={h:infer([r.get(h,'') for r in sample]) for h in headers}
            ddl=', '.join(f'{q(h)} {types[h]}' for h in headers)
            db.execute(f'CREATE TABLE {q(table)} ({ddl})')
            placeholders=', '.join('?' for _ in headers)
            insert=f'INSERT INTO {q(table)} ({", ".join(q(h) for h in headers)}) VALUES ({placeholders})'
            def value(x,typ):
                if x=='': return None
                try:
                    if typ=='INTEGER': return int(x)
                    if typ=='REAL': return float(x)
                except ValueError:
                    # Mixed columns (for example numeric interval values and '+1 LAP')
                    # retain exceptional text values in SQLite's dynamic typing.
                    return x
                return x
            batch=[]; count=0
            for r in itertools.chain(sample,reader):
                batch.append([value(r.get(h,''),types[h]) for h in headers])
                if len(batch)>=5000:
                    db.executemany(insert,batch); count+=len(batch); batch.clear()
            if batch:
                db.executemany(insert,batch); count+=len(batch)
            manifest.append((table,count))
    db.execute('CREATE INDEX idx_race_round_driver ON race_results_2026(round, driver_code)')
    db.execute('CREATE INDEX idx_race_constructor ON race_results_2026(constructor_id)')
    db.execute('CREATE INDEX idx_driver_progress ON driver_points_progression_2026(round, driver_code)')
    db.execute('CREATE INDEX idx_team_progress ON constructor_points_progression_2026(round, constructor_id)')
    db.execute('CREATE INDEX idx_laps_session_driver_lap ON race_laps_2026(session_key, driver_number, lap_number)')
    db.execute('CREATE INDEX idx_pit_session_driver ON pit_stops_2026(session_key, driver_number)')
    db.execute('CREATE INDEX idx_stints_session_driver ON race_stints_2026(session_key, driver_number)')
    db.execute('CREATE INDEX idx_weather_session_date ON race_weather_2026(session_key, date)')
    db.execute('CREATE INDEX idx_control_session_lap ON race_control_2026(session_key, lap_number)')
    db.execute('CREATE INDEX idx_positions_session_driver_date ON race_positions_2026(session_key, driver_number, date)')
    db.execute('CREATE INDEX idx_intervals_session_driver_date ON race_intervals_2026(session_key, driver_number, date)')
    db.execute('CREATE INDEX idx_overtakes_session ON race_overtakes_2026(session_key)')
    db.commit()
print(f'Created {OUT}')
for name,count in manifest: print(f'{name}: {count} rows')
