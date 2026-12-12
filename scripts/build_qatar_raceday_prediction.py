from pathlib import Path
import csv
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs' / 'f1_2026_portfolio'
DOCX = OUT / 'F1_2026_Qatar_Race_Day_Prediction_2026-11-29.docx'
PDF = DOCX.with_suffix('.pdf')
CSV = OUT / 'F1_2026_Qatar_Race_Day_Prediction_2026-11-29.csv'
FORECAST_CUTOFF = '2026-11-29T11:32:29Z'
GRID = [
    ('George Russell','Mercedes','RUS',25),('Kimi Antonelli','Mercedes','ANT',18),
    ('Lando Norris','McLaren','NOR',15),('Oscar Piastri','McLaren','PIA',12),
    ('Isack Hadjar','Red Bull Racing','HAD',10),('Max Verstappen','Red Bull Racing','VER',8),
    ('Charles Leclerc','Ferrari','LEC',6),('Arvid Lindblad','Racing Bulls','LIN',4),
    ('Lewis Hamilton','Ferrari','HAM',2),('Liam Lawson','Racing Bulls','LAW',1),
    ('Oliver Bearman','Haas','BEA',0),('Pierre Gasly','Alpine','GAS',0),
    ('Gabriel Bortoleto','Audi','BOR',0),('Franco Colapinto','Alpine','COL',0),
    ('Nico Hulkenberg','Audi','HUL',0),('Carlos Sainz','Williams','SAI',0),
    ('Alexander Albon','Williams','ALB',0),('Rafael Camara','Haas','CAM',0),
    ('Fernando Alonso','Aston Martin','ALO',0),('Lance Stroll','Aston Martin','STR',0),
    ('Valtteri Bottas','Cadillac','BOT',0),('Sergio Perez','Cadillac','PER',0)]

def shade(cell, color):
    shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),color); cell._tc.get_or_add_tcPr().append(shd)
def fmt_table(t, size=8.5):
    t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=True
    for ri,row in enumerate(t.rows):
        for c in row.cells:
            c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if ri==0: shade(c,'17365D')
            elif ri%2==0: shade(c,'EFF4F8')
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(0)
                for r in p.runs:
                    r.font.name='Aptos'; r.font.size=Pt(size)
                    if ri==0: r.font.bold=True; r.font.color.rgb=RGBColor(255,255,255)
    trpr=t.rows[0]._tr.get_or_add_trPr(); repeat=OxmlElement('w:tblHeader'); repeat.set(qn('w:val'),'true'); trpr.append(repeat)
def section(d, text, level=1): d.add_paragraph(text, style=f'Heading {level}')

d=Document(); sec=d.sections[0]
sec.page_width=Inches(8.5); sec.page_height=Inches(11)
sec.top_margin=Inches(.65); sec.bottom_margin=Inches(.62); sec.left_margin=Inches(.7); sec.right_margin=Inches(.7)
d.styles['Normal'].font.name='Aptos'; d.styles['Normal'].font.size=Pt(10); d.styles['Normal'].font.color.rgb=RGBColor(35,43,52); d.styles['Normal'].paragraph_format.space_after=Pt(5)
for name,size in [('Title',23),('Heading 1',15),('Heading 2',11.5)]:
    st=d.styles[name]; st.font.name='Aptos Display'; st.font.size=Pt(size); st.font.bold=True; st.font.color.rgb=RGBColor(0,0,0)
    ppr=st._element.get_or_add_pPr(); b=ppr.find(qn('w:pBdr')); ppr.remove(b) if b is not None else None
fp=sec.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
fp.add_run('Qatar GP race-day forecast • 29 November 2026 • '); fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); fp._p.append(fld)
d.add_paragraph('2026 Qatar Grand Prix Race-Day Prediction',style='Title')
d.add_paragraph('Pre-race forecast and post-race scorecard',style='Subtitle')
p=d.add_paragraph('Forecast cutoff: 29 November 2026, 11:32:29 UTC (17:02:29 IST)\nScheduled start: 16:00 UTC / 21:30 IST')
for r in p.runs: r.font.size=Pt(9); r.font.color.rgb=RGBColor(78,91,105)
section(d,'Race-winner call')
p=d.add_paragraph(); p.add_run('Predicted winner: George Russell (Mercedes), starting P1. ').bold=True; p.add_run('Predicted podium: Russell, Kimi Antonelli, Lando Norris. This is a dated ranking, not a claimed win probability.')
section(d,'Why this is the race-day forecast',2)
d.add_paragraph('The earlier project forecast was frozen before Qatar FP3 and qualifying and ranked Max Verstappen first. This separate race-day edition uses the now-published, penalty-adjusted official grid as a simple pole/grid baseline. Russell took pole in 1:21.695, 0.128 seconds ahead of Antonelli. F1 reports Antonelli topped all three practice sessions; Mercedes reported competitive long-run pace. Russell therefore receives the first rank, with Antonelli the closest challenger. In the earlier 20-race benchmark, the pole-sitter baseline selected 14 winners (70%) while the grid-plus-recent-form rank selected 8 (40%). Those small-sample results are context, not a guarantee for this race.')
section(d,'Forecast boundary and method',2)
d.add_paragraph('Information is frozen at the timestamp above. No start, live-timing, in-race or post-race information is included. Predicted finishing order equals the official starting grid after penalties; predicted points apply the Grand Prix scale to that order. This is a simple baseline, not an optimized strategy model or probability estimate. Score this race separately with n = 1.')
section(d,'Race conditions that could change the order',2)
for lead,body in [
('Tyres and stops','The 57-lap race has a 27-lap maximum per tyre set, so each driver must make at least two stops. F1/Pirelli describe two Hard stints and one Medium stint as the strongest paper strategy; tyre inventory and Safety Car timing can change the compound order.'),
('Weather','F1 expects dry conditions and mid-to-high 20s Celsius, cooler under floodlights. The FIA Saturday FP3 report measured air at 25.8–26.1°C and track at 28.9–29.8°C; these are Saturday observations, not Sunday race-time readings.'),
('Starts and overtaking','F1 describes the main straight and Turn 1 as a key passing opportunity. Team comments say overtaking is difficult, so launch, first-lap position and pit windows matter.'),
('Unmodelled events','Safety Car/VSC timing, contact, reliability, tyre damage, pit-lane errors, penalties and driver pace can invalidate a grid-following order. A long stop alone does not prove crew error.')]:
    p=d.add_paragraph(); r=p.add_run(lead+': '); r.bold=True; p.add_run(body)
section(d,'Point scale',2)
d.add_paragraph('Grand Prix points are 25, 18, 15, 12, 10, 8, 6, 4, 2 and 1 for positions 1–10. No fastest-lap bonus is added. These are event points, not projected championship totals.')

d.add_page_break(); section(d,'Locked prediction ledger')
d.add_paragraph('Predicted finishing positions are frozen to the official starting grid. Do not replace these values with actual results; record the actuals in the scorecard instead.')
t=d.add_table(rows=1,cols=5)
for j,v in enumerate(['Predicted finish','Driver','Constructor','Grid','Predicted GP points']): t.rows[0].cells[j].text=v
for pos,(driver,team,code,pts) in enumerate(GRID,1):
    cells=t.add_row().cells
    for j,v in enumerate([str(pos),driver,team,str(pos),str(pts)]): cells[j].text=v
fmt_table(t,8.2)
section(d,'Predicted constructor points',2)
teampts={}
for _,team,_,pts in GRID: teampts[team]=teampts.get(team,0)+pts
t2=d.add_table(rows=1,cols=2); t2.rows[0].cells[0].text='Constructor'; t2.rows[0].cells[1].text='Predicted GP points'
for team,pts in sorted(teampts.items(),key=lambda x:-x[1]):
    c=t2.add_row().cells; c[0].text=team; c[1].text=str(pts)
fmt_table(t2,8.5)

d.add_page_break(); section(d,'Post-race validation scorecard')
d.add_paragraph('Complete after the FIA final classification and official points are published. Record source and retrieval time, classification revisions and denominators. Do not use provisional timing as final accuracy.')
metrics=[('Exact winner hit','1 if Russell wins; otherwise 0','Pending'),('Winner accuracy','Exact winner hits / scored races; this edition n = 1','Pending: 0% or 100%'),('Predicted podium coverage','Predicted podium drivers appearing in actual top three / 3','Pending'),('Exact podium positions','Exact prediction matches at P1, P2, P3 / 3','Pending'),('Top-10 coverage','Predicted top-10 drivers in official top ten / 10','Pending'),('Position MAE','Mean absolute prediction-to-official-position error across 22 starters; disclose exclusions','Pending'),('Driver-points MAE','Mean absolute predicted-to-official GP points across 22; use final official points','Pending'),('Exact position hits','Drivers whose predicted position equals official classification / 22','Pending')]
t3=d.add_table(rows=1,cols=3)
for j,v in enumerate(['Metric','Scoring definition','After-race value']):t3.rows[0].cells[j].text=v
for row in metrics:
    c=t3.add_row().cells
    for j,v in enumerate(row):c[j].text=v
fmt_table(t3,8.1)
section(d,'Interpretation guardrails',2)
for x in ['One race is one binary winner outcome, not evidence of stable model accuracy; report numerator and denominator.','Keep this grid baseline separate from the earlier pre-qualifying Verstappen ranking. Do not merge their accuracy denominators without identifying both forecast methods and cutoffs.','Explain misses using documented start, strategy, tyre, weather, neutralisation, pit, penalty, reliability and classification evidence; avoid unsupported causal claims.','Keep this forecast unchanged. Add actuals in a dated post-race copy or a separate validation section.']:
    d.add_paragraph(x,style='List Bullet')
section(d,'Sources frozen for this prediction',2)
sources=[
('Official F1 starting grid','https://www.formula1.com/en/results/2026/races/1301/qatar/starting-grid'),
('FIA provisional grid and penalties','https://www.fia.com/system/files/decision-document/2026_qatar_grand_prix_-_provisional_starting_grid.pdf'),
('F1 schedule, start time, circuit and weather preview','https://www.formula1.com/en/latest/article/what-time-is-the-formula-1-2026-qatar-grand-prix-and-how-can-i-watch-it.XirX9Qy8hRZnH3O1Qhcch'),
('F1 qualifying report and team/Pirelli comments','https://www.formula1.com/en/latest/article/what-the-teams-said-qualifying-in-qatar-2026.4edXRsCozPVWBb7op3mc7S'),
('FIA Saturday FP3 weather report','https://www.fia.com/sites/default/files/2026_22_qat_f1_p3_timing_thirdpracticesessionweatherreport_v01.pdf'),
('Pirelli 27-lap tyre-set limit','https://www.formula1.com/en/latest/article/explained-why-theres-a-27-lap-tyre-limit-for-the-qatar-grand-prix.4oeu38BqJh1h7llxUeILBe'),
('F1 Grand Prix points scale and fastest-lap point removal','https://www.formula1.com/en/latest/article/how-many-world-championship-titles-would-f1-drivers-have-won-using-the.182RC42vohx8STIpJR5o26')]
for label,url in sources:
    p=d.add_paragraph(style='List Bullet'); p.add_run(label+': ').bold=True; p.add_run(url)
p=d.add_paragraph('Student public-source analysis; not affiliated with Formula 1 or the FIA. Forecast frozen before race start for later validation.')
for r in p.runs:r.italic=True;r.font.size=Pt(8.5);r.font.color.rgb=RGBColor(90,103,117)
with CSV.open('w',encoding='utf-8',newline='') as f:
    writer=csv.writer(f); writer.writerow(['forecast_edition','cutoff_utc','grand_prix','round','grid_position','predicted_finish','driver','driver_code','constructor','predicted_gp_points','method'])
    for pos,(driver,team,code,pts) in enumerate(GRID,1):
        writer.writerow(['qatar_race_day_2026_11_29',FORECAST_CUTOFF,'Qatar Grand Prix',22,pos,pos,driver,code,team,pts,'Penalty-adjusted official grid baseline'])
d.core_properties.title='2026 Qatar Grand Prix Race-Day Prediction'; d.core_properties.subject='Frozen pre-race prediction and scorecard'; d.save(DOCX)
print(DOCX)
