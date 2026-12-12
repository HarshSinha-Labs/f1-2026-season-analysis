from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'processed'

def load(name):
    with (DATA / name).open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write(name, rows, fields):
    with (DATA / name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)

races = load('race_results_2026.csv')
sprints = load('sprint_results_2026.csv')
driver_snapshot_rows = load('driver_standings_snapshot_2026.csv')
team_snapshot_rows = load('constructor_standings_snapshot_2026.csv')
driver_snapshot = {r['driver_code']: float(r['points']) for r in driver_snapshot_rows}
team_snapshot = {r['constructor_id']: float(r['points']) for r in team_snapshot_rows}
snapshot_rounds = {int(r['round']) for r in driver_snapshot_rows if r.get('round', '').isdigit()}
snapshot_rounds.update(int(r['round']) for r in team_snapshot_rows if r.get('round', '').isdigit())
source_rounds = sorted({int(r['round']) for r in races + sprints if r.get('round', '').isdigit()})
if not source_rounds:
    raise ValueError('No numeric round values found in the 2026 race and Sprint tables.')
latest_round = max(source_rounds)
if snapshot_rounds != {latest_round}:
    raise ValueError(f'Result/Sprint latest round {latest_round} does not match standings round(s) {sorted(snapshot_rounds)}; refresh the standings snapshot before building cumulative points.')

# Per-race grid-to-finish change: positive means places gained, negative means lost.
grid_rows=[]
for r in races:
    grid = int(r['grid']) if r['grid'].isdigit() else None
    pos = int(r['position']) if r['position'].isdigit() else None
    grid_rows.append({'season':r['season'],'round':r['round'],'race_name':r['race_name'],'driver_code':r['driver_code'],'driver_name':r['driver_name'],'constructor_id':r['constructor_id'],'constructor':r['constructor'],'grid_position':grid if grid is not None else '', 'finish_position':pos if pos is not None else '', 'position_change_grid_minus_finish':grid-pos if grid is not None and pos is not None else '', 'status':r['status'],'points':r['points']})
write('grid_to_finish_delta_2026.csv', grid_rows, list(grid_rows[0]))

race_by_round=defaultdict(list); sprint_by_round=defaultdict(list)
for r in races: race_by_round[int(r['round'])].append(r)
for r in sprints: sprint_by_round[int(r['round'])].append(r)
driver_points=defaultdict(float); driver_meta={}; team_points=defaultdict(float); team_meta={}
driver_progress=[]; team_progress=[]
for rnd in source_rounds:
    for r in race_by_round[rnd]:
        code=r['driver_code']; driver_points[code]+=float(r['points']); driver_meta[code]=(r['driver_name'],r['constructor_id'],r['constructor'])
        tid=r['constructor_id']; team_points[tid]+=float(r['points']); team_meta[tid]=r['constructor']
    for r in sprint_by_round[rnd]:
        code=r['driver_code']; driver_points[code]+=float(r['points']); driver_meta[code]=(r['driver_name'],r['constructor_id'],r['constructor'])
        tid=r['constructor_id']; team_points[tid]+=float(r['points']); team_meta[tid]=r['constructor']
    for code, pts in driver_points.items():
        name, tid, team=driver_meta[code]
        driver_progress.append({'season':2026,'round':rnd,'driver_code':code,'driver_name':name,'constructor_id_at_latest_entry':tid,'constructor_at_latest_entry':team,'cumulative_points':int(pts) if pts.is_integer() else pts})
    for tid, pts in team_points.items():
        team_progress.append({'season':2026,'round':rnd,'constructor_id':tid,'constructor':team_meta[tid],'cumulative_points':int(pts) if pts.is_integer() else pts})
write('driver_points_progression_2026.csv',driver_progress,list(driver_progress[0]))
write('constructor_points_progression_2026.csv',team_progress,list(team_progress[0]))

# Data reconciliation: cumulative results and Sprint points must match the latest standings.
actual_driver={}
for row in driver_progress:
    if int(row['round'])==latest_round: actual_driver[row['driver_code']]=float(row['cumulative_points'])
actual_team={}
for row in team_progress:
    if int(row['round'])==latest_round: actual_team[row['constructor_id']]=float(row['cumulative_points'])
dm={k:(actual_driver.get(k),v) for k,v in driver_snapshot.items() if actual_driver.get(k)!=v}
tm={k:(actual_team.get(k),v) for k,v in team_snapshot.items() if actual_team.get(k)!=v}
if dm or tm:
    raise SystemExit(f'Points reconciliation failed. Drivers={dm}; constructors={tm}')
print(f'Wrote {len(grid_rows)} grid/finish rows, {len(driver_progress)} driver round snapshots, {len(team_progress)} constructor round snapshots.')
print(f'Round {latest_round} points reconcile for all drivers and constructors.')
