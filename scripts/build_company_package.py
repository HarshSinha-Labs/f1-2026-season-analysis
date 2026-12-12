from pathlib import Path
import re, html, json
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'/'f1_2026_portfolio'
FULL=OUT/'F1_2026_Full_Analysis_Report_Forecast_Edition.md'
EXEC=ROOT/'docs'/'project_management'/'Executive_Summary.md'

def clean_inline(s):
    s=s.strip()
    s=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'\1 (\2)',s)
    s=re.sub(r'\*\*(.*?)\*\*',r'\1',s)
    s=re.sub(r'(?<!\*)\*(.*?)\*(?!\*)',r'\1',s)
    s=re.sub(r'`([^`]+)`',r'\1',s)
    return s

def parse_md(path):
    lines=path.read_text(encoding='utf-8').splitlines(); blocks=[]; i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line or re.fullmatch(r'-{3,}',line): i+=1; continue
        if line=='<!-- pagebreak -->': blocks.append(('break','')); i+=1; continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{3,}:?',c or '-') for c in cells): rows.append(cells)
                i+=1
            blocks.append(('table',rows)); continue
        if line.startswith('#'):
            n=len(line)-len(line.lstrip('#')); blocks.append((f'h{min(n,3)}',clean_inline(line[n:].strip()))); i+=1; continue
        if re.match(r'^[-*+]\s+',line):
            arr=[]
            while i<len(lines) and re.match(r'^\s*[-*+]\s+',lines[i]):
                arr.append(clean_inline(re.sub(r'^\s*[-*+]\s+','',lines[i].strip()))); i+=1
            blocks.append(('ul',arr)); continue
        if re.match(r'^\d+[.)]\s+',line):
            arr=[]
            while i<len(lines) and re.match(r'^\s*\d+[.)]\s+',lines[i]):
                arr.append(clean_inline(re.sub(r'^\s*\d+[.)]\s+','',lines[i].strip()))); i+=1
            blocks.append(('ol',arr)); continue
        para=[clean_inline(line)]; i+=1
        while i<len(lines) and lines[i].strip() and not lines[i].lstrip().startswith(('#','|')) and not re.match(r'^\s*([-*+]\s+|\d+[.)]\s+)',lines[i]):
            para.append(clean_inline(lines[i].strip())); i+=1
        blocks.append(('p',' '.join(para)))
    return blocks

def set_cell_shading(cell, fill):
    pr=cell._tc.get_or_add_tcPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill); pr.append(shd)
def add_page_field(p):
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    run=p.add_run('F1 2026 Analysis  •  ')
    fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); p._p.append(fld)

def make_docx(blocks,path,onepage=False):
    d=Document(); sec=d.sections[0]; sec.top_margin=Inches(.55 if onepage else .72); sec.bottom_margin=Inches(.55 if onepage else .68); sec.left_margin=Inches(.68 if onepage else .78); sec.right_margin=Inches(.68 if onepage else .78)
    styles=d.styles
    styles['Normal'].font.name='Aptos'; styles['Normal'].font.size=Pt(9.2 if onepage else 10.3); styles['Normal'].font.color.rgb=RGBColor(35,43,52)
    styles['Normal'].paragraph_format.space_after=Pt(4 if onepage else 6)
    for name,size in [('Title',21),('Heading 1',15),('Heading 2',12),('Heading 3',10.5)]:
        st=styles[name]; st.font.name='Aptos Display'; st.font.size=Pt(size if not onepage else min(size,16)); st.font.bold=True; st.font.color.rgb=RGBColor(0,0,0); st.paragraph_format.space_before=Pt(9 if not onepage else 5); st.paragraph_format.space_after=Pt(4); ppr=st._element.get_or_add_pPr(); border=ppr.find(qn('w:pBdr')); ppr.remove(border) if border is not None else None
    add_page_field(sec.footer.paragraphs[0])
    for typ,val in blocks:
        if typ=='break': d.add_page_break()
        elif typ=='h1': p=d.add_paragraph(style='Title' if not d.paragraphs else 'Heading 1'); p.add_run(val)
        elif typ=='h2': d.add_paragraph(val,style='Heading 2')
        elif typ=='h3': d.add_paragraph(val,style='Heading 3')
        elif typ=='p': d.add_paragraph(val)
        elif typ in ('ul','ol'):
            for index,item in enumerate(val,1):
                d.add_paragraph(item if typ=='ul' else f'{index}. {item}',style='List Bullet' if typ=='ul' else 'Normal')
        elif typ=='table' and val:
            n=max(len(row) for row in val); t=d.add_table(rows=1,cols=n); t.style='Table Grid'; t.autofit=True
            for j,x in enumerate(val[0]):
                c=t.rows[0].cells[j]; c.text=x; set_cell_shading(c,'17365D')
                for r in c.paragraphs[0].runs: r.font.bold=True; r.font.color.rgb=RGBColor(255,255,255); r.font.size=Pt(8)
            for row in val[1:]:
                cells=t.add_row().cells
                for j in range(n):
                    cells[j].text=row[j] if j<len(row) else ''
                    for p in cells[j].paragraphs:
                        p.paragraph_format.space_after=Pt(1)
                        for r in p.runs:r.font.size=Pt(7.6 if not onepage else 7.2)
                if len(t.rows)%2==0:
                    for c in cells:set_cell_shading(c,'EFF4F8')
            d.add_paragraph().paragraph_format.space_after=Pt(2)
    d.core_properties.title='F1 2026 Season Analysis — Full Analysis Report' if not onepage else 'F1 2026 Season Analysis — Executive Summary'
    d.core_properties.subject='Frozen pre-finale forecast edition; information cutoff 2026-11-27 19:51:24 UTC'
    d.save(path)

def md_to_reportlab(blocks,path,onepage=False):
    styles=getSampleStyleSheet(); base=ParagraphStyle('BodyX',parent=styles['BodyText'],fontName='Helvetica',fontSize=8.8 if not onepage else 8.0,leading=11.3 if not onepage else 9.3,spaceAfter=5,textColor=colors.HexColor('#232b34'))
    title=ParagraphStyle('TitleX',parent=styles['Title'],fontName='Helvetica-Bold',fontSize=19 if not onepage else 16,leading=23 if not onepage else 18,alignment=TA_CENTER,textColor=colors.black,spaceAfter=8)
    h2=ParagraphStyle('H2X',parent=styles['Heading2'],fontName='Helvetica-Bold',fontSize=13 if not onepage else 10.5,leading=16 if not onepage else 12,spaceBefore=8 if not onepage else 4,spaceAfter=4,textColor=colors.black,keepWithNext=True)
    h3=ParagraphStyle('H3X',parent=styles['Heading3'],fontName='Helvetica-Bold',fontSize=10.5 if not onepage else 9,leading=13 if not onepage else 10.5,spaceBefore=5,spaceAfter=3,textColor=colors.black,keepWithNext=True)
    story=[]
    def esc(s): return html.escape(s,quote=False).replace('\n','<br/>')
    for typ,val in blocks:
        if typ=='break': story.append(PageBreak())
        elif typ=='h1': story.append(Paragraph(esc(val),title if not story else h2))
        elif typ=='h2': story.append(Paragraph(esc(val),h2))
        elif typ=='h3': story.append(Paragraph(esc(val),h3))
        elif typ=='p': story.append(Paragraph(esc(val),base))
        elif typ in ('ul','ol'):
            for ix,item in enumerate(val,1): story.append(Paragraph(('• ' if typ=='ul' else f'{ix}. ')+esc(item),base))
        elif typ=='table' and val:
            n=max(len(r) for r in val); data=[]
            for row in val:
                data.append([Paragraph(esc(row[j]) if j<len(row) else '',ParagraphStyle('CellX',parent=base,fontSize=7.1 if not onepage else 6.5,leading=8.7 if not onepage else 7.5,textColor=colors.white if len(data)==0 else colors.HexColor('#232b34'))) for j in range(n)])
            widths=[(letter[0]-1.3*inch)/n]*n
            t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
            cmds=[('GRID',(0,0),(-1,-1),.35,colors.HexColor('#D9D9D9')),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]
            for ri in range(1,len(data)):
                if ri%2==0:cmds.append(('BACKGROUND',(0,ri),(-1,ri),colors.HexColor('#EFF4F8')))
            t.setStyle(TableStyle(cmds)); story.extend([Spacer(1,4),t,Spacer(1,7)])
    def footer(canvas,doc):
        canvas.saveState(); canvas.setFont('Helvetica',7); canvas.setFillColor(colors.HexColor('#65717e')); canvas.drawCentredString(letter[0]/2,.34*inch,f'F1 2026 Analysis  |  {doc.page}'); canvas.restoreState()
    pdf=SimpleDocTemplate(str(path),pagesize=letter,rightMargin=.67*inch,leftMargin=.67*inch,topMargin=.55*inch if onepage else .62*inch,bottomMargin=.55*inch if onepage else .6*inch,title='F1 2026 Season Analysis')
    pdf.build(story,onFirstPage=footer,onLaterPages=footer)

make_docx(parse_md(FULL),OUT/'F1_2026_Full_Analysis_Report_Forecast_Edition.docx')
md_to_reportlab(parse_md(FULL),OUT/'F1_2026_Full_Analysis_Report_Forecast_Edition.pdf')
exec_blocks=parse_md(EXEC)
make_docx(exec_blocks,OUT/'F1_2026_Executive_Summary.docx',True)
md_to_reportlab(exec_blocks,OUT/'F1_2026_Executive_Summary.pdf',True)
