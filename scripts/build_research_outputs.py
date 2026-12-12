"""Create the analysis charts, integrated paper, and executive Q&A brief."""
from __future__ import annotations
import csv, math, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'/'processed'; RESEARCH=ROOT/'data'/'research'; OUT=ROOT/'outputs'/'f1_2026_portfolio'; CHARTS=OUT/'charts'
OUT.mkdir(parents=True,exist_ok=True);CHARTS.mkdir(parents=True,exist_ok=True)

def read(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def num(x,default=None):
    try:return float(x)
    except (ValueError,TypeError):return default
def mean(xs):
    a=[x for x in xs if x is not None and math.isfinite(x)]
    return sum(a)/len(a) if a else None
def median(xs):
    a=sorted(x for x in xs if x is not None and math.isfinite(x))
    if not a:return None
    n=len(a);return a[n//2] if n%2 else (a[n//2-1]+a[n//2])/2
def pct(x):return f'{100*x:.1f}%'
def f1(x,n=1):return 'n/a' if x is None else f'{x:.{n}f}'
def savefig(name):
    plt.tight_layout();p=CHARTS/name;plt.savefig(p,dpi=180,bbox_inches='tight',facecolor='white');plt.close();return p

race=read(DATA/'race_results_2026.csv');race25=read(DATA/'race_results_2025.csv')
drivers=read(DATA/'driver_standings_snapshot_2026.csv');teams=read(DATA/'constructor_standings_snapshot_2026.csv')
progress=read(DATA/'driver_points_progression_2026.csv');stints=read(DATA/'race_stints_2026.csv');pits=read(DATA/'race_pit_2026.csv')
weather=read(DATA/'race_weather_2026.csv');overtakes=read(DATA/'race_overtakes_2026.csv');controls=read(DATA/'race_race_control_2026.csv')
comparison=read(DATA/'season_comparison_event_2025_2026.csv');comparison_summary=read(DATA/'season_comparison_summary_2025_2026.csv')
phases=read(DATA/'regulation_phase_summary_2026.csv');metrics=read(DATA/'race_winner_backtest_metrics_2026.csv')
forecast=read(DATA/'upcoming_race_form_candidates_2026.csv');rules=read(RESEARCH/'regulation_change_log_2026.csv')
pit_review=read(DATA/'pit_stop_review_candidates_2026.csv')
lane_exceptions=read(DATA/'pit_lane_duration_exceptions_2026.csv')
pit_weather_context=read(DATA/'pit_weather_context_2025_2026.csv')
views=read(RESEARCH/'driver_rule_views_2026.csv');audience=read(RESEARCH/'audience_commercial_baseline.csv')
sources=read(ROOT/'source-register.csv');qatar_weather=read(RESEARCH/'race_weekend_weather_forecast_2026.csv')[0]
qatar_weather_history=read(RESEARCH/'qatar_weather_forecast_snapshots_2026.csv')
qatar_fp2_forecast=next(r for r in qatar_weather_history if r['session']=='Practice 2')
qatar_race_forecast=next(r for r in qatar_weather_history if r['session']=='Race')

driver_leader=sorted(drivers,key=lambda r:num(r['position'],999))[0]
driver_second=sorted(drivers,key=lambda r:num(r['position'],999))[1]
team_leader=sorted(teams,key=lambda r:num(r['position'],999))[0]
team_second=sorted(teams,key=lambda r:num(r['position'],999))[1]
driver_gap=num(driver_leader['points'])-num(driver_second['points'])
team_gap=num(team_leader['points'])-num(team_second['points'])
win_counts=Counter(r['driver_name'] for r in race if r['position']=='1')
wins=win_counts.most_common()
match=[r for r in comparison if r['matched_circuit_2025_2026']=='1']
sum_by={(r['comparison_scope'],int(r['season'])):r for r in comparison_summary}
matched25=sum_by[('matched_circuits',2025)];matched26=sum_by[('matched_circuits',2026)]
pit_seconds=[num(r.get('stop_duration')) for r in pits]
stint_laps=[num(r['lap_end'])-num(r['lap_start'])+1 for r in stints if num(r['lap_end']) is not None and num(r['lap_start']) is not None]
compound_count=Counter(r['compound'] for r in stints)
compound_laps={c:mean([num(r['lap_end'])-num(r['lap_start'])+1 for r in stints if r['compound']==c]) for c in compound_count}
rain_samples=[num(r['rainfall']) for r in weather]
rain_share=sum(x==1 for x in rain_samples if x is not None)/max(1,sum(x is not None for x in rain_samples))
rainy_events=sorted({r['event_name'] for r in weather if num(r['rainfall'])==1})
latest_candidates=[r for r in forecast if r['event_name']=='Qatar Grand Prix']
pit_context_stats={}
for season in (2025,2026):
    rows=[r for r in pit_weather_context if int(r['season'])==season]
    offsets=[num(r['weather_offset_absolute_seconds']) for r in rows]
    matched=[r for r in rows if r['pre_stop_compound']]
    pit_context_stats[season]={
        'rows':len(rows),'weather_matches':sum(bool(r['nearest_weather_timestamp_utc']) for r in rows),
        'weather_median_s':median(offsets),'weather_max_s':max(x for x in offsets if x is not None),
        'pre_matches':len(matched),'ambiguous':sum(r['pre_stint_join_basis']=='ambiguous' for r in rows),
        'unmatched':sum(r['pre_stint_join_basis']=='unmatched' for r in rows),
        'post_matches':sum(bool(r['post_stop_compound']) for r in rows),
    }

# 1. Driver points progression
top_codes=[r['driver_code'] for r in sorted(drivers,key=lambda r:num(r['points'],0),reverse=True)[:6]]
prog_map=defaultdict(dict)
for r in progress:prog_map[int(r['round'])][r['driver_code']]=num(r['cumulative_points'],0)
plt.figure(figsize=(8.7,4.2))
for code in top_codes:
    xs=sorted(prog_map);ys=[prog_map[x].get(code,np.nan) for x in xs]
    name=next((r['driver_name'] for r in drivers if r['driver_code']==code),code)
    plt.plot(xs,ys,marker='o',markersize=2.5,linewidth=1.8,label=name)
plt.xlabel('Completed round');plt.ylabel('Cumulative points');plt.title('2026 drivers championship points through Las Vegas');plt.legend(ncol=3,fontsize=7,frameon=False);plt.grid(axis='y',alpha=.2);p_progress=savefig('driver_points_progression.png')

# 2. Matched circuit overtake comparison, top 10 by 2026 API count
matched25_by_circuit={r['circuit']:num(r['overtakes_api'],0) for r in match if r['season']=='2025'}
matched26_by_circuit={r['circuit']:num(r['overtakes_api'],0) for r in match if r['season']=='2026'}
matched_rows=sorted([r for r in match if r['season']=='2026'],key=lambda r:num(r['overtakes_api'],0),reverse=True)[:10]
labels=[r['circuit'] for r in matched_rows]
v25=[matched25_by_circuit.get(lab,0) for lab in labels]
v26=[matched26_by_circuit.get(lab,0) for lab in labels]
idx=np.arange(len(labels));plt.figure(figsize=(8.7,4.8));plt.barh(idx-.18,v25,.35,label='2025',color='#8BA3B7');plt.barh(idx+.18,v26,.35,label='2026',color='#E10600');plt.yticks(idx,labels,fontsize=8);plt.xlabel('API-detected overtake records per race');plt.title('Matched circuits: overtake records in OpenF1');plt.legend(frameon=False);plt.gca().invert_yaxis();plt.grid(axis='x',alpha=.2);p_overtake=savefig('matched_circuit_overtakes.png')

# 3. Compound use and stint length
compounds=sorted(compound_count,key=lambda c:compound_count[c],reverse=True)
fig,ax=plt.subplots(figsize=(8.4,4.1));bars=ax.bar(compounds,[compound_count[c] for c in compounds],color=['#E10600','#F3B61F','#B9C2C9','#2B8A3E','#3B82F6'][:len(compounds)])
ax.set_ylabel('Stints');ax.set_title('2026 race stints by tyre compound');ax.grid(axis='y',alpha=.2)
ax2=ax.twinx();ax2.plot(compounds,[compound_laps[c] for c in compounds],color='#15324B',marker='o',linewidth=2);ax2.set_ylabel('Mean stint length (laps)');plt.legend([bars,ax2.lines[0]],['Stint count','Mean stint length'],loc='upper right',frameon=False);p_tyres=savefig('tyre_stints.png')

# 4. Pit stationary time distribution
plt.figure(figsize=(8.7,4.1));vals=[x for x in pit_seconds if x is not None];plt.hist(vals,bins=25,color='#1E6A8D',edgecolor='white');plt.axvline(5,color='#E10600',linestyle='--',label='5 sec review flag (not an error label)');plt.xlabel('Stationary stop duration (seconds)');plt.ylabel('Pit visits');plt.title('2026 recorded stationary pit-stop times');plt.legend(frameon=False,fontsize=8);p_pits=savefig('pit_stop_distribution.png')

# 5. Forecast baselines
metric_by={r['model']:r for r in metrics};model_names=['Grid + last-five form','Pole-sitter','Prior points leader']
hit=[100*num(metric_by[m]['exact_winner_hit_rate'],0) for m in metric_names] if False else [100*num(metric_by[m]['exact_winner_hit_rate'],0) for m in ['Grid + prior five-race points, 60:40','Pole-sitter baseline','Prior championship points leader']]
labels=['Grid + last-five form','Pole sitter','Prior points leader'];plt.figure(figsize=(7.8,3.8));bars=plt.bar(labels,hit,color=['#E10600','#15324B','#8BA3B7']);plt.ylim(0,100);plt.ylabel('Exact winner hits (%)');plt.title('20-race chronological backtest');plt.grid(axis='y',alpha=.2)
for b,v in zip(bars,hit):plt.text(b.get_x()+b.get_width()/2,v+2,f'{v:.0f}%',ha='center',fontsize=9)
p_forecast=savefig('forecast_backtest.png')

# 6. Regulation phase comparison
phase_labels=['Rounds 1-3','Miami onward']
overtake_means=[num(r['overtakes_api_per_event_mean']) for r in phases];pit_means=[num(r['pit_visits_per_event_mean']) for r in phases]
fig,ax=plt.subplots(figsize=(7.6,3.7));x=np.arange(2);ax.bar(x-.18,overtake_means,.35,label='Overtake records per race',color='#E10600');ax.set_xticks(x,phase_labels);ax.set_ylabel('API-detected overtakes per event');ax.set_title('Within-2026 descriptive split around FIA refinements');ax.grid(axis='y',alpha=.2)
ax.set_ylim(0,320);ax2=ax.twinx();ax2.bar(x+.18,pit_means,.35,label='Pit visits per race',color='#1E6A8D');ax2.set_ylabel('Pit visits per event');ax2.set_ylim(0,55);h1,l1=ax.get_legend_handles_labels();h2,l2=ax2.get_legend_handles_labels();ax.legend(h1+h2,l1+l2,loc='upper center',bbox_to_anchor=(.5,.99),ncol=2,frameon=True,facecolor='white',edgecolor='#D9E2EA',fontsize=7.5);p_phase=savefig('regulation_phase_descriptive.png')

# Helpers for branded, linkable PDF content
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleF1',parent=styles['Title'],fontName='Helvetica-Bold',fontSize=22,leading=27,textColor=colors.HexColor('#15324B'),alignment=TA_LEFT,spaceAfter=7*mm))
styles.add(ParagraphStyle(name='SubF1',parent=styles['Normal'],fontName='Helvetica',fontSize=10,leading=15,textColor=colors.HexColor('#526575'),spaceAfter=8*mm))
styles.add(ParagraphStyle(name='H1F1',parent=styles['Heading1'],fontName='Helvetica-Bold',fontSize=15,leading=19,textColor=colors.HexColor('#15324B'),spaceBefore=4*mm,spaceAfter=2*mm,keepWithNext=True))
styles.add(ParagraphStyle(name='H2F1',parent=styles['Heading2'],fontName='Helvetica-Bold',fontSize=11,leading=14,textColor=colors.HexColor('#E10600'),spaceBefore=3*mm,spaceAfter=1.5*mm,keepWithNext=True))
styles.add(ParagraphStyle(name='BodyF1',parent=styles['BodyText'],fontName='Helvetica',fontSize=9.2,leading=13.2,textColor=colors.HexColor('#1F2933'),spaceAfter=2.2*mm))
styles.add(ParagraphStyle(name='SmallF1',parent=styles['BodyText'],fontName='Helvetica',fontSize=7.6,leading=10,textColor=colors.HexColor('#526575'),spaceAfter=1.3*mm))
styles.add(ParagraphStyle(name='CalloutF1',parent=styles['BodyText'],fontName='Helvetica-Bold',fontSize=10,leading=14,textColor=colors.HexColor('#15324B'),backColor=colors.HexColor('#F1F5F8'),borderColor=colors.HexColor('#D9E2EA'),borderWidth=.5,borderPadding=7,spaceBefore=2*mm,spaceAfter=3*mm))

def P(text,style='BodyF1'):
    return Paragraph(text,styles[style])
def image(path,width=175*mm):
    raw=Image(str(path));scaled=min(width,165*mm);height=scaled*raw.imageHeight/raw.imageWidth
    im=Image(str(path),width=scaled,height=height);im.hAlign='CENTER';return im
def footer(canvas,doc):
    canvas.saveState();canvas.setStrokeColor(colors.HexColor('#D7E0E8'));canvas.line(18*mm,14*mm,192*mm,14*mm)
    canvas.setFont('Helvetica',7);canvas.setFillColor(colors.HexColor('#667788'));canvas.drawString(18*mm,9*mm,'F1 2026 analysis | Snapshot 27 Nov 2026 | Descriptive, not causal')
    canvas.drawRightString(192*mm,9*mm,f'Page {doc.page}');canvas.restoreState()

def table(rows,widths=None,fs=7.5):
    tbl=Table([[P(escape(str(x)),'SmallF1') for x in row] for row in rows],colWidths=widths,repeatRows=1,hAlign='LEFT')
    tbl.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#15324B')),('TEXTCOLOR',(0,0),(-1,0),colors.white),
      ('GRID',(0,0),(-1,-1),.25,colors.HexColor('#D7E0E8')),('VALIGN',(0,0),(-1,-1),'TOP'),
      ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F7F9')]),('LEFTPADDING',(0,0),(-1,-1),5),
      ('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    return tbl

def refs_story():
    story=[P('Selected sources and evidence register','H1F1')]
    for r in sources:
        title=escape(r['title_or_endpoint']);url=escape(r['source'])
        story.append(P(f"<b>{escape(r['source_id'])} - {title}</b><br/><link href='{url}' color='#1E6A8D'>Source link</link>. Retrieved for the project snapshot on 27 Nov 2026 unless otherwise stated. <i>{escape(r['limitations'])}</i>",'SmallF1'))
    return story

# Write editable Markdown research manuscript.
paper_md=f'''# 2026 Formula 1: race performance, strategy, regulation change and business context

**Snapshot:** 27 November 2026, after Las Vegas and before Qatar.
**Research question:** Across completed 2026 races, how did race performance and strategy differ from 2025 at shared circuits and around the Miami regulation refinements; which information helped predict race winners; and what can public fan and financial data say about the business context without implying causation?

## Abstract

This report analyses Formula 1's 2026 season through 21 completed Grands Prix, compared with all 24 completed 2025 races. The dataset combines Jolpica race, qualifying and Sprint classifications; OpenF1 lap, tyre stint, pit, weather, race-control, position and overtake records; FIA rule announcements; attributed driver comments; and public audience and financial reporting. Nineteen shared circuit labels provide a matched-circuit descriptive comparison. At those events, OpenF1 recorded a mean 253.3 overtakes per race in 2026 versus 219.5 in 2025, and 40.3 pit visits versus 34.5. The result is descriptive: 2026's cars, tyres, energy rules, event conditions and data context changed together. The April refinements also divide 2026 into only three initial races and 18 races from Miami onward, which further limits causal interpretation. A simple post-qualifying score correctly selected 8 of 20 winners (40%) and placed 18 winners in its top three (90%), but a pole-sitter baseline selected 14 winners (70%). The drivers' and teams' titles were already mathematically decided at the snapshot. The analysis therefore ranks candidates for the final two race winners, not a championship winner. Audience and revenue indicators are presented as context, not as proof that regulation changes moved demand.

## 1. Introduction

The 2026 technical package changed the power unit and chassis and replaced the former DRS-based overtaking aid with Active Aero and Overtake Mode. Energy management became a visible part of driver decision-making. The FIA and stakeholders also refined energy and safety rules after the first three races. These simultaneous changes make simple before-and-after comparisons useful for describing what happened, but insufficient for identifying which rule caused a result.

The analysis answers four questions: (1) what race and strategy patterns are visible in the 2026 data; (2) how do selected measures compare with 2025 at shared circuits and across the 2026 rule-refinement date; (3) what useful forecasting signal survives chronological backtesting; and (4) what can public fan and company financial data establish about the commercial setting?

## 2. Data and methods

The snapshot contains 462 Grand Prix driver results across 21 2026 rounds, 457 qualifying entries, and 132 Sprint entries across six Sprint events. For 2025 it contains 479 race rows across 24 rounds, 479 qualifying rows and 120 Sprint rows. Both seasons' Grand Prix plus Sprint points reconcile with their standings tables. Bahrain and Saudi Arabia were cancelled in 2026; the completed race count is 21, including the replacement event in Malaysia.

OpenF1 supplied 24,615 2026 lap records, 1,324 tyre stints, 863 pit visits, 3,531 weather samples, 3,878 race-control messages, 10,792 position observations, 538,445 interval observations and 5,440 API-detected overtakes. The matched-event comparison uses the 19 circuit display labels present in both seasons. Pit analysis distinguishes stationary `stop_duration` from `lane_duration`. A stationary time above five seconds is a review flag only; the API contains no field for a missing wheel bolt or a documented cause.

The April 20 FIA refinements took effect from Miami. The within-2026 comparison therefore contrasts rounds 1-3 with rounds 4-21. The first group has three races, the latter 18. Weather is aggregated from sampled API observations; the rainfall field is a binary flag, not a precipitation amount. Stint length and compound describe strategy, not measured tyre degradation.

The forecasting baseline is evaluated chronologically after the first event. For each race, each driver's score combines 60% of a normalized starting-grid score and 40% of points from the preceding five completed races, normalized to the strongest recent driver. The target race's result points are never used. We compare the selected winner with two simple baselines: the pole sitter and the prior championship points leader. Top-three coverage is also compared with the previous round's top-three points standings. This is a small, one-season backtest, not an independently validated forecasting model.

## 3. Results

### 3.1 Championship state and race performance

After Las Vegas, Andrea Kimi Antonelli had 402 points and Max Verstappen 304, a 98-point gap. With two ordinary races and 50 maximum Grand Prix points remaining, the drivers' title was mathematically settled. Mercedes had 666 points versus Ferrari's 517, a 149-point gap against a maximum 100 points available to a constructor across the remaining two races. Thus the forecast target is the winner of Qatar and Abu Dhabi and final margins, not an open title contest.

Antonelli had {win_counts.get('Andrea Kimi Antonelli',0)} Grand Prix wins, Verstappen {win_counts.get('Max Verstappen',0)}, Russell {win_counts.get('George Russell',0)}, and Norris {win_counts.get('Lando Norris',0)}. The points trajectory is shown in Figure 1. These counts establish observed performance, not the causal effect of one technical feature.

### 3.2 2025 comparison and 2026 rule phases

At the 19 shared circuit labels, mean API-detected overtakes per race increased from {num(matched25['overtakes_api_per_event_mean']):.1f} in 2025 to {num(matched26['overtakes_api_per_event_mean']):.1f} in 2026 (+{(num(matched26['overtakes_api_per_event_mean'])/num(matched25['overtakes_api_per_event_mean'])-1)*100:.1f}%). Mean pit-lane visits increased from {num(matched25['pit_visits_per_event_mean']):.1f} to {num(matched26['pit_visits_per_event_mean']):.1f} per race (+{(num(matched26['pit_visits_per_event_mean'])/num(matched25['pit_visits_per_event_mean'])-1)*100:.1f}%). Mean sampled track temperature was {num(matched25['mean_track_c_per_event_mean']):.1f} C in 2025 and {num(matched26['mean_track_c_per_event_mean']):.1f} C in 2026. These differences are not controlled for weather, event distance, race interruptions, session coverage, or changes in how the API detects overtakes.

Within 2026, the initial three races averaged {num(phases[0]['overtakes_api_per_event_mean']):.1f} API-detected overtakes and {num(phases[0]['pit_visits_per_event_mean']):.1f} pit visits per event. Miami onward averaged {num(phases[1]['overtakes_api_per_event_mean']):.1f} overtakes and {num(phases[1]['pit_visits_per_event_mean']):.1f} pit visits. The groups differ in circuit mix and weather, so they cannot isolate the effect of the April energy-management package. Figure 2 shows the matched event pattern; Figure 3 shows the within-season split.

### 3.3 Tyre, pit and weather observations

The 2026 race-stint extract contains {len(stints):,} stints, with mean length {mean(stint_laps):.1f} laps. The {len(pits):,} pit visits have a median stationary time of {median(pit_seconds):.2f} seconds and a 90th-percentile stationary time of {sorted(x for x in pit_seconds if x is not None)[int(.9*(sum(x is not None for x in pit_seconds)-1))]:.2f} seconds. {sum(x is not None and x>=5 for x in pit_seconds)} visits lasted at least five seconds and warrant review if one is investigating an incident. The stop-level review queue adds driver/team identity and the closest sampled weather and race-control record within 120 seconds; temporal proximity is context, not cause attribution. Separately, {len(lane_exceptions)} `lane_duration` records exceed 120 seconds; {sum(r['red_flag_message_in_session']=='true' for r in lane_exceptions)} belong to sessions whose race-control feed contains a red-flag/suspension message, while one Barcelona record has no such message. These are timing exceptions, not ordinary pit-lane performance measures; session-level message presence does not prove each row spans the stoppage. Figure 4 gives the distribution; Figure 5 shows compound counts and stint length.

There are {len(weather):,} 2026 weather observations across completed races; {pct(rain_share)} of non-missing rainfall flags were positive. This share is sample-weighted and is not a season-wide rain probability. It combines events with different sample counts and weather measurement conditions. Temperature and rainfall should be aligned to a specific stint or stop using timestamps before drawing a race-strategy conclusion.

For Qatar, the pre-event Pirelli notice specified C1/C2/C3 and a 27-lap cap per tyre set over 57 laps, requiring at least two stops. A third-party forecast retrieved on 27 November listed 24.1 C air temperature, a 0% rain chance and 4.3 m/s wind for the race session. The forecast is not observed weather; actual race data should replace it after the event. No Abu Dhabi forecast was included at this cutoff.

### 3.4 Rule changes and driver perspectives

The FIA's April 20 refinements reduced qualifying recharge from 8 to 7 MJ, increased peak superclip power from 250 to 350 kW, capped race Boost at +150 kW and changed MGU-K deployment limits by zone. The package included start detection and an intermediate tyre-blanket change. June approvals added restrictions for low-grip conditions and a separate heat-hazard declaration. The regulation register separates these 2026 changes from 2027/28 proposals.

Driver comments are mixed and circuit-specific. George Russell said the cars felt nicer after the evolution from Japan onward and raised tyre pressures as a concern. Charles Leclerc preferred the previous year's cars and said energy management still reduced enjoyment at some circuits. In Las Vegas, Antonelli described lifting to preserve Overtake Mode as a battery trade-off that affected his ability to attack; Russell and Norris described energy deployment and positioning as central to the race. These are attributed comments, not a representative driver survey. They indicate what should be checked against lap timing and telemetry, but do not quantify the performance effect.

### 3.5 Forecast evaluation and Qatar/Abu Dhabi candidates

The combined grid-plus-form baseline selected the exact winner in 8 of 20 races (40%) and placed 18 of 20 winners in its top three (90%). The pole-sitter baseline selected 14 of 20 winners (70%); the previous championship leader selected 7 of 20 (35%). The winner appeared in the prior points top three for 14 of 20 races (70%). The combined score meets the retrospective 30% exact-hit target but does not outperform pole for exact winners. The 20 observations are too few to call the rate stable. Figure 6 shows the comparison.

Before Qatar qualifying, the recent-five-race points ranking is Verstappen (108), Antonelli (77) and Norris (75). These are form candidates, not calibrated probabilities. A post-qualifying forecast should update the model with the actual grid, then add track suitability and the event weather forecast. In the absence of that work, no single winner should be claimed with confidence.

### 3.6 Fan and commercial context

Formula 1's 2025 season review reported an 827 million global fanbase (+12%), 6.7 million circuit attendances, 19 sold-out events, about 70 million average weekend viewers and more than 2.3 billion social engagements. These are company-reported aggregates with different definitions; attendance is not unique viewers and engagement is not revenue. The 2025 fan survey had more than 100,000 respondents from 186 countries and was self-selected toward highly engaged fans; its 90% emotional investment, 61% daily engagement and 94% stated five-year follow intention should not be generalized to all viewers.

Liberty Media reported Formula One 2025 revenue of USD 3.873 billion versus USD 3.411 billion in 2024, and adjusted OIBDA of USD 946 million versus USD 791 million. In Q3 2026 revenue was USD 1.115 billion versus USD 869 million with seven versus six events; nine-month revenue was USD 2.496 billion versus USD 2.498 billion with 15 versus 17 events. Revenue is affected by event count, calendar timing, promotion, media rights, sponsorship and accounting recognition. It is not a direct audience measure and cannot show that 2026 technical changes caused a commercial change. No season-complete 2026 audience time series was available at the snapshot.

## 4. Discussion and limitations

The strongest supported conclusion is that 2026 produced a different observable race environment: energy management became a documented strategic consideration; driver comments show disagreement about how enjoyable the cars are; and API-level matched-event counts show more overtake records and pit visits per event than 2025. None identifies the contribution of Active Aero, Overtake Mode, hybrid deployment, tyre changes, or specific FIA amendments by itself.

Important limitations are: (1) OpenF1 is unofficial and API-detected overtakes may not be directly comparable to television/official pass counts; (2) 2025/2026 calendars and circuit conditions differ even in the 19 matched labels; (3) only three races precede the Miami refinements; (4) sampled weather and tyre stint boundaries do not measure tyre degradation; (5) pit timing does not identify a mechanical or crew failure; (6) driver comments are qualitative and selective; (7) audience figures are aggregate and mostly from the prior season; and (8) the winner backtest spans one season and 20 test events.

## 5. Conclusions and next actions

The 2026 season snapshot is analytically rich, but the claim that the new rules caused more overtaking or stronger commercial outcomes is not supported by these data. A grid-informed baseline clears the 30% historical exact-hit benchmark, but the pole-sitter baseline is materially stronger. The remaining two race candidates by recent form are Verstappen, Antonelli and Norris; after Qatar qualifying, use the stronger pole baseline and update weather, tyre, pit and race-control inputs.

Next: collect the Qatar weekend and race after classification; check pit outliers against official documents or video before labeling an error; update the weather from observed session data; validate the regulation versions and event-specific steward decisions; refresh the forecast backtest after each remaining event; and collect 2026 audience/attendance/broadcast figures only when definitions and publication dates are known.

## References

See the evidence register and hyperlinks in the accompanying portfolio. Key sources include Formula 1 official results/standings and season review, FIA 2026 regulation announcements and driver transcript, Pirelli's Qatar tyre preview, Liberty Media SEC filings, Jolpica results, and the OpenF1 historical API documentation.
'''
(OUT/'F1_2026_Research_Paper.md').write_text(paper_md,encoding='utf-8')

# Paper PDF story
paper_story=[P('2026 Formula 1','TitleF1'),P('Race performance, strategy, regulation change and fan/commercial context','H1F1'),P('Pre-Qatar snapshot | 27 November 2026 | 2025 matched-circuit comparison','SubF1'),
 P('Abstract','H1F1'),P(escape(paper_md.split('## Abstract\n\n')[1].split('\n\n## 1. Introduction')[0])),
 P('Executive findings','H1F1'),table([['Question','Finding'],['Championship state',f"Both titles are mathematically decided: {driver_leader['driver_name']} leads by {driver_gap:.0f} points; {team_leader['constructor']} leads by {team_gap:.0f}."],['2025 matched circuits',f"Overtake records {num(matched25['overtakes_api_per_event_mean']):.1f} to {num(matched26['overtakes_api_per_event_mean']):.1f} per race; pit visits {num(matched25['pit_visits_per_event_mean']):.1f} to {num(matched26['pit_visits_per_event_mean']):.1f}. Descriptive, not causal."],['Winner model','40% exact hits and 90% top-three coverage over 20 races; pole sitter baseline: 70% exact hits.'],['Business data','2025 audience metrics are available; no complete 2026 audience series at this cutoff. Revenue is not viewership.']],widths=[35*mm,135*mm]),
 P('1. Research question and scope','H1F1'),P('Across completed 2026 races, how do performance and strategy measures differ from 2025 at shared circuits and around the Miami refinements; what information helps predict race winners; and what can public fan and financial data establish without causal overreach?'),
 P('2. Data and methods','H1F1'),P('The snapshot includes 21 completed 2026 Grand Prix rounds, 462 result rows, 457 qualifying entries and 132 Sprint entries. The 2025 comparator includes 24 rounds, 479 race rows, 479 qualifying rows and 120 Sprint rows. Race plus Sprint points reconcile to both seasons standings snapshots. OpenF1 adds 24,615 2026 lap records, 1,324 stints, 863 pit visits, 3,531 weather observations, 3,878 race-control messages, 10,792 position observations, 538,445 intervals and 5,440 detected overtakes. Nineteen circuit labels are shared. The 2026 split is rounds 1-3 vs Miami onward (rounds 4-21).'),
 P('The winner baseline uses 60% normalized starting-grid score and 40% prior-five-race points, ranked after qualifying. Target-race points are excluded. We compare it with pole sitter and prior championship leader. This is a single-season 20-event backtest, not a validated production forecast.'),
 P('3. Championship state and trend','H1F1'),P(f"After Las Vegas, {driver_leader['driver_name']} had {driver_leader['points']} points against {driver_second['driver_name']}'s {driver_second['points']}; the {driver_gap:.0f}-point gap exceeded the 50 maximum Grand Prix points left. {team_leader['constructor']} led with {team_leader['points']} against {team_second['constructor']}'s {team_second['points']}; the {team_gap:.0f}-point margin exceeded the 100 available. This makes the remaining race winners and final margins the correct forecast targets."),image(p_progress),
 PageBreak(),P('4. Matched circuits and rule timing','H1F1'),P(f"At {len(match)//2} shared circuit labels, API-detected overtakes averaged {num(matched25['overtakes_api_per_event_mean']):.1f} in 2025 and {num(matched26['overtakes_api_per_event_mean']):.1f} in 2026. Pit visits averaged {num(matched25['pit_visits_per_event_mean']):.1f} and {num(matched26['pit_visits_per_event_mean']):.1f}. Mean sampled track temperature was {num(matched25['mean_track_c_per_event_mean']):.1f} C and {num(matched26['mean_track_c_per_event_mean']):.1f} C. Track, conditions, new hardware, data coverage and overtake detection all differ; these are not rule effects."),image(p_overtake),
 P('FIA refinements agreed on April 20 applied from Miami: qualifying recharge fell from 8 to 7 MJ, peak superclip rose from 250 to 350 kW, Boost was capped at +150 kW and MGU-K deployment varied by zone. The June wet-condition update restricted Boost and disabled Overtake in low grip. The three-race initial phase averaged 265.3 detected overtakes and 24.7 pit visits; the later 18 averaged 258.0 and 43.8. Weather and venue mix make this split descriptive only.'),image(p_phase),
 P('5. Tyres, pits and weather','H1F1'),P(f"Across {len(stints):,} stints, mean stint length was {mean(stint_laps):.1f} laps. The {len(pits):,} pit visits had a median stationary stop of {median(pit_seconds):.2f} seconds and a 90th percentile of {sorted(x for x in pit_seconds if x is not None)[int(.9*(sum(x is not None for x in pit_seconds)-1))]:.2f} seconds. {sum(x is not None and x>=5 for x in pit_seconds)} visits lasted at least five seconds. That threshold creates a review list, not an error diagnosis. No session field identifies a missing bolt or mechanical cause."),image(p_pits),image(p_tyres),P(f"The accompanying {len(pit_review)}-row stop-level review queue adds driver/team identity and nearest sampled weather and race-control context within 120 seconds. Separately, {len(lane_exceptions)} lane-duration exceptions exceed 120 seconds; {sum(r['red_flag_message_in_session']=='true' for r in lane_exceptions)} occur in sessions with a red-flag message and one remains unexplained. Both tables are investigation aids only; timing does not prove a crew or mechanical cause."),
 P(f"Weather records include {len(weather):,} timestamped samples. {pct(rain_share)} of nonmissing rainfall flags were positive. This is an observation-weighted share, not a rain probability. The Qatar pre-event forecast on 27 November listed {qatar_weather['forecast_air_temperature_c']} C, {qatar_weather['forecast_rain_chance_percent']}% rain chance and {qatar_weather['forecast_wind_speed_m_s']} m/s wind; it is a third-party forecast, not observed conditions. Pirelli's Qatar preview listed C1/C2/C3 and a 27-lap cap over 57 laps, requiring at least two stops."),
 P(f"For the timestamp join, all {pit_context_stats[2025]['rows']} 2025 and {pit_context_stats[2026]['rows']} 2026 pit visits had a same-session nearest weather sample. Median absolute offsets were {pit_context_stats[2025]['weather_median_s']:.1f} and {pit_context_stats[2026]['weather_median_s']:.1f} seconds; maximum offsets were {pit_context_stats[2025]['weather_max_s']:.1f} and {pit_context_stats[2026]['weather_max_s']:.1f} seconds. A unique pre-stop compound mapped at the lap boundary for {pit_context_stats[2025]['pre_matches']}/{pit_context_stats[2025]['rows']} 2025 and {pit_context_stats[2026]['pre_matches']}/{pit_context_stats[2026]['rows']} 2026 stops. Seven 2025 and two 2026 cases were ambiguous; 24 and 53 were unmatched and remain blank. The table retains the join basis and offset; a nearest sample is contextual, not proof of exact pit-decision conditions or causal impact."),
 PageBreak(),P('6. Driver views and regulation experience','H1F1'),P('Russell said the cars felt nicer after the early-season evolution and flagged tyre pressures; Leclerc preferred the 2025 cars and said energy management still hurt enjoyment on some circuits. In Las Vegas, Antonelli described lifting to preserve Overtake Mode as a battery trade-off that affected his ability to attack. Russell and Norris also described energy deployment, slipstream and positioning as central race decisions. These remarks are attributed qualitative views, not a driver-wide survey or a measured estimate.'),
 P('7. Forecast result','H1F1'),P('The fixed grid-plus-form model selected 8 of 20 winners (40%) and put 18 of 20 winners in its top three (90%). The pole-sitter baseline selected 14 of 20 (70%); prior points leader selected 7 (35%); prior points top three captured 14 (70%). The combined score meets the retrospective 30% threshold but loses to pole for exact hits. A twenty-race sample cannot establish future reliability.'),image(p_forecast),
 P('Before Qatar qualifying, recent-five-race points put Verstappen first at 108, Antonelli second at 77 and Norris third at 75. These scores are not probabilities and do not incorporate circuit suitability, qualifying, weather, tyre allocation or pit strategy. Qualifying should be added before issuing a race winner forecast.'),
 P('8. Fan and financial context','H1F1'),P('F1 reported an 827 million global fanbase, 6.7 million event attendance, 19 sold-out events, around 70 million average weekend viewers and more than 2.3 billion social engagements for 2025. Its 2025 survey collected over 100,000 responses in 186 countries from a highly engaged, self-selected audience. These indicators have different denominators and are not direct demand or profit measures.'),
 P('Liberty Media reported 2025 revenue of USD 3.873 billion and adjusted OIBDA of USD 946 million. Q3 2026 revenue was USD 1.115 billion versus USD 869 million with 7 vs 6 events; nine-month revenue was USD 2.496 billion vs USD 2.498 billion with 15 vs 17 events. Event counts and recognition timing affect comparisons; revenue is not viewing audience, and no causal link to the 2026 rules is established.'),
 P('9. Conclusion and next steps','H1F1'),P('The observed 2026 season has more API-detected overtake records and pit visits per race than the 2025 matched-circuit baseline, but the evidence cannot attribute those shifts to Active Aero, Overtake Mode or the mid-season rules. Driver comments show both positive and negative reactions. The title questions are settled at this cutoff. Use the pole baseline after qualifying, update Qatar and Abu Dhabi with observed weather and race data, and reserve pit-error claims for direct evidence. Collect 2026 viewer and attendance metrics when released with compatible definitions.'),P('Principal limits: unofficial session feed; mismatched event conditions; only three pre-Miami races; time-sampled weather; no direct tyre degradation or pit-cause variables; qualitative driver statements; aggregate audience data; one-season 20-event forecast backtest.'),
 *refs_story()]

paper_pdf=OUT/'F1_2026_Research_Paper.pdf'
doc=SimpleDocTemplate(str(paper_pdf),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=19*mm,title='2026 Formula 1 Season Analysis')
doc.build(paper_story,onFirstPage=footer,onLaterPages=footer)

# Question-answer brief, intended as an executive and portfolio review companion.
qa_story=[P('2026 F1 analysis','TitleF1'),P('Question and answer brief | Snapshot 27 November 2026','SubF1'),P(f"<b>Snapshot answer:</b> The championship titles are settled. {driver_leader['driver_name']} leads by {driver_gap:.0f} points with at most 50 remaining; {team_leader['constructor']} leads by {team_gap:.0f} with at most 100 remaining. The final two race winners and margins remain open.",'CalloutF1')]
qa=[
('1. Who will win the 2026 Drivers and Teams titles?','Both are mathematically decided at this snapshot. The Drivers leader has a 98-point lead with 50 maximum points remaining; Mercedes has a 149-point lead with 100 remaining.'),
('2. What is the current best forecast for Qatar and Abu Dhabi?','Before Qatar qualifying, the recent-five-race points ranking is Verstappen (108), Antonelli (77), Norris (75). This is a form ranking, not a calibrated probability. Add the actual grid and event conditions before issuing the race prediction.'),
('3. Did the new 2026 rules cause more overtaking?','No causal conclusion is supported. The API records average 253.3 overtakes per race at 19 matched circuit labels in 2026 versus 219.5 in 2025. Car design, energy use, tyres, conditions, race events and API definitions all differ.'),
('4. Did the April refinements improve the racing?','The first three races averaged 265.3 API-detected overtakes; Miami onward averaged 258.0. The later phase averaged more pit visits, but the venues and weather also differ and the initial phase has only three races. This is a descriptive split, not a causal effect estimate.'),
('5. What did drivers say about the package?','Views are mixed. Russell described the cars as nicer after early refinements and mentioned tyre pressures. Leclerc preferred 2025 cars and said energy management still reduced enjoyment at some tracks. Las Vegas statements described battery and Overtake Mode trade-offs. These are individual comments, not a representative survey.'),
('6. What can we say about tyres, weather and pit strategy?','The dataset includes 1,324 2026 stints, 863 pit visits and 3,531 weather samples. The paired 2025/26 pit-context table has 1,684 pit visits; each has a nearest same-session weather observation within 52 seconds. One unique pre-stop compound maps at the lap boundary for 790/821 2025 and 808/863 2026 visits; ambiguous or unmatched cases stay blank. These timestamped samples are contextual, not causal. Compound and stint length are observed; degradation is not directly measured.'),
('7. How many pit crew mistakes or missing bolts did we find?','The API does not record that cause. We retained 125 stationary stops of at least five seconds in a review queue enriched with nearest weather and race-control context. We also isolated 78 pit-lane elapsed times above 120 seconds; 77 are in sessions with red-flag messages. These are review candidates and data-quality exceptions, not diagnosed mistakes. Confirming a missing wheel bolt or execution error requires video, an official report or direct evidence.'),
('8. What was the latest Qatar weather forecast at this cutoff?',f"F1Weather.com updated its session forecast at 17:38 UTC on 27 November: 0% rain chance across the listed sessions; the FP2 forecast was {qatar_fp2_forecast['forecast_air_temperature_c']} C with {qatar_fp2_forecast['humidity_percent']}% humidity and {qatar_fp2_forecast['wind_speed_kmh']} km/h wind, while the race forecast was {qatar_race_forecast['forecast_air_temperature_c']} C with {qatar_race_forecast['humidity_percent']}% humidity and {qatar_race_forecast['wind_speed_kmh']} km/h wind. These are third-party forecasts, not observations. The earlier race-only snapshot listed 24.1 C and 4.3 m/s wind but has no retrieval time, so preserve it separately and convert units before comparison."),
('9. Can we claim the 2026 rules increased fan demand or revenue?','No. F1 reported 2025 audience and attendance measures; Liberty Media 2026 revenue is affected by event counts and timing. There is no season-complete 2026 audience series in this snapshot and no causal analysis connecting rule changes to viewing.'),
('10. Did the winner model meet the 30% target?','In 20 chronological race tests, the grid-plus-prior-five-race-points score hit the exact winner 8 times (40%) and placed 18 winners in its top three (90%). But pole sitter hit 14 winners (70%). The model clears the retrospective benchmark but is not the best exact-winner baseline and is not proven for the two remaining races.'),
('11. What is the project conclusion on DRS replacement and Active Aero?','The 2026 package replaced the former DRS-based aid with Active Aero and Overtake Mode. Driver accounts make energy management a salient race factor. Overtake totals alone cannot identify the effect of that system.'),
('12. What is still needed after Qatar and Abu Dhabi?','Refresh results after classifications, collect actual session weather, inspect flagged pit visits against primary evidence, update the two-race forecast, then rerun backtests. Add 2026 audience figures once published with comparable definitions.'),
]
for q,a in qa:qa_story += [P(q,'H2F1'),P(escape(a))]
qa_story += [image(p_forecast,150*mm),PageBreak(),*refs_story()]
qa_pdf=OUT/'F1_2026_Question_Answers.pdf'
SimpleDocTemplate(str(qa_pdf),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=19*mm,title='2026 F1 Question and Answer Brief').build(qa_story,onFirstPage=footer,onLaterPages=footer)

print('Created PDFs:',paper_pdf,qa_pdf)
print('Charts:',*[p.name for p in CHARTS.glob('*.png')])
print('Key statistics: matched overtake mean',matched25['overtakes_api_per_event_mean'],matched26['overtakes_api_per_event_mean'],'pit median',median(pit_seconds),'forecast',metrics[0])
