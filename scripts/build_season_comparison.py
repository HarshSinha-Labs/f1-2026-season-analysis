"""Create comparable event-level and 2026 regulation-phase summaries."""
from __future__ import annotations
import csv
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'/'processed'

def read(name):
    with (DATA/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
    if not rows:return
    with (DATA/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def f(x):
    try:return float(x)
    except (ValueError,TypeError):return None
def mean(xs):
    xs=[x for x in xs if x is not None]
    return sum(xs)/len(xs) if xs else None
def median(xs):
    xs=sorted(x for x in xs if x is not None)
    if not xs:return None
    n=len(xs);return xs[n//2] if n%2 else (xs[n//2-1]+xs[n//2])/2
def q90(xs):
    xs=sorted(x for x in xs if x is not None)
    return xs[min(len(xs)-1,int(.9*(len(xs)-1)))] if xs else None

all_events=[]
for year in (2025,2026):
    manifest=read(f'race_session_manifest_{year}.csv')
    results=read(f'race_results_{year}.csv')
    stints=read(f'race_stints_{year}.csv'); pits=read(f'race_pit_{year}.csv')
    weather=read(f'race_weather_{year}.csv'); overtakes=read(f'race_overtakes_{year}.csv')
    controls=read(f'race_race_control_{year}.csv')
    by_session={name:defaultdict(list) for name in ('result','stint','pit','weather','overtake','control')}
    by_date=defaultdict(list)
    for row in results:by_date[row['race_date']].append(row)
    for name,rows in [('stint',stints),('pit',pits),('weather',weather),('overtake',overtakes),('control',controls)]:
        for row in rows:by_session[name][row['session_key']].append(row)
    for event in manifest:
        key=event['session_key'];date=event['date_start'][:10]
        rr=by_date[date];st=by_session['stint'][key];pit=by_session['pit'][key]
        wet=by_session['weather'][key];ov=by_session['overtake'][key];rc=by_session['control'][key]
        stop=[f(x.get('stop_duration')) for x in pit]
        track=[f(x.get('track_temperature')) for x in wet]
        air=[f(x.get('air_temperature')) for x in wet]
        rain=[f(x.get('rainfall')) for x in wet]
        stint_laps=[(f(x.get('lap_end'))-f(x.get('lap_start'))+1) for x in st if f(x.get('lap_end')) is not None and f(x.get('lap_start')) is not None]
        numeric_positions=[f(x['position']) for x in rr if f(x['position']) is not None]
        round_no=int(rr[0]['round']) if rr else None
        all_events.append({
            'season':year,'round':round_no,'race_date':date,'event_name':event['event_name'],
            'country':event['country_name'],'circuit':event['circuit_short_name'],'race_entries':len(rr),
            'classified_numeric_positions':len(numeric_positions),'race_winner':next((x['driver_code'] for x in rr if x['position']=='1'),''),
            'lap_records':len(read(f'race_laps_{year}.csv')) if False else int(event.get('laps_rows',0)),
            'stints':len(st),'mean_stint_laps':mean(stint_laps),'pit_visits':len(pit),
            'stationary_stop_count':sum(x is not None for x in stop),'mean_stop_seconds':mean(stop),
            'median_stop_seconds':median(stop),'p90_stop_seconds':q90(stop),'stops_5s_or_more':sum(x is not None and x>=5 for x in stop),
            'weather_samples':len(wet),'mean_air_c':mean(air),'mean_track_c':mean(track),
            'rain_flag_samples':sum(x==1 for x in rain if x is not None),'overtakes_api':len(ov),
            'race_control_messages':len(rc),'safety_car_messages':sum('SAFETY CAR' in (x.get('message') or '').upper() for x in rc),
        })

# Matched-circuit subset, using lower-case circuit display name and preserving events separately.
circ_counts=defaultdict(set)
for e in all_events:circ_counts[e['circuit'].strip().lower()].add(e['season'])
matched={c for c,years in circ_counts.items() if years=={2025,2026}}
for e in all_events:e['matched_circuit_2025_2026']=int(e['circuit'].strip().lower() in matched)
write('season_comparison_event_2025_2026.csv',all_events)

metrics=['race_entries','classified_numeric_positions','lap_records','stints','mean_stint_laps','pit_visits',
         'mean_stop_seconds','median_stop_seconds','p90_stop_seconds','stops_5s_or_more','weather_samples',
         'mean_air_c','mean_track_c','rain_flag_samples','overtakes_api','race_control_messages','safety_car_messages']
summary=[]
for scope,events in [('all_events',all_events),('matched_circuits',[e for e in all_events if e['matched_circuit_2025_2026']])]:
    for year in (2025,2026):
        group=[e for e in events if e['season']==year]
        row={'comparison_scope':scope,'season':year,'race_events':len(group),'matched_circuit_count':len(matched) if scope=='matched_circuits' else ''}
        for m in metrics:row[m+'_per_event_mean']=round(mean([f(e[m]) for e in group]),3) if group else None
        summary.append(row)
write('season_comparison_summary_2025_2026.csv',summary)

early=[e for e in all_events if e['season']==2026 and e['round'] is not None and e['round']<=3]
after=[e for e in all_events if e['season']==2026 and e['round'] is not None and e['round']>=4]
phase=[]
for label,group in [('initial_regulation_phase_rounds_1_3',early),('post_Miami_refinements_round_4_plus',after)]:
    row={'phase':label,'completed_events':len(group),'rounds':','.join(str(e['round']) for e in group)}
    for m in ('overtakes_api','pit_visits','stints','mean_stop_seconds','mean_track_c','rain_flag_samples','race_control_messages','safety_car_messages'):
        row[m+'_per_event_mean']=round(mean([f(e[m]) for e in group]),3) if group else None
    phase.append(row)
write('regulation_phase_summary_2026.csv',phase)
print(f'Events: 2025={sum(e["season"]==2025 for e in all_events)}, 2026={sum(e["season"]==2026 for e in all_events)}')
print(f'Matched circuit labels: {len(matched)}: {", ".join(sorted(matched))}')
for row in summary:print(row['comparison_scope'],row['season'],'events',row['race_events'],'avg overtakes',row['overtakes_api_per_event_mean'],'avg pit visits',row['pit_visits_per_event_mean'],'avg track C',row['mean_track_c_per_event_mean'])
for row in phase:print(row)
