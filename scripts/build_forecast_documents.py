"""Create forecast-edition research, final report and Q&A in DOCX/PDF."""
from __future__ import annotations
import csv, re
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'outputs'/'f1_2026_portfolio'; OUT.mkdir(parents=True,exist_ok=True)
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
forecast=read(ROOT/'data'/'powerbi_ready'/'f1_2026_forecast_event_driver.csv')
final=read(ROOT/'data'/'powerbi_ready'/'f1_2026_projected_final_standings.csv')
stamp=forecast[0]['snapshot_utc']
def f(x,d=0):
    try:return float(x)
    except (ValueError,TypeError):return d
def fmt(x):return f'{f(x):.1f}'
tops={e:next(r for r in forecast if r['event_name']==e and r['forecast_rank']=='1') for e in ['Qatar Grand Prix','Abu Dhabi Grand Prix']}
drivers=sorted([r for r in final if r['entity_type']=='Driver'],key=lambda r:int(r['projected_position']))
teams=sorted([r for r in final if r['entity_type']=='Constructor'],key=lambda r:int(r['projected_position']))

updated_35=f'''### 3.5 Forecast evaluation and Qatar/Abu Dhabi forecasts\n\nThe historical post-qualifying grid-plus-form baseline selected the exact winner in 8 of 20 races (40%) and placed 18 of 20 winners in its top three (90%). The pole-sitter baseline selected 14 of 20 winners (70%); the prior championship leader selected 7 of 20 (35%). These figures are descriptive of a small same-season sample. They do not validate the new pre-qualifying forecast rule below.\n\nThis forecast edition is frozen at {stamp} UTC, before Qatar FP3 and qualifying. The primary race-winner picks are Max Verstappen for Qatar and Max Verstappen for Abu Dhabi. Qatar's score combines mean points from the previous five Grands Prix (50%), 2025 Qatar points (25%), and normalized 2026 FP2 order (25%). Abu Dhabi combines recent form (65%) and 2025 venue points (35%); no 2026 Abu Dhabi weekend evidence was available. Scores are used to rank entrants, not to report win probabilities.\n\nThe Qatar FP2 classification had Kimi Antonelli first, George Russell second and Verstappen fifth. The official F1 report says two red flags disrupted running and the session was extended. This makes Antonelli's single-lap result a meaningful competing signal, but not a substitute for qualifying, long-run pace or race strategy. Qatar's tyre-set cap is 27 laps across a 57-lap race, requiring at least two stops. Forecasted weather remains a forecast, not a measured race condition.\n\nBase event points are calculated by scaling the within-event heuristic scores to the 101 points available in a Grand Prix. Low/high values apply a volatility-based sensitivity adjustment to recent five-race points. Both are analyst scenarios, not calibrated expected points, confidence intervals or probabilities. The model has not been backtested as a pre-qualifying forecast, and it should not be described as a proven 30% future-accuracy model. The frozen tables are retained for post-event scoring.\n\nThe title winners are not uncertain at this cutoff. Antonelli's 98-point Drivers' lead and Mercedes' 149-point Teams' lead exceed the maximum remaining points available. The forecast concerns event winners and projected final points/positions.\n'''
base_md=(OUT/'F1_2026_Research_Paper.md').read_text(encoding='utf-8')
start=base_md.index('### 3.5 Forecast evaluation')
end=base_md.index('### 3.6 Fan and commercial context')
paper_md=base_md[:start]+updated_35+'\n'+base_md[end:]
paper_md=paper_md.replace('The remaining two race candidates by recent form are Verstappen, Antonelli and Norris; after Qatar qualifying, use the stronger pole baseline and update weather, tyre, pit and race-control inputs.','The frozen pre-qualifying heuristic selects Verstappen for both remaining races. It is not a calibrated probability model and is not yet validated on held-out pre-qualifying forecasts. Preserve it unchanged and score it against official classifications in a separate post-season validation report.')
paper_md=paper_md.replace('Next: collect the Qatar weekend and race after classification; check pit outliers against official documents or video before labeling an error; update the weather from observed session data; validate the regulation versions and event-specific steward decisions; refresh the forecast backtest after each remaining event; and collect 2026 audience/attendance/broadcast figures only when definitions and publication dates are known.','Next: retain the separate frozen forecasts and post-race ledgers; investigate pit outliers only when official documents or video support a specific mechanism; refresh regulation and audience evidence only with dated authoritative sources; and expand chronological forecast evaluation when another independent season is available. Power BI online refresh and the race-replay manual interaction check remain handoff items documented in the project guide and portfolio QA.')
paper_md += f'''\n\n## 6. Frozen forecast summary\n\nThe forecast cutoff is {stamp} UTC. Official Qatar FP2 order and session context are retained in the portfolio source register. Table values and sensitivity fields are in the workbook and Power BI import tables.\n\n| Event | Primary winner pick | Base points | Low sensitivity | High sensitivity |\n|---|---|---:|---:|---:|\n'''
for ev in ['Qatar Grand Prix','Abu Dhabi Grand Prix']:
    r=tops[ev];paper_md+=f"| {ev} | {r['driver_name']} | {fmt(r['projected_event_points'])} | {fmt(r['low_sensitivity_points'])} | {fmt(r['high_sensitivity_points'])} |\n"
paper_md += '''
## 7. Post-race validation supplement — Abu Dhabi

This dated supplement does not change the frozen pre-qualifying forecast tables. The separate race-day grid baseline frozen on 6 December at 12:48:45 UTC picked Isack Hadjar; Max Verstappen won. Scored against FIA Doc 63, exact winner was 0/1, podium driver coverage 1/3, exact podium slots 0/3, top-ten coverage 8/10, exact places 3/19 classified, classified-position MAE 2.158 and points MAE 2.727 per starter across 22. Equal 101-point totals are an accounting property of the fixed top-ten schedule, not forecast accuracy. One event cannot establish season-wide performance or calibrate probabilities. The driver-level ledger and error review are in `data/validation/abu_dhabi_race_day_validation_2026-12-07.csv` and `abu_dhabi_race_day_error_review_2026-12-07.md`.
'''
(OUT/'F1_2026_Research_Paper_Forecast_Edition.md').write_text(paper_md,encoding='utf-8')

report_sections=[
('Executive finding',f'This forecast edition freezes the 2026 F1 analysis at {stamp} UTC, before Qatar FP3 and qualifying. It predicts Max Verstappen as the primary winner pick for both Qatar and Abu Dhabi. Antonelli’s leading Qatar FP2 time is an important competing signal. The Drivers’ and Constructors’ championships were already mathematically decided after Las Vegas, so the forecast evaluates race winners and projected final points rather than a title winner.'),
('What the data says so far','The 2026 race dataset contains 21 completed events and 462 Grand Prix driver results, alongside qualifying, Sprint and race-session detail. In 19 shared circuit labels, API-detected overtakes averaged 253.3 per event in 2026 versus 219.5 in 2025, and pit visits averaged 40.3 versus 34.5. These are descriptive differences; they do not isolate technical-rule effects.'),
('Strategy, tyres, weather and incidents','The project preserves 1,324 tyre stints, 863 2026 pit visits, 3,531 sampled weather observations and a 125-row slow-stop review queue. Stop duration alone cannot prove a crew error or mechanical fault. For Qatar, the specified C1/C2/C3 tyre selection and 27-lap set cap over 57 laps require at least two stops. The latest saved third-party Qatar race forecast, captured at 17:38 UTC, lists 23.9 C air temperature, 0% rain chance, 3.1 km/h ESE wind and 9 km/h gusts. It is more than two hours older than the forecast cutoff, is not an observation and is not an input to the score. Abu Dhabi 2026 weather was not available.'),
('Rule and audience context','The regulation register records 2026 technical changes, FIA refinements and attributed driver comments. Multiple changes overlap, so before/after counts are not causal estimates. 2025 fan, attendance, viewing and commercial figures provide context only; company revenue is affected by event count, calendar timing and accounting recognition and cannot be treated as a direct audience measure.'),
('Forecast method and limits','Qatar rank score = 50% recent-five-GP mean points + 25% 2025 venue points + 25% normalized FP2 order. Abu Dhabi score = 65% recent-five-GP mean points + 35% 2025 venue points. Event points are allocated by scaling scores to 101 Grand Prix points. No current Abu Dhabi practice, weather or qualifying input existed. The new rule has not been backtested as a pre-qualifying method; the historical 60:40 grid-plus-form model selected 8/20 winners (40%) but the pole baseline selected 14/20 (70%). No win probabilities are claimed.'),
('Post-race validation and next research','The separately frozen Abu Dhabi grid-order baseline selected Hadjar; Verstappen won. The live score was 0/1 exact winner, 1/3 podium drivers, 8/10 top-ten coverage, 2.158 classified-position MAE for 19 finishers, and 2.727 points MAE across 22 starters. This one-event result does not estimate season accuracy or calibrated probabilities. The frozen forecast and the complete driver-level ledger remain separate. For future work, evaluate additional time-safe race forecasts chronologically, report uncertainty with denominators, and recheck full-season audience measures only when matching definitions are published.'),
]
report_sections.append(('Abu Dhabi post-race validation','The separate grid-order baseline frozen before the Abu Dhabi start picked Hadjar; Verstappen won. Score: exact winner 0/1, podium coverage 1/3, exact podium slots 0/3, top-ten coverage 8/10, exact places 3/19 classified, classified-position MAE 2.158, and points MAE 2.727 per starter. One event is not a season accuracy estimate. See the dated validation companion and FIA Doc 63; the pre-race forecast remains immutable.'))

qa=[
('Who is the pick for Qatar?',f"{tops['Qatar Grand Prix']['driver_name']} is the primary pick under the published heuristic. Antonelli led FP2; that signal is included but weighted alongside recent form and 2025 Qatar results."),
('Who is the pick for Abu Dhabi?',f"{tops['Abu Dhabi Grand Prix']['driver_name']} is the primary pick. This forecast has no 2026 Abu Dhabi practice, qualifying, weather or grid inputs because those sessions had not happened at the snapshot."),
('Who is projected to finish with the most points?',f"{drivers[0]['entity']} remains first at {fmt(drivers[0]['projected_final_points'])} base projected points, with a {fmt(drivers[0]['low_scenario_final_points'])}–{fmt(drivers[0]['high_scenario_final_points'])} sensitivity range. The sensitivity range is not a statistical interval."),
('Are the championships still open?','No. At the Las Vegas standings snapshot, Kimi Antonelli led by 98 points with a maximum 50 available; Mercedes led by 149 with a maximum 100 available. The race-winner forecasts are still meaningful.'),
('Does 40% prove the forecast is at least 30% accurate?','No. The 40% is a historical result for a different post-qualifying model on only 20 races. The frozen pre-qualifying heuristic has not yet been backtested. Neither rate guarantees future accuracy.'),
('How do pit errors and weather enter this work?','Pit timing, tyre compounds, weather samples and official steward decisions are retained as event evidence. A long stop is a review lead, not proof of a missing bolt or crew mistake; that needs a direct source such as official documentation or video. Weather forecasts are not observations.'),
('What should an interviewer be shown?','The raw/source archive and transformation log, the Excel workbook, the SQL database/queries, the frozen forecast tables, the interactive dashboard, this research paper and final report, and the Power BI model/report. Explain the cutoff and the limitations before discussing the picks.'),
]
qa.append(('How accurate was the Abu Dhabi race-day forecast?','The frozen grid-order baseline predicted Hadjar and Verstappen won. Exact winner 0/1, podium driver coverage 1/3, top-ten coverage 8/10, position MAE 2.158 for 19 classified drivers, and points MAE 2.727 across 22 starters. This is one live event, not a calibrated probability or season-wide accuracy claim.'))

def shade(cell,fill):
    tcPr=cell._tc.get_or_add_tcPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill); tcPr.append(shd)
def set_repeat_table_header(row):
    trPr=row._tr.get_or_add_trPr(); el=OxmlElement('w:tblHeader'); el.set(qn('w:val'),'true'); trPr.append(el)
def add_doc_table(doc, headers, rows, widths=None):
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.style='Light Shading Accent 1'
    set_repeat_table_header(t.rows[0])
    for c,h in zip(t.rows[0].cells,headers): c.text=str(h);shade(c,'15324B')
    for c in t.rows[0].cells:
        for p in c.paragraphs:
            for run in p.runs:run.font.bold=True;run.font.color.rgb=RGBColor(255,255,255);run.font.size=Pt(8)
    for values in rows:
        cells=t.add_row().cells
        for c,v in zip(cells,values): c.text=str(v);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for c in cells:
            for p in c.paragraphs:
                for run in p.runs:run.font.size=Pt(8)
    if widths:
        for row in t.rows:
            for i,w in enumerate(widths):row.cells[i].width=Inches(w)
    return t
def base_doc(title,subtitle):
    d=Document();sec=d.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69);sec.top_margin=Inches(.72);sec.bottom_margin=Inches(.72);sec.left_margin=Inches(.78);sec.right_margin=Inches(.78)
    for name in ('Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3'):
        s=d.styles[name];s.font.name='Aptos';s.font.color.rgb=RGBColor(0,0,0)
    d.styles['Normal'].font.size=Pt(10);d.styles['Normal'].paragraph_format.space_after=Pt(6)
    d.styles['Title'].font.size=Pt(26);d.styles['Title'].font.bold=True
    d.styles['Heading 1'].font.size=Pt(16);d.styles['Heading 1'].font.bold=True
    d.styles['Heading 2'].font.size=Pt(13);d.styles['Heading 2'].font.bold=True
    d.styles['Heading 3'].font.size=Pt(11);d.styles['Heading 3'].font.bold=True
    title_ppr=d.styles['Title']._element.get_or_add_pPr();title_border=title_ppr.find(qn('w:pBdr'))
    if title_border is not None:title_ppr.remove(title_border)
    p=d.add_paragraph(style='Title');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run(title)
    p=d.add_paragraph(style='Subtitle');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run(subtitle)
    p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;r=p.add_run('Forecast edition · Frozen pre-qualifying snapshot');r.bold=True;r.font.size=Pt(9)
    footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER;footer.add_run('2026 F1 Season Analysis  |  Forecast edition  |  ')
    fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
    return d
def clean_md(s):
    s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'\1 (\2)',s);s=s.replace('**','').replace('`','');return s.strip()
def markdown_to_doc(doc, md):
    lines=md.splitlines();i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('|'):
            tablelines=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                row=[clean_md(x) for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[-: ]+',x or ' ') for x in row):tablelines.append(row)
                i+=1
            if tablelines:add_doc_table(doc,tablelines[0],tablelines[1:])
            continue
        if line.startswith('#'):
            level=min(len(line)-len(line.lstrip('#')),3);doc.add_heading(clean_md(line[level:].strip()),level=level)
        elif line.startswith('- ') or line.startswith('* '):doc.add_paragraph(clean_md(line[2:]),style='List Bullet')
        elif re.match(r'^\d+\. ',line):doc.add_paragraph(clean_md(re.sub(r'^\d+\. ','',line)),style='List Number')
        elif line.startswith('**') and line.endswith('**'):
            p=doc.add_paragraph();r=p.add_run(clean_md(line));r.bold=True
        else:doc.add_paragraph(clean_md(line))
        i+=1
def save_docx(doc,name):
    p=OUT/(name+'.docx');doc.save(p);return p

paper=base_doc('2026 Formula 1 Season Analysis','Race performance, strategy, regulation change and business context')
markdown_to_doc(paper,'\n'.join(paper_md.splitlines()[3:]))
paper.add_page_break();paper.add_heading('Appendix A Visual evidence',level=1)
for filename,caption in [('driver_points_progression.png','Figure 1. Drivers’ points progression through Las Vegas.'),('matched_circuit_overtakes.png','Figure 2. API-detected overtakes at matched circuit labels.'),('regulation_phase_descriptive.png','Figure 3. Descriptive event measures across the 2026 refinement phase.'),('pit_stop_distribution.png','Figure 4. Stationary pit-stop duration distribution.'),('tyre_stints.png','Figure 5. Tyre compound and stint observations.'),('forecast_backtest.png','Figure 6. Historical winner forecast baselines.')]:
    path=OUT/'charts'/filename
    if path.exists():
        paper.add_picture(str(path),width=Inches(6.3));p=paper.add_paragraph(caption);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
paper_path=save_docx(paper,'F1_2026_Research_Paper_Forecast_Edition')

report=base_doc('2026 Formula 1 Forecast and Analysis Report','Executive findings and frozen race projections')
report.add_paragraph(f'Information cutoff: {stamp} UTC. The project covers completed 2026 race evidence through Las Vegas and forecasts Qatar and Abu Dhabi before Qatar FP3 and qualifying. It is intended as an evidence-led portfolio analysis, not a betting model.')
for title,text in report_sections:
    report.add_heading(title,level=1);report.add_paragraph(text)
report.add_heading('Race winner and projected points',level=1)
add_doc_table(report,['Event','Pick','Base event points','Low scenario','High scenario'],[[e,tops[e]['driver_name'],fmt(tops[e]['projected_event_points']),fmt(tops[e]['low_sensitivity_points']),fmt(tops[e]['high_sensitivity_points'])] for e in tops])
report.add_paragraph('Qatar FP2 order: Antonelli, Russell, Norris, Piastri, Verstappen. Two red flags disrupted the session and it was extended. Qualifying is more directly informative about the grid; final scoring should therefore wait for official race classification.')
report.add_heading('Projected Drivers’ Championship',level=1)
add_doc_table(report,['Pos.','Driver','Current','Qatar','Abu Dhabi','Projected final'],[[r['projected_position'],r['entity'],fmt(r['current_points']),fmt(r['qatar_projected_points']),fmt(r['abu_dhabi_projected_points']),fmt(r['projected_final_points'])] for r in drivers[:10]])
report.add_heading('Projected Constructors’ Championship',level=1)
add_doc_table(report,['Pos.','Constructor','Current points','Projected final points'],[[r['projected_position'],r['entity'],fmt(r['current_points']),fmt(r['projected_final_points'])] for r in teams[:10]])
report.add_paragraph('Full driver and constructor sensitivity rows, including low/high point bands, appear in the Excel workbook, dashboard and Power BI-ready export. These bands are not confidence intervals.')
report.add_heading('Data and evidence trail',level=1)
report.add_paragraph('Source and transformation evidence is maintained in the source register, source-file SHA-256 manifest, transformation log, validation report, data dictionary and the raw/processed CSV and JSON layers. The full historical detail remains queryable in SQLite. Official F1/FIA results and decisions are used for authoritative event facts; OpenF1 is explicitly treated as an unofficial, field-limited telemetry source.')
report.add_heading('Selected references',level=1)
for x in ['Official Qatar FP2 classification: https://www.formula1.com/en/results/2026/races/1301/qatar/practice/2','Official Qatar FP2 session report: https://www.formula1.com/en/latest/article/fp2-antonelli-tops-extended-second-practice-from-russell-and-norris-in-qatar.6jAa2kcIAVqOPHW30oipfm','Official 2026 driver standings: https://www.formula1.com/en/results/2026/drivers','Official Qatar schedule: https://www.formula1.com/en/racing/2026/qatar','Official Abu Dhabi schedule: https://www.formula1.com/en/racing/2026/united-arab-emirates']:
    report.add_paragraph(x,style='List Bullet')
report_path=save_docx(report,'F1_2026_Final_Report_Forecast_Edition')

qa_doc=base_doc('2026 Formula 1 Forecast Questions and Answers','Interview-ready explanation of evidence and limits')
qa_doc.add_paragraph(f'Forecast frozen at {stamp} UTC before Qatar FP3 and qualifying. Use these answers with the detailed research paper, report, workbook and interactive dashboard.')
for q,a in qa:
    qa_doc.add_heading(q,level=2);qa_doc.add_paragraph(a)
qa_path=save_docx(qa_doc,'F1_2026_Forecast_QA_Brief')

# Matching print-ready PDFs are built from the same authored sections.
styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='DocTitle',parent=styles['Title'],fontName='Helvetica-Bold',fontSize=22,leading=26,textColor=colors.black,alignment=TA_CENTER,spaceAfter=9));styles.add(ParagraphStyle(name='SubTitle',parent=styles['Normal'],fontSize=10,leading=14,alignment=TA_CENTER,spaceAfter=16));styles.add(ParagraphStyle(name='H1x',parent=styles['Heading1'],fontSize=15,leading=18,textColor=colors.black,spaceBefore=12,spaceAfter=6));styles.add(ParagraphStyle(name='H2x',parent=styles['Heading2'],fontSize=12,leading=15,textColor=colors.black,spaceBefore=9,spaceAfter=4));styles.add(ParagraphStyle(name='Bodyx',parent=styles['BodyText'],fontSize=9,leading=13,spaceAfter=6));styles.add(ParagraphStyle(name='Smallx',parent=styles['BodyText'],fontSize=8,leading=10,spaceAfter=4));
def md_pdf_story(md):
    story=[]
    for raw in md.splitlines():
        line=raw.strip()
        if not line:continue
        if line.startswith('|'):
            cells=[escape(clean_md(c)) for c in line.strip('|').split('|')]
            if all(re.fullmatch(r'[-: ]+',c or ' ') for c in cells):continue
            story.append(Paragraph(' • '.join(cells),styles['Smallx']));continue
        m=re.match(r'^(#{1,3})\s+(.*)',line)
        if m:story.append(Paragraph(escape(clean_md(m.group(2))),styles['H1x'] if len(m.group(1))==2 else styles['H2x']));continue
        txt=escape(clean_md(line));txt=re.sub(r'(https?://\S+)',r'<font size="7">\1</font>',txt)
        story.append(Paragraph(txt,styles['Bodyx']))
    return story
def footer(canvas,doc):
    canvas.saveState();canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#59636d'));canvas.drawString(18*mm,12*mm,'2026 F1 Season Analysis · Forecast edition');canvas.drawRightString(192*mm,12*mm,str(doc.page));canvas.restoreState()
def pdf_file(path,story):
    d=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=16*mm,bottomMargin=19*mm,title=path.stem.replace('_',' '));d.build(story,onFirstPage=footer,onLaterPages=footer)
pdf_file(OUT/'F1_2026_Research_Paper_Forecast_Edition.pdf',md_pdf_story(paper_md))
rep_story=[Paragraph('2026 Formula 1 Forecast and Analysis Report',styles['DocTitle']),Paragraph(f'Executive findings and frozen race projections<br/>Information cutoff {stamp} UTC',styles['SubTitle'])]
for title,text in report_sections:
    rep_story.extend([Paragraph(escape(title),styles['H1x']),Paragraph(escape(text),styles['Bodyx'])])
def rl_table(headers,rows,widths=None):
    data=[[Paragraph('<b>'+escape(str(x))+'</b>',styles['Smallx']) for x in headers]]+[[Paragraph(escape(str(x)),styles['Smallx']) for x in row] for row in rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#15324B')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#c9d2da')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f5f8')]),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]));return t
rep_story += [Paragraph('Race winner and projected points',styles['H1x']),rl_table(['Event','Pick','Base pts','Low','High'],[[e,tops[e]['driver_name'],fmt(tops[e]['projected_event_points']),fmt(tops[e]['low_sensitivity_points']),fmt(tops[e]['high_sensitivity_points'])] for e in tops],[37*mm,42*mm,24*mm,24*mm,24*mm]),Spacer(1,7*mm),Paragraph('Projected Drivers’ Championship',styles['H1x']),rl_table(['Pos','Driver','Current','Qatar','Abu Dhabi','Projected final'],[[r['projected_position'],r['entity'],fmt(r['current_points']),fmt(r['qatar_projected_points']),fmt(r['abu_dhabi_projected_points']),fmt(r['projected_final_points'])] for r in drivers[:10]],[12*mm,48*mm,25*mm,25*mm,25*mm,32*mm]),Spacer(1,4*mm),Paragraph('Projected Constructors’ Championship',styles['H1x']),rl_table(['Pos','Constructor','Current','Projected final'],[[r['projected_position'],r['entity'],fmt(r['current_points']),fmt(r['projected_final_points'])] for r in teams[:10]],[12*mm,65*mm,38*mm,42*mm]),Paragraph('The full sensitivity fields are in the supporting workbook, dashboard and Power BI-ready data. All bands are analyst scenarios, not confidence intervals.',styles['Smallx']),Paragraph('Selected official sources',styles['H1x'])]
for url in ['https://www.formula1.com/en/results/2026/races/1301/qatar/practice/2','https://www.formula1.com/en/latest/article/fp2-antonelli-tops-extended-second-practice-from-russell-and-norris-in-qatar.6jAa2kcIAVqOPHW30oipfm','https://www.formula1.com/en/results/2026/drivers','https://www.formula1.com/en/racing/2026/qatar','https://www.formula1.com/en/racing/2026/united-arab-emirates']:
    rep_story.append(Paragraph(escape(url),styles['Smallx']))
pdf_file(OUT/'F1_2026_Final_Report_Forecast_Edition.pdf',rep_story)
qa_story=[Paragraph('2026 Formula 1 Forecast Questions and Answers',styles['DocTitle']),Paragraph(f'Interview-ready explanation of evidence and limits<br/>Frozen snapshot {stamp} UTC',styles['SubTitle'])]
for q,a in qa:qa_story += [Paragraph(escape(q),styles['H2x']),Paragraph(escape(a),styles['Bodyx'])]
pdf_file(OUT/'F1_2026_Forecast_QA_Brief.pdf',qa_story)
print('Created DOCX and PDF:',paper_path.name,report_path.name,qa_path.name)
