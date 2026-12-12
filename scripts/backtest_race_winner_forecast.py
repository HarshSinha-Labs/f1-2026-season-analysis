"""Leakage-safe, transparent post-qualifying race-winner baseline."""
from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'processed'

def read(name):
    with (DATA / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def num(x, default=0.0):
    try: return float(x)
    except (ValueError, TypeError): return default

rows = read('race_results_2026.csv')
by_round = defaultdict(list)
for row in rows: by_round[int(row['round'])].append(row)
rounds = sorted(by_round)
predictions = []
baseline_events=[]

for idx, rnd in enumerate(rounds):
    if idx == 0: continue
    prior_rounds = rounds[max(0, idx-5):idx]
    prior_points = defaultdict(float)
    for old_round in prior_rounds:
        for row in by_round[old_round]:
            prior_points[row['driver_code']] += num(row['points'])
    max_prior = max(prior_points.values(), default=1) or 1
    current = by_round[rnd]
    scored=[]
    for row in current:
        grid = num(row['grid'], 22)
        grid_score = max(0.0, (23.0-grid)/22.0)
        form_score = prior_points.get(row['driver_code'],0.0)/max_prior
        score = 0.60*grid_score + 0.40*form_score
        scored.append((score,grid,prior_points.get(row['driver_code'],0.0),row))
    ranked=sorted(scored,key=lambda v:(-v[0],v[1],-v[2],v[3]['driver_code']))
    winner=next((r for r in current if num(r['position'],999)==1),None)
    if not winner: continue
    winner_rank=next((i+1 for i,v in enumerate(ranked) if v[3]['driver_code']==winner['driver_code']),None)
    pole=min(current,key=lambda r:num(r['grid'],999))
    prior_ranked=sorted(prior_points.items(),key=lambda x:(-x[1],x[0]))
    baseline_events.append({'round':rnd,'race_name':winner['race_name'],'winner':winner['driver_code'],
                            'pole_hit':int(pole['driver_code']==winner['driver_code']),
                            'prior_points_leader_hit':int(bool(prior_ranked) and prior_ranked[0][0]==winner['driver_code']),
                            'prior_points_top3_hit':int(winner['driver_code'] in [x[0] for x in prior_ranked[:3]]),
                            'model_winner_hit':int(ranked[0][3]['driver_code']==winner['driver_code']),
                            'model_top3_hit':int(winner_rank<=3)})
    for rank,(score,grid,form,row) in enumerate(ranked[:5],1):
        predictions.append({
            'round':rnd,'race_name':winner['race_name'],'race_date':winner['race_date'],
            'model_rank':rank,'driver_code':row['driver_code'],'driver_name':row['driver_name'],
            'score':round(score,5),'starting_grid':int(grid) if grid.is_integer() else grid,
            'prior_five_race_points':round(form,2),'actual_winner':winner['driver_code'],
            'actual_winner_rank':winner_rank,'exact_hit':int(rank==1 and row['driver_code']==winner['driver_code']),
            'top_three_hit':int(rank<=3 and row['driver_code']==winner['driver_code']),
        })

out=DATA/'race_winner_backtest_2026.csv'
with out.open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(predictions[0]))
    writer.writeheader(); writer.writerows(predictions)
event_rows=[next((x for x in predictions if x['model_rank']==1 and x['round']==r),None) for r in rounds[1:]]
event_rows=[x for x in event_rows if x]
exact=sum(int(x['exact_hit']) for x in event_rows)
top3=sum(int(x['actual_winner_rank']<=3) for x in event_rows)
pole_hits=sum(x['pole_hit'] for x in baseline_events)
leader_hits=sum(x['prior_points_leader_hit'] for x in baseline_events)
standings_top3=sum(x['prior_points_top3_hit'] for x in baseline_events)
print(f'Backtest events: {len(event_rows)}')
print(f'Exact winner hits: {exact}/{len(event_rows)} ({exact/len(event_rows):.1%})')
print(f'Winner within top three: {top3}/{len(event_rows)} ({top3/len(event_rows):.1%})')
print(f'Pole-sitter baseline exact hits: {pole_hits}/{len(baseline_events)} ({pole_hits/len(baseline_events):.1%})')
print(f'Previous points leader baseline exact hits: {leader_hits}/{len(baseline_events)} ({leader_hits/len(baseline_events):.1%})')
print(f'Previous points top-three baseline coverage: {standings_top3}/{len(baseline_events)} ({standings_top3/len(baseline_events):.1%})')
metrics=[
 {'model':'Grid + prior five-race points, 60:40','events':len(baseline_events),'exact_winner_hits':exact,'exact_winner_hit_rate':round(exact/len(baseline_events),4),'winner_top3_hits':top3,'winner_top3_rate':round(top3/len(baseline_events),4)},
 {'model':'Pole-sitter baseline','events':len(baseline_events),'exact_winner_hits':pole_hits,'exact_winner_hit_rate':round(pole_hits/len(baseline_events),4),'winner_top3_hits':'','winner_top3_rate':''},
 {'model':'Prior championship points leader','events':len(baseline_events),'exact_winner_hits':leader_hits,'exact_winner_hit_rate':round(leader_hits/len(baseline_events),4),'winner_top3_hits':standings_top3,'winner_top3_rate':round(standings_top3/len(baseline_events),4)},
]
metrics_out=DATA/'race_winner_backtest_metrics_2026.csv'
with metrics_out.open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(metrics[0]));writer.writeheader();writer.writerows(metrics)
print('Last events:')
for x in event_rows[-5:]: print(x['race_name'], 'predicted',x['driver_name'],'actual',x['actual_winner'],'winner rank',x['actual_winner_rank'])
print(f'Predictions saved to {out}')

# Pre-qualifying form table for the two rounds remaining at this snapshot.
recent_rounds=rounds[-5:]
recent=defaultdict(float); names={}
for old_round in recent_rounds:
    for row in by_round[old_round]:
        recent[row['driver_code']]+=num(row['points'])
        names[row['driver_code']]=row['driver_name']
total=sum(recent.values()) or 1
ranked=sorted(recent.items(),key=lambda x:(-x[1],x[0]))
forecast=[]
for event,date in [('Qatar Grand Prix','2026-11-29'),('Abu Dhabi Grand Prix','2026-12-06')]:
    for rank,(code,points) in enumerate(ranked[:8],1):
        forecast.append({'snapshot_date':'2026-11-27','event_name':event,'race_date':date,
                         'candidate_rank':rank,'driver_code':code,'driver_name':names[code],
                         'recent_five_race_points':round(points,1),
                         'recent_five_points_share_not_probability':round(points/total,4),
                         'forecast_status':'Pre-qualifying form ranking only; circuit, qualifying, forecast weather, tyre allocation and strategy not modeled.'})
forecast_out=DATA/'upcoming_race_form_candidates_2026.csv'
with forecast_out.open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(forecast[0])); writer.writeheader(); writer.writerows(forecast)
print('Pre-qualifying form candidates:')
for x in forecast[:8]: print(x['candidate_rank'],x['event_name'],x['driver_name'],x['recent_five_race_points'])
print(f'Candidate rankings saved to {forecast_out}')
print(f'Baseline metrics saved to {metrics_out}')
