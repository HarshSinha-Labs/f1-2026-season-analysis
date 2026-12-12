"""Build a dated Qatar validation edition and Abu Dhabi pre-weekend candidate list."""
from pathlib import Path
import csv, shutil
from collections import defaultdict
from datetime import datetime
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'/'f1_2026_portfolio'; DATA=ROOT/'data'
OUT.mkdir(parents=True,exist_ok=True)
VAL=DATA/'validation'; VAL.mkdir(parents=True,exist_ok=True)
SCORE=OUT/'F1_2026_Qatar_Post_Race_Validation_2026-12-01.csv'
SCOREDATA=VAL/'qatar_race_day_validation_2026-12-01.csv'
shutil.copyfile(SCORE,SCOREDATA)

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(path,rows):
    if not rows:return
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

# A pre-weekend shortlist only: observed latest four completed GPs plus Qatar's official points,
# and the same driver's 2025 Abu Dhabi points. No grid, weather, or win probability is fabricated.
race=read(DATA/'processed'/'race_results_2026.csv')
qatar=read(SCOREDATA)
recent=defaultdict(float); identity={}
for r in race:
    if int(r['round'])>=18:
        recent[r['driver_code']]+=float(r['points'] or 0); identity[r['driver_code']]=r
for r in qatar:
    recent[r['driver_code']]+=float(r['actual_gp_points'] or 0)
    identity.setdefault(r['driver_code'],{'driver_name':r['driver'],'constructor':r['constructor']})
venue={r['driver_code']:float(r['points'] or 0) for r in read(DATA/'processed'/'race_results_2025.csv') if r['race_name']=='Abu Dhabi Grand Prix'}
maxform=max(recent.values()) or 1; maxvenue=max(venue.values()) or 1
rows=[]
for code,form in recent.items():
    base=identity[code]; vp=venue.get(code,0)
    fs=form/maxform; vs=vp/maxvenue
    score=.65*fs+.35*vs
    rows.append({'forecast_edition':'abu_dhabi_pre_weekend_candidate_shortlist_2026-12-01','cutoff_local':'2026-12-01 Asia/Calcutta','race_date':'2026-12-06','candidate_rank':0,'driver_code':code,'driver_name':base['driver_name'],'constructor':base['constructor'],'recent_form_rounds':'18-22; Qatar official points appended to rounds 18-21','recent_five_gp_points':round(form,2),'abu_dhabi_2025_points':round(vp,2),'normalized_recent_form':round(fs,5),'normalized_venue_result':round(vs,5),'composite_score':round(score,5),'winner_probability':'','status':'Pre-weekend shortlist; not a final race-winner prediction','limitations':'No 2026 Abu Dhabi qualifying/grid, race-weekend weather, tyre allocation or practice long-run evidence included; score is not a probability.'})
rows.sort(key=lambda x:(-x['composite_score'],x['driver_code']))
for i,r in enumerate(rows,1):r['candidate_rank']=i
CAND=VAL/'abu_dhabi_candidate_shortlist_2026-12-01.csv';write(CAND,rows)
BACKTEST=read(VAL/'abu_dhabi_candidate_weight_backtest_summary_2026-12-01.csv')

# Keep the original 20-event benchmark immutable; store its one-event extension separately.
ext=[
 {'benchmark':'Grid + prior-five-GP points, 60:40','period':'Original through Las Vegas','exact_winner_hits':8,'races':20,'exact_winner_rate':.4,'winner_top3_hits':18,'winner_top3_rate':.9,'Qatar_increment':'0 exact; 1 top-three','source':'data/processed/race_winner_backtest_metrics_2026.csv'},
 {'benchmark':'Grid + prior-five-GP points, 60:40','period':'Chronological extension through Qatar','exact_winner_hits':8,'races':21,'exact_winner_rate':8/21,'winner_top3_hits':19,'winner_top3_rate':19/21,'Qatar_increment':'Blend ranked Verstappen 1st, Antonelli 2nd; actual winner Antonelli','source':'Qatar official grid + rounds 17-21 points; post-race validation ledger'},
 {'benchmark':'Pole-sitter baseline','period':'Original through Las Vegas','exact_winner_hits':14,'races':20,'exact_winner_rate':.7,'winner_top3_hits':'','winner_top3_rate':'','Qatar_increment':'0 exact; Russell finished P2','source':'data/processed/race_winner_backtest_metrics_2026.csv'},
 {'benchmark':'Pole-sitter baseline','period':'Chronological extension through Qatar','exact_winner_hits':14,'races':21,'exact_winner_rate':14/21,'winner_top3_hits':'','winner_top3_rate':'','Qatar_increment':'0 exact; pole sitter Russell finished P2','source':'Official Qatar starting grid and final classification'},
 {'benchmark':'Qatar race-day grid-following pick','period':'Single event, 2026 Qatar','exact_winner_hits':0,'races':1,'exact_winner_rate':0,'winner_top3_hits':2,'winner_top3_rate':2/3,'Qatar_increment':'Russell P2; Antonelli P1; podium pick coverage 2/3','source':'F1_2026_Qatar_Post_Race_Validation_2026-12-01.csv'}]
MET=VAL/'forecast_accuracy_update_2026-12-01.csv';write(MET,ext)

# Append dated, idempotent entries to source and transformation registers.
src=ROOT/'source-register.csv'; sources=read(src)
for row in [
 {'source_id':'SRC-031','topic':'Qatar final classification','source':'https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_final_race_classification.pdf','title_or_endpoint':'2026 Qatar Grand Prix Final Race Classification, FIA Doc 50','coverage_or_use':'Official race order, classification and points; used to score the frozen 2026-11-29 race-day prediction','limitations':'Final classification is event evidence; does not establish why an incident occurred beyond the document text','collection_status':'Retrieved for post-race validation 2026-12-01'},
 {'source_id':'SRC-032','topic':'Qatar race narrative','source':'https://www.formula1.com/en/latest/article/antonelli-wins-qatar-grand-prix-as-car-damage-denies-mercedes-team-mate-russell-a-shot-at-victory.61oCN0LccWDDdxuxJJo8nT','title_or_endpoint':'Antonelli wins Qatar Grand Prix as car damage denies Russell shot at victory','coverage_or_use':'Race narrative on Russell damage, debris-removal pit stop and Mercedes VSC double-stack','limitations':'Publisher race report; narrative context does not quantify a causal counterfactual','collection_status':'Retrieved for post-race error review 2026-12-01'},
 {'source_id':'SRC-033','topic':'Abu Dhabi final race schedule','source':'https://www.formula1.com/en/latest/article/formula-1-etihad-airways-abu-dhabi-grand-prix-2026.5mmDojxBdiltjPgeIxAKOq','title_or_endpoint':'Official Formula 1 Abu Dhabi Grand Prix 2026 timetable','coverage_or_use':'Confirms season finale takes place over 4-6 December 2026, race on 6 December','limitations':'Session schedule can change; no 2026 weekend conditions in 1 December candidate shortlist','collection_status':'Retrieved 2026-12-01'}]:
 if not any(x['source_id']==row['source_id'] for x in sources):sources.append(row)
write(src,sources)
log=DATA/'documentation'/'transformation_log.csv'; logs=read(log)
entry={'step_id':'T_POST_QATAR_01','phase':'Post-race validation and forecast review','input_data':'F1_2026_Qatar_Race_Day_Prediction_2026-11-29.csv; FIA Qatar final classification; rounds 18-21 processed race points; 2025 Abu Dhabi results','script_or_method':'scripts/build_post_qatar_update.py','cleaning_transformation_sorting':'Preserved forecast cutoff; joined 22 predicted drivers to FIA classified results by driver_code; retained DNFs as non-numeric positions; computed absolute position/points errors; appended official Qatar points to rounds 18-21 for a five-race Abu Dhabi candidate shortlist; normalized candidate features against within-list maxima.','output_data':'data/validation/qatar_race_day_validation_2026-12-01.csv; data/validation/forecast_accuracy_update_2026-12-01.csv; data/validation/abu_dhabi_candidate_shortlist_2026-12-01.csv; outputs/f1_2026_portfolio/F1_2026_Qatar_Error_Review_and_Abu_Dhabi_Model_Update_2026-12-01.docx/.pdf','quality_check_and_limit':'22/22 drivers join; original pre-race prediction and 20-race benchmark unchanged; candidate ranking is not a calibrated win probability and omits grid, weekend weather, tyre allocation and practice long-run data.','rerun_instruction':'python scripts/build_post_qatar_update.py; regenerate workbook and reports using README build steps.','analysis_cutoff':'Post-race evidence retrieved 2026-12-01; Abu Dhabi candidate cutoff 2026-12-01 Asia/Calcutta','log_status':'Implemented; validation edition'}
if not any(x['step_id']==entry['step_id'] for x in logs):logs.append(entry)
write(log,logs)

# Update the maintained full report with a clearly dated validation section; retain its original cutoff.
report=OUT/'F1_2026_Full_Analysis_Report_Forecast_Edition.md'
text=report.read_text(encoding='utf-8')
marker='## Qatar post-race validation and real-world accuracy — 2026-12-01'
if marker not in text:
    insert='''\n\n## Qatar post-race validation and real-world accuracy — 2026-12-01\n\nThis dated section is a post-forecast addendum. It does not change the original information cutoff (2026-11-27 19:51:24 UTC), the frozen Qatar pre-race edition, or the original 20-race backtest. The FIA final classification records Antonelli P1, Russell P2 and Piastri P3. The separate 2026-11-29 race-day grid-following forecast selected Russell to win. Its observed exact-winner accuracy for Qatar was therefore **0/1 (0%)**. Podium-driver coverage was 2/3 (66.7%); exact podium positions were 0/3; top-ten coverage was 9/10 (90%); exact classified-position matches were 3/22 starters; position MAE was 1.68 places over 19 numeric classified positions; driver-points MAE was 2.00 points per driver. The row-level ledger is retained in `data/validation/qatar_race_day_validation_2026-12-01.csv`.\n\nThe prior **40%** blended-model and **70%** pole-baseline figures were accurate for their original 20-race calculation through Las Vegas. They were not the Qatar race-day forecast's accuracy or a promise of future performance. In a chronological extension using Qatar's official grid and prior-five-GP points, the unchanged 60:40 model remains at 8/21 = **38.1%** exact winners (19/21 = 90.5% winner-in-top-three coverage); the pole-sitter comparator is 14/21 = **66.7%** exact winners. The separate Qatar grid-following pick itself was 0/1 on the winner. One race is too small to establish a stable future rate.\n\nF1's race report says Russell's car damage/debris removal led to a pit stop exceeding ten seconds, while Mercedes also double-stacked under an early VSC. These are relevant event mechanisms, not a measured counterfactual that proves Russell otherwise would have won. The prediction error review therefore distinguishes forecast design limitations (assuming grid order maps to finish order and no finish-status uncertainty) from race-specific disruption. A long stop is not evidence of a missing bolt or crew mistake.\n\n### Abu Dhabi final-race model update\n\nThe Qatar review changes the decision rule, not the historical score: use the pole/grid baseline as the primary exact-winner comparator because it has outperformed the 60:40 blend in the available same-season test. Keep recent form and 2025 Abu Dhabi performance as a candidate shortlist, not as win probabilities. The dated 1 December shortlist appends official Qatar points to rounds 18–21 and normalizes 65% recent five-race points with 35% 2025 Abu Dhabi points. It is explicitly provisional: no Abu Dhabi qualifying/grid, weekend weather, tyre allocation or practice long-run evidence was available in this cutoff. The final race-day edition should be refreshed after qualifying and a current weather check, and should show a primary grid-based winner pick plus alternate scenarios. Weather, tyre, pit-time, VSC/SC, damage and retirement cases must be labeled as scenario assumptions unless calibrated evidence supports a probability.\n\nCorrective actions: (1) retain the 60:40 benchmark for comparability but do not present it as the preferred exact-winner model; (2) add classification/retirement uncertainty to position and points evaluation; (3) report winner, podium, top-ten and error metrics separately; (4) use qualifying/grid as the primary winner signal and recent form/venue as supporting evidence; (5) update tyre, weather, pit-stop and race-control context only from dated event sources; (6) freeze a fresh Abu Dhabi forecast before lights out and score it against the FIA classification afterward. These changes improve transparency and baseline selection; they do not guarantee higher accuracy.\n\nSources: [FIA Qatar final classification](https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_final_race_classification.pdf); [F1 Qatar race report](https://www.formula1.com/en/latest/article/antonelli-wins-qatar-grand-prix-as-car-damage-denies-mercedes-team-mate-russell-a-shot-at-victory.61oCN0LccWDDdxuxJJo8nT); [official Abu Dhabi 2026 timetable](https://www.formula1.com/en/latest/article/formula-1-etihad-airways-abu-dhabi-grand-prix-2026.5mmDojxBdiltjPgeIxAKOq).\n'''
    text=text.replace('## 10. Limitations and next research',insert+'\n## 10. Limitations and next research')
    text=text.replace('After Qatar and Abu Dhabi are officially classified, preserve this edition and create a separate validation report. Calculate exact winner and top-three coverage, event-points MAE, rank error and comparison with pole and prior-points baselines. Document handling of retirements, penalties, red flags, ties and classification revisions. Refresh audience information only with clearly comparable measures. Do not update the frozen forecast itself.','Qatar has been validated in a dated addendum; Abu Dhabi remains the final forecast and validation event. Preserve all existing forecast cutoffs and create a separate post-race scorecard after Abu Dhabi. Calculate exact winner and top-three coverage, event-points MAE, rank error and comparison with pole and prior-points baselines. Document handling of retirements, penalties, red flags, ties and classification revisions. Refresh audience information only with clearly comparable measures. Do not update frozen forecasts.')
    report.write_text(text,encoding='utf-8')

# Separate error review / decision memo.
DOCX=OUT/'F1_2026_Qatar_Error_Review_and_Abu_Dhabi_Model_Update_2026-12-01.docx'
d=Document();sec=d.sections[0];sec.top_margin=Inches(.65);sec.bottom_margin=Inches(.65);sec.left_margin=Inches(.75);sec.right_margin=Inches(.75)
d.styles['Normal'].font.name='Aptos';d.styles['Normal'].font.size=Pt(10);d.styles['Normal'].font.color.rgb=RGBColor(35,43,52)
for nm,sz in [('Title',20),('Heading 1',14),('Heading 2',11)]:d.styles[nm].font.name='Aptos Display';d.styles[nm].font.size=Pt(sz);d.styles[nm].font.bold=True
f=sec.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.CENTER;f.add_run('F1 2026 forecast review | 1 December 2026 | ');field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');f._p.append(field)
d.add_paragraph('Qatar Forecast Error Review and Abu Dhabi Model Update',style='Title')
d.add_paragraph('Decision memo based on the frozen 29 November race-day forecast and FIA final classification')
d.add_paragraph('Purpose: identify what the Qatar forecast got wrong, separate model design weaknesses from race-specific events, and define a more defensible final-race workflow. The goal is improved decision quality; no accuracy gain is guaranteed.')
d.add_heading('1. Observed score',level=1)
scorelines=[('Winner pick','George Russell','Kimi Antonelli','Miss; 0/1 exact winners (0%)'),('Podium coverage','Russell, Antonelli, Norris','Antonelli, Russell, Piastri','2/3 drivers covered; 0/3 exact places'),('Top ten','10 predicted','10 classified','9/10 predicted drivers in actual top ten'),('Exact places','22 starter positions','19 numeric classified places','3/22 exact; position MAE 1.68 over classified finishers'),('Points','Grid-order GP points','Official GP points','Driver-points MAE 2.00')]
t=d.add_table(rows=1,cols=4);t.style='Table Grid';t.alignment=WD_TABLE_ALIGNMENT.CENTER
for i,h in enumerate(['Measure','Forecast','Official outcome','Assessment']):t.rows[0].cells[i].text=h
for row in scorelines:
 c=t.add_row().cells
 for i,v in enumerate(row):c[i].text=v
for ri,row in enumerate(t.rows):
 for cell in row.cells:
  cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
  sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'17365D' if ri==0 else ('EFF4F8' if ri%2==0 else 'FFFFFF'));cell._tc.get_or_add_tcPr().append(sh)
  for p in cell.paragraphs:
   for run in p.runs:
    run.font.size=Pt(8.5)
    if ri==0:run.font.bold=True;run.font.color.rgb=RGBColor(255,255,255)
d.add_heading('2. What contributed to the miss',level=1)
for h,b in [
 ('A. Grid was treated as finishing order','The race-day file used the penalty-adjusted grid as a grid-following baseline. This is a transparent baseline, but it implicitly gives every starter the grid position as the final position, with no overtaking, strategy response, damage, retirement, safety-car effect or pit execution variation. It produced good top-ten membership but weak exact positions.'),
 ('B. No uncertainty or scenario layer in the frozen CSV','There was one finish order and one points projection. A single line cannot represent alternate race paths such as a VSC, a slow stop, changing weather, tyre degradation, or a retirement. The HTML explorer has assumption sliders, but they are not calibrated probabilities and were not part of the frozen Qatar pick.'),
 ('C. Race-specific disruption affected a front-runner','F1 reports that Russell’s damaged car/debris led to a pit stop exceeding ten seconds; an early VSC also brought Mercedes into a double-stack. This is plausible context for his loss of the win, not proof of what the result would have been without either event.'),
 ('D. The earlier pre-qualifying rank did not resolve uncertainty','The 27 November forecast ranked Verstappen first; he finished P4. The later race-day pick changed to Russell from the grid. These were distinct forecast editions and should be scored separately; neither justifies quietly editing the other.'),
 ('E. Small sample and metric discipline','The historical 40% blend and 70% pole baseline used only 20 same-season test races. After Qatar, their chronological extensions are 38.1% (8/21) and 66.7% (14/21). The Qatar race-day pick itself is 0/1 for the winner. A single miss should change our workflow and comparator choice, not trigger an arbitrary new coefficient.')]:
 d.add_heading(h,level=2);d.add_paragraph(b)
d.add_heading('3. Corrective actions for Abu Dhabi',level=1)
actions=[('Primary winner baseline','Use the official qualifying/grid order as primary exact-winner comparator. Pole outperformed both the 60:40 and 65:35 heuristics in the available 2026 comparisons; it is a baseline, not a certainty.'),('Candidate shortlist','Retain recent five-GP points and 2025 Abu Dhabi result as a reference-only shortlist. Its retrospective score was weak; do not use it as the headline winner pick or call its score a probability.'),('Scenario panel','Create clearly labeled base, wet/variable-weather, tyre-strategy, pit-loss and VSC/SC scenarios from dated inputs. Keep scenario output separate from the headline pick.'),('Operational/incident risk','Show driver/car classification risk and explain that incident likelihood is unknown unless supportable historical event-rate data are assembled. Do not invent a “missing bolt” probability.'),('Forecast freeze','Publish a dated final Abu Dhabi CSV/PDF after qualifying and a weather refresh, before lights out. Retain the 1 December candidate ranking as an earlier edition.'),('Scoring','After the race, compare winner, podium coverage, exact positions, top ten, points MAE and retirement/classification separately against pole and other baselines.')]
for name,desc in actions:d.add_paragraph(f'{name}: {desc}',style='List Bullet')
shortlist_heading=d.add_heading('4. Abu Dhabi pre-weekend candidate shortlist',level=1)
shortlist_heading.paragraph_format.page_break_before=True
d.add_paragraph('This is an interim shortlist, not the final race prediction. It uses results from rounds 18–21 plus Qatar’s official points for recent form (65%), and 2025 Abu Dhabi points (35%). A retrospective 2026 diagnostic found this formula selected 3/16 winners and captured 20/48 podium slots, compared with 11/16 and 29/48 for grid order. The weights were specified after those season outcomes were visible, so this is not independent validation; retain the shortlist as reference-only. No 2026 Abu Dhabi grid, weekend weather, tyre allocation or long-run data are included. Candidate ranks are not probabilities.')
short=[]
for r in rows[:8]:short.append((r['candidate_rank'],r['driver_name'],r['recent_five_gp_points'],r['abu_dhabi_2025_points'],r['composite_score']))
tt=d.add_table(rows=1,cols=5);tt.style='Table Grid'
for i,h in enumerate(['Rank','Driver','Recent 5 GP pts','2025 Abu Dhabi pts','Score (not probability)']):tt.rows[0].cells[i].text=h
for row in short:
 c=tt.add_row().cells
 for i,v in enumerate(row):c[i].text=str(v)
d.add_paragraph('Full driver list and component fields: data/validation/abu_dhabi_candidate_shortlist_2026-12-01.csv.')
d.add_heading('5. 65/35 shortlist model gate',level=1)
d.add_paragraph('The pre-weekend 65/35 candidate formula was checked against penalty-adjusted grid order on 2026 rounds 6–21, using only each event’s five preceding Grands Prix and the matching 2025 venue result as features. The 16-event sample is retrospective and the weights were selected after the season outcomes were visible, so it cannot establish independent predictive performance.')
bt={r['method']:r for r in BACKTEST}
bt_rows=[]
for key,label in [('shortlist','65/35 shortlist'),('grid','Grid order')]:
 r=bt[key]
 bt_rows.append((label,f"{r['exact_winner_hits']}/{r['events']} ({float(r['exact_winner_rate']):.1%})",f"{r['winner_top3_hits']}/{r['events']} ({float(r['winner_top3_rate']):.1%})",f"{r['podium_slots_captured']}/48 ({float(r['podium_slot_precision']):.1%})",f"{r['exact_podium_sets']}/{r['events']} ({float(r['exact_podium_set_rate']):.1%})"))
bt_table=d.add_table(rows=1,cols=5);bt_table.style='Table Grid';bt_table.alignment=WD_TABLE_ALIGNMENT.CENTER
for i,h in enumerate(['Method','Exact winner','Winner in top three','Podium slots','Exact podium sets']):bt_table.rows[0].cells[i].text=h
for row in bt_rows:
 c=bt_table.add_row().cells
 for i,v in enumerate(row):c[i].text=str(v)
d.add_paragraph('The 65/35 method trails grid order on each metric shown. Keep it as a reference-only ranking. It does not produce win probabilities, and this post-hoc result is not a reliable future-accuracy estimate. See the model-gate memo and event-level ledger for full details.')
d.add_heading('6. Accuracy claims clarified',level=1)
d.add_paragraph('The original benchmark rates were arithmetically correct for the 20-race cutoff: grid plus recent points 8/20 = 40%; pole sitter 14/20 = 70%. Adding Qatar chronologically gives 8/21 = 38.1% and 14/21 = 66.7%. The live Qatar grid-only forecast had 0% winner accuracy for its one observed race. Do not conflate these three quantities or present any as a reliable future guarantee.')
def add_link(p,label,url):
 rel=p.part.relate_to(url,RT.HYPERLINK,is_external=True)
 h=OxmlElement('w:hyperlink');h.set(qn('r:id'),rel)
 r=OxmlElement('w:r');pr=OxmlElement('w:rPr');color=OxmlElement('w:color');color.set(qn('w:val'),'0563C1');pr.append(color);u=OxmlElement('w:u');u.set(qn('w:val'),'single');pr.append(u);r.append(pr)
 tx=OxmlElement('w:t');tx.text=label;r.append(tx);h.append(r);p._p.append(h)
d.add_heading('Sources and audit trail',level=1)
p=d.add_paragraph('Official evidence: ');add_link(p,'FIA final classification','https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_final_race_classification.pdf');p.add_run('; ');add_link(p,'F1 Qatar race report','https://www.formula1.com/en/latest/article/antonelli-wins-qatar-grand-prix-as-car-damage-denies-mercedes-team-mate-russell-a-shot-at-victory.61oCN0LccWDDdxuxJJo8nT');p.add_run('; ');add_link(p,'Abu Dhabi timetable','https://www.formula1.com/en/latest/article/formula-1-etihad-airways-abu-dhabi-grand-prix-2026.5mmDojxBdiltjPgeIxAKOq')
d.add_paragraph('Audit files: frozen prediction CSV in outputs/f1_2026_portfolio; scored ledger and benchmark extension in data/validation; candidate-level details in abu_dhabi_candidate_shortlist_2026-12-01.csv; 65/35 model-gate memo and event ledger in data/validation.')
d.core_properties.title='Qatar Forecast Error Review and Abu Dhabi Model Gate';d.core_properties.subject='Post-race predictive performance review and next-race workflow';d.save(DOCX)
print('Created',DOCX,'and',CAND,'and updated dated registers/report')
