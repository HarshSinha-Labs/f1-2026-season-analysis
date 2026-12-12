"""Download and normalize 2025 Jolpica results for descriptive comparison."""
from __future__ import annotations
import csv, json, time, urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data'/'raw'/'jolpica_2025'
OUT=ROOT/'data'/'processed'
BASE='https://api.jolpi.ca/ergast/f1/2025'

def fetch(endpoint):
    pages=[]; offset=0; total=None
    while total is None or offset<total:
        path=RAW/f'{endpoint}_offset{offset}.json'
        if path.exists(): data=json.loads(path.read_text(encoding='utf-8'))
        else:
            url=f'{BASE}/{endpoint}.json?limit=100&offset={offset}'
            req=urllib.request.Request(url,headers={'User-Agent':'F1-2026-Portfolio-Analysis/1.0'})
            with urllib.request.urlopen(req,timeout=45) as r: data=json.loads(r.read().decode('utf-8'))
        mr=data['MRData']; total=int(mr['total']); page=data
        path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists(): path.write_text(json.dumps(page,ensure_ascii=False,indent=2),encoding='utf-8')
        pages.append(page); offset+=int(mr['limit'])
        time.sleep(0.35)
        if offset>=total: break
    return pages

def write(name,rows):
    if not rows: return
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def walk(pages,container):
    for page in pages:
        for race in page['MRData']['RaceTable']['Races']:
            for row in race.get(container,[]): yield race,row

def build_result(pages,container,qualifying=False,sprint=False):
    out=[]
    for race,row in walk(pages,container):
        cir=race['Circuit']; driver=row['Driver']; team=row['Constructor']
        if qualifying:
            out.append({'season':'2025','round':race['round'],'race_name':race['raceName'],'race_date':race['date'],
                'circuit':cir['circuitName'],'driver_id':driver['driverId'],'driver_code':driver.get('code',''),
                'driver_name':f"{driver['givenName']} {driver['familyName']}",'constructor_id':team['constructorId'],
                'constructor':team['name'],'grid_position':row.get('position',''),'q1':row.get('Q1',''),
                'q2':row.get('Q2',''),'q3':row.get('Q3','')})
        else:
            laps=row.get('laps',''); time_obj=row.get('Time',{})
            fastest=row.get('FastestLap',{}); fastest_time=fastest.get('Time',{})
            out.append({'season':'2025','round':race['round'],'race_name':race['raceName'],'race_date':race['date'],
                'circuit_id':cir['circuitId'],'circuit':cir['circuitName'],'driver_id':driver['driverId'],
                'driver_code':driver.get('code',''),'driver_name':f"{driver['givenName']} {driver['familyName']}",
                'constructor_id':team['constructorId'],'constructor':team['name'],'grid':row.get('grid',''),
                'position':row.get('position',''),'position_text':row.get('positionText',''),'points':row.get('points',''),
                'completed_laps':row.get('laps',''),'status':row.get('status',''),'race_time':time_obj.get('time',''),
                'race_millis':time_obj.get('millis',''),'fastest_lap_rank':fastest.get('rank',''),
                'fastest_lap_number':fastest.get('lap',''),'fastest_lap_time':fastest_time.get('time',''),
                'fastest_lap_speed':fastest.get('AverageSpeed',{}).get('speed','')})
    return out

def standings(pages,key):
    out=[]
    for page in pages:
        for race in page['MRData']['StandingsTable']['StandingsLists']:
            for item in race.get(key,[]):
                driver=item.get('Driver',{}); team=item.get('Constructor',{})
                out.append({'position':item.get('position',''),'points':item.get('points',''),'wins':item.get('wins',''),
                    'driver_id':driver.get('driverId',''),'driver_code':driver.get('code',''),
                    'driver_name':f"{driver.get('givenName','')} {driver.get('familyName','')}".strip(),
                    'constructor_id':team.get('constructorId',''),'constructor':team.get('name','')})
    return out

results=build_result(fetch('results'),'Results')
qualifying=build_result(fetch('qualifying'),'QualifyingResults',qualifying=True)
sprints=build_result(fetch('sprint'),'SprintResults')
drivers=standings(fetch('driverStandings'),'DriverStandings')
teams=standings(fetch('constructorStandings'),'ConstructorStandings')
write('race_results_2025.csv',results);write('qualifying_results_2025.csv',qualifying);write('sprint_results_2025.csv',sprints)
write('driver_standings_snapshot_2025.csv',drivers);write('constructor_standings_snapshot_2025.csv',teams)
print(f'2025 results={len(results)} qualifying={len(qualifying)} sprint={len(sprints)} drivers={len(drivers)} constructors={len(teams)}')
