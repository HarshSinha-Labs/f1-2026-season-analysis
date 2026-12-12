from pathlib import Path
import csv
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'/'f1_2026_portfolio'
PRED=OUT/'F1_2026_Qatar_Race_Day_Prediction_2026-11-29.csv'
DOCX=OUT/'F1_2026_Qatar_Post_Race_Validation_2026-12-01.docx'
CSV=OUT/'F1_2026_Qatar_Post_Race_Validation_2026-12-01.csv'
# FIA final classification, Doc 50, dated 29 November 2026.
actual={
'ANT':(1,25,'Classified'),'RUS':(2,18,'Classified'),'PIA':(3,15,'Classified'),
'VER':(4,12,'Classified'),'NOR':(5,10,'Classified'),'HAM':(6,8,'Classified'),
'LEC':(7,6,'Classified'),'HAD':(8,4,'Classified'),'LAW':(9,2,'Classified'),
'BOR':(10,1,'Classified'),'BEA':(11,0,'Classified'),'HUL':(12,0,'Classified'),
'COL':(13,0,'Classified'),'GAS':(14,0,'Classified'),'SAI':(15,0,'Classified'),
'CAM':(16,0,'Classified'),'ALB':(17,0,'Classified'),'PER':(18,0,'Classified'),
'BOT':(19,0,'Classified'),'ALO':('',0,'DNF'),'STR':('',0,'DNF'),'LIN':('',0,'DNF')}

pred=list(csv.DictReader(PRED.open(encoding='utf-8-sig',newline='')))
scored=[]
for r in pred:
    code=r['driver_code']; pos,pts,status=actual[code]
    pp=int(r['predicted_finish']); ppts=int(r['predicted_gp_points'])
    pe=abs(pp-int(pos)) if pos!='' else ''
    scored.append({**r,'actual_finish':pos,'classification_status':status,'actual_gp_points':pts,
                   'absolute_position_error':pe,'absolute_points_error':abs(ppts-pts),
                   'exact_position_hit':int(pos!='' and pp==int(pos))})
fields=list(scored[0].keys())
with CSV.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(scored)

predpod={r['driver_code'] for r in pred if int(r['predicted_finish'])<=3}
actpod={c for c,(pos,_,_) in actual.items() if pos in (1,2,3)}
predtop10={r['driver_code'] for r in pred if int(r['predicted_finish'])<=10}
acttop10={c for c,(pos,_,_) in actual.items() if pos!='' and 1<=int(pos)<=10}
poserrs=[int(r['absolute_position_error']) for r in scored if r['absolute_position_error']!='']
point_errors=[int(r['absolute_points_error']) for r in scored]
exact=[r['driver_code'] for r in scored if int(r['exact_position_hit'])]
pred_team={};actual_team={}
for r in scored:
    t=r['constructor'];pred_team[t]=pred_team.get(t,0)+int(r['predicted_gp_points']);actual_team[t]=actual_team.get(t,0)+int(r['actual_gp_points'])
team_abs=sum(abs(pred_team.get(t,0)-actual_team.get(t,0)) for t in set(pred_team)|set(actual_team))

def shade(c,color):
    x=OxmlElement('w:shd');x.set(qn('w:fill'),color);c._tc.get_or_add_tcPr().append(x)
def table_style(t,size=8.2):
    t.style='Table Grid';t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=True
    for ri,row in enumerate(t.rows):
        for c in row.cells:
            c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if ri==0:shade(c,'17365D')
            elif ri%2==0:shade(c,'EFF4F8')
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(0)
                for run in p.runs:
                    run.font.name='Aptos';run.font.size=Pt(size)
                    if ri==0:run.font.bold=True;run.font.color.rgb=RGBColor(255,255,255)
def add_table(d,headers,rows,size=8.2):
    t=d.add_table(rows=1,cols=len(headers))
    for j,v in enumerate(headers):t.rows[0].cells[j].text=str(v)
    for row in rows:
        c=t.add_row().cells
        for j,v in enumerate(row):c[j].text=str(v)
    table_style(t,size);return t

d=Document();s=d.sections[0];s.page_width=Inches(8.5);s.page_height=Inches(11);s.top_margin=Inches(.62);s.bottom_margin=Inches(.6);s.left_margin=Inches(.68);s.right_margin=Inches(.68)
d.styles['Normal'].font.name='Aptos';d.styles['Normal'].font.size=Pt(9.5);d.styles['Normal'].font.color.rgb=RGBColor(35,43,52);d.styles['Normal'].paragraph_format.space_after=Pt(5)
for name,size in [('Title',21),('Heading 1',14),('Heading 2',10.5)]:
    st=d.styles[name];st.font.name='Aptos Display';st.font.size=Pt(size);st.font.bold=True;st.font.color.rgb=RGBColor(0,0,0)
    ppr=st._element.get_or_add_pPr();b=ppr.find(qn('w:pBdr'));ppr.remove(b) if b is not None else None
fp=s.footer.paragraphs[0];fp.alignment=1;fp.add_run('Qatar GP post-race validation • 1 December 2026 • ');fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');fp._p.append(fld)
d.add_paragraph('2026 Qatar Grand Prix Post-Race Validation',style='Title')
d.add_paragraph('Frozen forecast compared with the FIA final classification')
d.add_paragraph('The 29 November race-day forecast predicted George Russell to win from pole, with Russell, Kimi Antonelli and Lando Norris on the podium. The official result was Antonelli, Russell and Oscar Piastri. The winner call missed; two of the three predicted podium drivers finished on the podium.')
d.add_heading('Race-day forecast score',level=1)
metrics=[
('Winner hit','0 / 1 (0%)','Russell was forecast first; official result P2.'),
('Predicted podium coverage','2 / 3 (66.7%)','Russell and Antonelli; Norris finished P5.'),
('Exact podium positions','0 / 3','Antonelli won, Russell was second, Piastri third.'),
('Top-10 coverage','9 / 10 (90%)','Lindblad was the one forecast top-ten driver not classified; Bortoleto finished P10.'),
('Exact finishing positions','3 / 22 starters (13.6%)','Leclerc P7, Bearman P11 and Albon P17 matched exactly.'),
('Position MAE','32 / 19 = 1.68 places','Mean absolute error over 19 numerically classified finishers; 3 DNFs have no numeric classification position.'),
('Driver-points MAE','44 / 22 = 2.00 points','Includes all entrants; DNF/non-scoring drivers receive zero official race points.'),
('Constructor-points MAE','14 / 11 = 1.27 points','Absolute error averaged across the 11 constructors.')]
add_table(d,['Metric','Score','Reading'],metrics,8.1)
d.add_page_break()
d.add_heading('Predicted versus official result',level=1)
d.add_paragraph('Position error is shown only where the FIA assigned a numeric classified position. Points error uses the official final race points.')
rows=[]
for r in scored:
    rows.append((r['predicted_finish'],r['driver'],r['predicted_gp_points'],r['actual_finish'] or 'DNF',r['actual_gp_points'],r['absolute_position_error'] if r['absolute_position_error']!='' else '—',r['absolute_points_error']))
add_table(d,['Pred.','Driver','Pred. pts','Official','Actual pts','Pos. error','Pts error'],rows,7.6)
d.add_page_break()
d.add_paragraph('Historical benchmark claims and Qatar extension',style='Heading 1')
d.add_paragraph('The earlier 40% and 70% figures were calculated correctly for the frozen benchmark of 20 races through Las Vegas. They describe two historical methods, not the accuracy of the later Qatar race-day forecast. After adding Qatar as the next chronological event, both exact-winner rates fall because neither method selected Antonelli as its top pick.')
bench=[
('Grid + prior-five-GP points, 60:40','8 / 20 = 40.0%','8 / 21 = 38.1%','Qatar rank: Verstappen 1st; Antonelli 2nd. Winner missed; actual winner remained in top three.'),
('Pole-sitter baseline','14 / 20 = 70.0%','14 / 21 = 66.7%','Qatar pole sitter Russell finished P2, so the exact-winner baseline missed.'),
('Prior championship-points leader','7 / 20 = 35.0%','Not recalculated here','Different comparator; not the race-day forecast.')]
add_table(d,['Method','Frozen benchmark through Las Vegas','After Qatar extension','Qatar result'],bench,7.8)
d.add_paragraph('Thus, “40%” and “70%” were right as arithmetic for the original 20-race table. They should not be presented as guaranteed future accuracy. The like-for-like chronological extension is 38.1% for the 60:40 model and 66.7% for the pole baseline after 21 scored races. The Qatar race-day grid-only pick itself went 0/1 on the winner, 2/3 on podium coverage and 9/10 on top-ten coverage.')
d.add_heading('What happened in Qatar',level=2)
d.add_paragraph('Antonelli won, Russell finished second, and Piastri completed the podium. F1 reports Russell led until the second pit sequence, when the team spent more than 10 seconds trying to remove debris from his damaged car; an early Virtual Safety Car also brought Mercedes into a double-stack stop. That race-specific disruption helps explain why the grid-following order missed the winner, but it does not turn the forecast into a successful winner pick. The earlier pre-qualifying pick of Verstappen finished P4.')
d.add_heading('Benchmark extension method',level=2)
d.add_paragraph('The 60:40 formula was re-applied without changing its weights: 60% grid score plus 40% share of points in the five prior Grands Prix, using the official Qatar starting grid and results through Las Vegas. It ranked Verstappen first, Antonelli second, Norris third and Russell fourth. Qatar adds zero exact hits and one top-three winner hit to the original 20-race totals. The pole baseline adds zero exact hits. This is a one-event sequential extension in the same season, not a separate multi-season validation set.')
d.add_heading('Race-day prediction provenance',level=2)
d.add_paragraph('The original prediction remains unchanged at outputs/f1_2026_portfolio/F1_2026_Qatar_Race_Day_Prediction_2026-11-29.pdf. Its cutoff was 2026-11-29 11:32:29 UTC. The scored row-level ledger is in F1_2026_Qatar_Post_Race_Validation_2026-12-01.csv.')
d.add_heading('Sources',level=2)
for label,url in [
('FIA final race classification, Doc 50','https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_final_race_classification.pdf'),
('Official Formula 1 race results','https://www.formula1.com/en/results/2026/races/1301/qatar/race-result'),
('F1 race report on Russell’s debris damage and stop','https://www.formula1.com/en/latest/article/antonelli-wins-qatar-grand-prix-as-car-damage-denies-mercedes-team-mate-russell-a-shot-at-victory.61oCN0LccWDDdxuxJJo8nT')]:
    p=d.add_paragraph(style='List Bullet');p.add_run(label+': ').bold=True;p.add_run(url)
d.core_properties.title='2026 Qatar Grand Prix Post-Race Validation';d.core_properties.subject='Race-day forecast scorecard and chronological benchmark update';d.save(DOCX)
print('Created',DOCX,'and',CSV)
