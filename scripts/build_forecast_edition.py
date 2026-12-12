"""Build a frozen pre-qualifying forecast edition for Qatar and Abu Dhabi."""
from __future__ import annotations
import csv, math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / 'data' / 'processed'
RES = ROOT / 'data' / 'research'
OUT = ROOT / 'data' / 'powerbi_ready'
OUT.mkdir(parents=True, exist_ok=True)

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def write(path, rows):
    if not rows: return
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def n(x, d=0.0):
    try: return float(x)
    except (ValueError, TypeError): return d

# Freeze the forecast on the pre-qualifying morning; this file is never silently overwritten after the weekend.
prior_snapshot=RES/'qatar_fp2_results_2026.csv'
stamp = read(prior_snapshot)[0]['snapshot_utc'] if prior_snapshot.exists() else datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')
field = sorted({r['driver_code'] for r in read(PROC/'race_results_2026.csv') if int(r['round'])==21})
race26=read(PROC/'race_results_2026.csv'); race25=read(PROC/'race_results_2025.csv')
stand=read(PROC/'driver_standings_snapshot_2026.csv')
teams=read(PROC/'constructor_standings_snapshot_2026.csv')
byround=defaultdict(list)
for r in race26: byround[int(r['round'])].append(r)
recent=defaultdict(list); identity={}
for rnd in range(17,22):
    for r in byround[rnd]:
        recent[r['driver_code']].append(n(r['points'])); identity[r['driver_code']]=r
stand_by={r['driver_code']:r for r in stand}
venue_rows={}
for r in race25:
    if r['race_name'] in ('Qatar Grand Prix','Abu Dhabi Grand Prix'):
        venue_rows[(r['race_name'],r['driver_code'])]=r

# Official F1 FP2 classification, copied from the live result page (source register SRC-028).
fp2=[('ANT','Kimi Antonelli','Mercedes','1:23.077',31,1),('RUS','George Russell','Mercedes','+0.127s',33,2),
('NOR','Lando Norris','McLaren','+0.445s',31,3),('PIA','Oscar Piastri','McLaren','+0.472s',32,4),
('VER','Max Verstappen','Red Bull Racing','+0.499s',31,5),('HAD','Isack Hadjar','Red Bull Racing','+0.506s',33,6),
('LEC','Charles Leclerc','Ferrari','+1.022s',22,7),('HAM','Lewis Hamilton','Ferrari','+1.139s',24,8),
('LAW','Liam Lawson','Racing Bulls','+1.348s',32,9),('LIN','Arvid Lindblad','Racing Bulls','+1.470s',33,10),
('BOR','Gabriel Bortoleto','Audi','+1.537s',34,11),('GAS','Pierre Gasly','Alpine','+1.687s',14,12),
('HUL','Nico Hulkenberg','Audi','+1.794s',25,13),('ALB','Alexander Albon','Williams','+2.199s',32,14),
('COL','Franco Colapinto','Alpine','+2.656s',31,15),('SAI','Carlos Sainz','Williams','+2.762s',30,16),
('CAM','Rafael Camara','Haas F1 Team','+2.885s',32,17),('BEA','Oliver Bearman','Haas F1 Team','+2.919s',34,18),
('ALO','Fernando Alonso','Aston Martin','+2.969s',27,19),('STR','Lance Stroll','Aston Martin','+3.571s',15,20),
('BOT','Valtteri Bottas','Cadillac','+4.317s',29,21),('PER','Sergio Perez','Cadillac','+4.434s',27,22)]
fp2rows=[]
for code,name,team,time,laps,pos in fp2:
    fp2rows.append(dict(snapshot_utc=stamp,session='Qatar FP2',position=pos,driver_code=code,driver_name=name,constructor=team,time_or_gap=time,laps=laps,
                        source='Official Formula 1 Qatar GP 2026 Practice 2 classification',source_url='https://www.formula1.com/en/results/2026/races/1301/qatar/practice/2'))
write(RES/'qatar_fp2_results_2026.csv',fp2rows)
availability_path=RES/'qatar_session_availability_2026.csv'
availability=read(availability_path)
if not any(r.get('availability_status')=='Official classification posted' for r in availability):
    availability.append(dict(checked_at_utc=stamp,event_name='Qatar Grand Prix',session='Practice 2',scheduled_start_utc='2026-11-27T17:00:00Z',scheduled_end_utc='2026-11-27T18:00:00Z',availability_status='Official classification posted',official_result_page='https://www.formula1.com/en/results/2026/races/1301/qatar/practice/2',notes='Official F1 FP2 classification retrieved at this checkpoint; earlier no-classification checkpoints are preserved above. This is practice evidence, not a qualifying result or race forecast by itself.'))
    write(availability_path,availability)
source_path=ROOT/'source-register.csv'
sources=read(source_path)
add_sources=[
 dict(source_id='SRC-028',topic='Qatar FP2 classification',source='https://www.formula1.com/en/results/2026/races/1301/qatar/practice/2',title_or_endpoint='Official Qatar Grand Prix 2026 Practice 2 classification',coverage_or_use='Full 22-driver FP2 classification and lap counts, checked 2026-11-27 19:49 UTC; frozen for pre-qualifying forecast edition',limitations='Practice order and lap count do not establish race pace, tyre degradation, starting grid, or race result',collection_status='Collected; row-level snapshot at data/research/qatar_fp2_results_2026.csv'),
 dict(source_id='SRC-029',topic='Qatar FP2 session context',source='https://www.formula1.com/en/latest/article/fp2-antonelli-tops-extended-second-practice-from-russell-and-norris-in-qatar.6jAa2kcIAVqOPHW30oipfm',title_or_endpoint='Official F1 Qatar FP2 session report',coverage_or_use='Session was extended after two red flags; notes conditions, tyre sequence and reported issues; retrieved 2026-11-27',limitations='Narrative report is qualitative and does not provide full long-run telemetry',collection_status='Collected'),
 dict(source_id='SRC-030',topic='2026 forecast event schedules',source='https://www.formula1.com/en/racing/2026/qatar; https://www.formula1.com/en/racing/2026/united-arab-emirates',title_or_endpoint='Official Qatar and Abu Dhabi 2026 schedules',coverage_or_use='Confirms Qatar FP3, qualifying and race times and Abu Dhabi event timetable at the forecast cutoff',limitations='Schedules can be amended; future sessions/results were not available at the forecast cutoff',collection_status='Collected 2026-11-27'),
]
for row in add_sources:
    if not any(s['source_id']==row['source_id'] for s in sources): sources.append(row)
write(source_path,sources)

events=[('Qatar Grand Prix','2026-11-29'),('Abu Dhabi Grand Prix','2026-12-06')]
qrank={r['driver_code']:int(r['position']) for r in fp2rows}
forecast=[]; drivers=[]
for ev,date in events:
    fp={code:(1-(pos-1)/21) for code,pos in qrank.items()} if ev.startswith('Qatar') else {}
    vals=[]
    for code in field:
        base=identity[code]; pts=recent.get(code,[]); mean=sum(pts)/len(pts) if pts else 0
        maxform=max((sum(v)/len(v) for v in recent.values() if v), default=1) or 1
        form=(mean/maxform)
        vrow=venue_rows.get((ev,code)); venue=n(vrow['points'])/25 if vrow else 0
        # Transparent rank score. Qatar has a modest FP2 term; Abu Dhabi has no 2026 weekend running yet.
        score=(.50*form + .25*venue + .25*fp.get(code,0)) if ev.startswith('Qatar') else (.65*form + .35*venue)
        vals.append([code,base,mean,venue,fp.get(code,None),score,pts])
    vals.sort(key=lambda x:(-x[5],x[0]))
    denom=sum(max(v[5],.01) for v in vals)
    # Scale scores to the 101 Grand Prix points available; ranges are scenario sensitivities, not intervals.
    for rank,(code,base,mean,venue,fps,score,pts) in enumerate(vals,1):
        event_pts=101*max(score,.01)/denom
        volatility=math.sqrt(sum((p-mean)**2 for p in pts)/len(pts)) if pts else 5
        low=max(0,event_pts-.35*volatility); high=min(25,event_pts+.35*volatility)
        vrow=venue_rows.get((ev,code))
        forecast.append(dict(snapshot_utc=stamp,event_name=ev,race_date=date,forecast_rank=rank,driver_code=code,driver_name=base['driver_name'],constructor_id=base['constructor_id'],constructor=base['constructor'],
          model_score=round(score,5),recent_five_gp_points=round(sum(pts),2),recent_five_mean_points=round(mean,2),venue_2025_points=n(vrow['points']) if vrow else 0,
          qatar_fp2_position=qrank.get(code,'') if ev.startswith('Qatar') else '',projected_event_points=round(event_pts,2),low_sensitivity_points=round(low,2),high_sensitivity_points=round(high,2),
          evidence_note=('FP2 is one-lap classification only; two red flags disrupted session and running was extended.' if ev.startswith('Qatar') else 'No 2026 Abu Dhabi practice, qualifying, weather or grid evidence exists at this snapshot.'),
          interpretation='Heuristic score normalized to 101 available GP points; not a probability or calibrated points expectation. Low/high are analyst sensitivities, not confidence intervals.'))

# projected cumulative standings for drivers and constructors
season=[]
for s in stand:
    evp=[r for r in forecast if r['driver_code']==s['driver_code']]
    q=next((r for r in evp if r['event_name']=='Qatar Grand Prix'),None); a=next((r for r in evp if r['event_name']=='Abu Dhabi Grand Prix'),None)
    qp=n(q['projected_event_points']) if q else 0; ap=n(a['projected_event_points']) if a else 0
    ql=n(q['low_sensitivity_points']) if q else 0; al=n(a['low_sensitivity_points']) if a else 0
    qh=n(q['high_sensitivity_points']) if q else 0; ah=n(a['high_sensitivity_points']) if a else 0
    season.append(dict(snapshot_utc=stamp,entity_type='Driver',entity=s['driver_name'],entity_code=s['driver_code'],current_points=n(s['points']),
      qatar_projected_points=qp,abu_dhabi_projected_points=ap,
      projected_final_points=round(n(s['points'])+qp+ap,2),
      low_scenario_final_points=round(n(s['points'])+ql+al,2),
      high_scenario_final_points=round(n(s['points'])+qh+ah,2),current_position=s['position'],
      scenario_note='Point bands are sensitivity scenarios, not statistical prediction intervals.' ))
for s in teams:
    evq=sum(n(r['projected_event_points']) for r in forecast if r['event_name']=='Qatar Grand Prix' and r['constructor_id']==s['constructor_id'])
    eva=sum(n(r['projected_event_points']) for r in forecast if r['event_name']=='Abu Dhabi Grand Prix' and r['constructor_id']==s['constructor_id'])
    lowq=sum(n(r['low_sensitivity_points']) for r in forecast if r['event_name']=='Qatar Grand Prix' and r['constructor_id']==s['constructor_id'])
    lowa=sum(n(r['low_sensitivity_points']) for r in forecast if r['event_name']=='Abu Dhabi Grand Prix' and r['constructor_id']==s['constructor_id'])
    hiq=sum(n(r['high_sensitivity_points']) for r in forecast if r['event_name']=='Qatar Grand Prix' and r['constructor_id']==s['constructor_id'])
    hia=sum(n(r['high_sensitivity_points']) for r in forecast if r['event_name']=='Abu Dhabi Grand Prix' and r['constructor_id']==s['constructor_id'])
    season.append(dict(snapshot_utc=stamp,entity_type='Constructor',entity=s['constructor'],entity_code=s['constructor_id'],current_points=n(s['points']),qatar_projected_points=round(evq,2),abu_dhabi_projected_points=round(eva,2),
      projected_final_points=round(n(s['points'])+evq+eva,2),low_scenario_final_points=round(n(s['points'])+lowq+lowa,2),high_scenario_final_points=round(n(s['points'])+hiq+hia,2),current_position=s['position'],scenario_note='Constructor bands sum driver scenario bands; not statistical prediction intervals.'))
for typ in ('Driver','Constructor'):
    ordered=sorted((r for r in season if r['entity_type']==typ),key=lambda r:(-r['projected_final_points'],r['entity']))
    for pos,row in enumerate(ordered,1): row['projected_position']=pos
write(OUT/'f1_2026_forecast_event_driver.csv',forecast)
write(OUT/'f1_2026_projected_final_standings.csv',season)

method=f'''# Forecast Edition — 2026 Formula 1 Season\n\n**Frozen information cutoff:** {stamp} (UTC), before Qatar FP3 and qualifying.\n\n## Forecast outputs\n\n| Event | Primary pick | Basis |\n|---|---|---|\n'''
for ev,_ in events:
    top=next(r for r in forecast if r['event_name']==ev)
    method+=f"| {ev} | {top['driver_name']} | Heuristic ranking; see ranked driver table and limits below. |\n"
method+='''\nThe Drivers' and Constructors' Championships were already mathematically decided at the last fully classified Grand Prix (Las Vegas): Kimi Antonelli and Mercedes lead by more points than the maximum available over the two remaining non-Sprint Grands Prix. This forecast therefore concerns event winners and final points/positions, not title uncertainty.\n\n## Method\n\nThe model ranks the 22 drivers entered at Las Vegas. It combines mean points from the five preceding Grands Prix, each driver's 2025 result at the same venue where available, and (for Qatar only) 2026 FP2 position. Qatar weights are 50% recent form, 25% venue result and 25% FP2 rank. Abu Dhabi weights are 65% recent form and 35% venue result; no 2026 Abu Dhabi practice, weather or grid evidence existed at the cutoff. The score is normalized within each event to 101 available Grand Prix points to create an interpretable point allocation.\n\nFor Qatar, FP2 is a noisy practice signal: the official report records two red flags and an extended session. FP2 single-lap order is not equivalent to race pace, tyre degradation, long-run pace, or the starting grid. FP3 and qualifying had not taken place at the cutoff. Qatar used C1/C2/C3, with a 27-lap limit per set across 57 laps, requiring at least two stops; execution and weather can still alter the outcome. The latest saved third-party Qatar race forecast, captured 2026-11-27 17:38 UTC, lists 23.9 C air temperature, 0% rain chance, 3.1 km/h wind and 9 km/h gusts from ESE. It is more than two hours older than this forecast cutoff, is not a track observation, and is not included in the numeric score. Abu Dhabi projections omit weekend-specific inputs entirely.\n\nThe low/high point fields are sensitivity bands formed from recent points volatility around the base score; they are not calibrated intervals or probabilities. No win probabilities are reported. These choices are analyst rules, not a trained or optimized model. Do not represent the 35% leakage-safe historical winner hit rate as expected future accuracy; it is a 20-event description, and the pole-sitter baseline was stronger at 70%.\n\n## Forecast validation plan\n\nPreserve these forecast rows unchanged as the pre-event snapshot. After each classified race, append an outcome scorecard comparing the frozen winner ranking and points projection with official results. After Abu Dhabi, publish a separate season-end validation report with exact-winner accuracy, top-three coverage, points MAE, rank error, baseline comparisons and documented misses. That later report is outside this forecast edition.\n\n## Sources\n\nOfficial F1 Qatar FP2 classification and schedule: https://www.formula1.com/en/results/2026/races/1301/qatar/practice/2 and https://www.formula1.com/en/racing/2026/qatar. Official standings: https://www.formula1.com/en/results/2026/drivers. Qatar FP2 session report (red flags and extension): https://www.formula1.com/en/latest/article/fp2-antonelli-tops-extended-second-practice-from-russell-and-norris-in-qatar.6jAa2kcIAVqOPHW30oipfm. Abu Dhabi schedule and circuit: https://www.formula1.com/en/racing/2026/united-arab-emirates. Historical venue and form data: dated Jolpica-compatible extracts retained under data/raw and data/processed; official results remain the reference for classifications.\n'''
(ROOT/'forecast_edition_methodology.md').write_text(method,encoding='utf-8')
print('Snapshot',stamp)
for ev,_ in events:
    print(ev, next(r['driver_name'] for r in forecast if r['event_name']==ev))
print('Wrote',len(forecast),'event-driver rows and',len(season),'projected standings rows')
