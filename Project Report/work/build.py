from pathlib import Path
import zipfile,json
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor as RGB
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_TAB_ALIGNMENT as Tab,WD_TAB_LEADER as Lead
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.text.run import Run
d=Document('template-copy.docx')
nav='101D35';orange='C64D08';teal='087C73';ink='202E42';gray='47596E';rule='E9680A'
roman='Times New Roman';font='Calibri'
F=Path('../Figures')
def el(s,**kw):
 e=OxmlElement('w:'+s)
 for k,v in kw.items():e.set(qn('w:'+k),str(v))
 return e
def fmt(r,n=11.5,c=ink,b=False,face=font):
 r.font.name=face;r.font.size=Pt(n);r.font.color.rgb=RGB.from_string(c);r.bold=b;r.italic=False
 for t in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:r._element.rPr.rFonts.attrib.pop(qn('w:'+t),None)
 return r
def space(p,before=0,after=5,line=1.15,align=0):
 f=p.paragraph_format;f.space_before=Pt(before);f.space_after=Pt(after);f.line_spacing=line;f.alignment=align
 f.first_line_indent=Pt(0);f.left_indent=Pt(0);f.right_indent=Pt(0)
 return f
def style(name,n,c,b,face=font,aft=5,line=1.15):
 s=d.styles[name] if name in d.styles else d.styles.add_style(name,1,builtin=True)
 s.base_style=d.styles['Normal'];fmt(s,n,c,b,face);space(s,0,aft,line)
 return s
def field(p,code):
 p.add_run()._r.append(el('fldChar',fldCharType='begin'))
 ins=el('instrText');ins.set(qn('xml:space'),'preserve');ins.text=' '+code+' ';p.add_run()._r.append(ins)
 p.add_run()._r.append(el('fldChar',fldCharType='separate'))
 p.add_run('1')
 p.add_run()._r.append(el('fldChar',fldCharType='end'))
for p in d.paragraphs:p._p.getparent().remove(p._p)
for i in (1,2):
 s=style('Heading '+str(i),18 if i==1 else 14,nav if i==1 else teal,True,roman,7 if i==1 else 3,1.05)
 f=s.paragraph_format;f.keep_with_next=True;f.space_before=Pt(0 if i==1 else 5);f.page_break_before=(i==1)
 pr=s._element.get_or_add_pPr()
 for t in pr.findall(qn('w:outlineLvl')):pr.remove(t)
 pr.append(el('outlineLvl',val=i-1))
style('Report text',11.5,ink,False)
style('Caption',10,gray,False,font,6,1.03)
style('Front matter',18,nav,True,roman,7,1.08)
toc=style('TOC 1',11.5,ink,False,font,8,1.12)
toc.paragraph_format.tab_stops.add_tab_stop(Inches(6.47),Tab.RIGHT,Lead.DOTS)
sec=d.sections[0]
for h,first in [(sec.first_page_header,True),(sec.header,False)]:
 for x in h.paragraphs:x.clear();space(x,0,0,1)
 p=h.paragraphs[-1];p.style='Normal';ts=p.paragraph_format.tab_stops;ts.clear_all();ts.add_tab_stop(Inches(3.25),Tab.CENTER);ts.add_tab_stop(Inches(6.5),Tab.RIGHT)
 fmt(p.add_run('Data Mining\t'),10,nav,True)
 fmt(p.add_run('19 December 2026' if first else 'HELIOS'),10,orange,True)
 fmt(p.add_run('\tEnd Semester Project Report' if first else '\tPage '),10,nav,True)
 if not first:field(p,'PAGE')
title='HELIOS — Solar Intelligence System';sub='Solar Flare Prediction and Space Weather Intelligence'
prop=d.core_properties;prop.title=title;prop.subject=sub;prop.author='Chaudhry Ibrahim Asad Khan, Muhammad Ali Hassan, Ayesha Saleh';prop.keywords='Data Mining, HELIOS, SWAN-SF';prop.comments=''
c=d._element.body[0][-1]
for idx,tx,sz,col in [(1,title,22,nav),(2,sub,14,teal)]:
 p=Paragraph(next(c[idx].iter(qn('w:p'))),d);p.clear();fmt(p.add_run(tx),sz,col,True,roman)
for i,t in enumerate(c.iter(qn('w:txbxContent'))):
 if i>3:break
 lines=['Chaudhry Ibrahim Asad Khan     242879','Muhammad Ali Hassan     242852','Ayesha Saleh     242893','BSDS-V-A','Submitted to Dr Faridoon Khan','[Department]'] if i<2 else ['AIR UNIVERSITY ISLAMABAD']
 for j,(x,tx) in enumerate(zip(t.findall(qn('w:p')),lines)):
  p=Paragraph(x,d);p.clear();space(p,5 if j in [3,4] else 0,5,1,1)
  fmt(p.add_run(tx),14 if i>=2 else 12,teal if i>=2 or j==3 else nav,j!=5,roman)
Paragraph(c[0],d).paragraph_format.space_before=Pt(10)
p=d.add_paragraph();space(p,5,1,1,1);p.add_run().add_picture(str(F/'HELIOS.png'),width=Inches(2.2));c.insert(0,p._p)
def h(i,tx):
 global current
 current=i
 p=d.add_paragraph(style='Heading 1' if i else 'Front matter')
 if i:fmt(p.add_run(str(i)+'  '),18,orange,True,roman)
 fmt(p.add_run(tx),18,nav,True,roman)
 return p
def sh(tx):return d.add_paragraph(tx,style='Heading 2')
def b(tx,strong='',n=11.5):
 if n==11.5 and current in (5,6,8,9,11):n=11
 p=d.add_paragraph(style='Report text')
 if len(d._element.body)>1 and d._element.body[-2].getprevious().tag==qn('w:tbl'):p.paragraph_format.space_before=Pt(5)
 if strong:fmt(p.add_run(strong+'  '),n,nav,True)
 fmt(p.add_run(tx),n);return p
def cap(i,tx,tab=False):
 p=d.add_paragraph(style='Caption');space(p,3,4 if tab else 6,1.04,0)
 fmt(p.add_run(('Table ' if tab else 'Figure ')+str(i)+'.  '),10,orange,True);fmt(p.add_run(tx),10,gray)
 p.paragraph_format.keep_with_next=tab
def fig(i,tx,w=6.48):
 p=d.add_paragraph();space(p,2,0,1,1).keep_with_next=True
 obj=p.add_run().add_picture(str(next(F.glob('%02d-*.png'%i))),width=Inches(w))
 obj._inline.docPr.set('descr',tx);cap(i,tx)
def table(i,tx,widths,rows,size=10.5,pad=3.5):
 cap(i,tx,True)
 t=d.add_table(rows=0,cols=len(widths));t.autofit=False;t.alignment=1
 for x,wi in zip(t.columns,widths):x.width=Inches(wi)
 mar=el('tblCellMar')
 for edge,value in zip(['top','left','bottom','right'],[pad,5,pad,5]):mar.append(el(edge,w=int(value*20),type='dxa'))
 t._tbl.tblPr.append(mar)
 for j,row in enumerate(rows):
  r=t.add_row();pr=r._tr.get_or_add_trPr();pr.append(el('cantSplit'))
  if j==0:pr.append(el('tblHeader'))
  for k,(cell,st,wi) in enumerate(zip(r.cells,row,widths)):
   cell.width=Inches(wi);cell.vertical_alignment=1;cell._tc.get_or_add_tcPr().append(el('shd',fill=nav if not j else 'F5EFE5' if j%2 else 'FAF9F5'))
   p=cell.paragraphs[0];space(p,0,0,1.02,0 if k==0 or wi>=2 else 1);fmt(p.add_run(st),size,'FFFFFF' if not j else nav if k==0 else ink,j==0 or k==0)
def link(p,title,url):
 e=el('hyperlink');e.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
 r=Run(el('r'),p);r.text=title;fmt(r,10,teal);r.underline=True;e.append(r._r);p._p.append(e)
exec(Path('body.py').read_text(encoding='utf-8-sig'))
exec(Path('end.py').read_text(encoding='utf-8-sig'))
d.save('draft.docx')
colors={'4472C4':rule,'5B9BD5':'10958A','2E74B5':teal,'2F5496':nav,'0563C1':teal,'954F72':orange,'9CC2E5':'F5D4B5','DEEAF6':'F3EEE6','44546A':nav,'E7E6E6':'F5EFE5','1F4E79':nav,'8EAADB':'ECA374','0070C0':teal,'1F497D':nav,'4F81BD':rule,'0000FF':teal,'BDD7EE':'F5EFE5','D9E2F3':'F5EFE5','A5A5A5':'657184','ED7D31':orange,'70AD47':teal}
with zipfile.ZipFile('draft.docx') as src,zipfile.ZipFile('build.docx','w',zipfile.ZIP_DEFLATED) as out:
 for path in src.namelist():
  v=src.read(path)
  if path.endswith('.xml'):
   for old,new in colors.items():v=v.replace(old.encode(),new.encode())
  out.writestr(path,v)
