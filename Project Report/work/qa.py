from pathlib import Path
from pypdf import PdfReader
from PIL import Image,ImageDraw,ImageFont
from docx import Document
import re,hashlib,zipfile,json,shutil
from lxml import etree as E
file=Path('../HELIOS_Project_Report.docx')
d=Document(file)
assert len(d.tables)==6
assert len([p for p in d.paragraphs if p.style.name=='Heading 1'])==13
assert len([p for p in d.paragraphs if p.text.startswith('Figure ')])==16
assert len([p for p in d.paragraphs if p.text.startswith('Table ') and p.text[6].isdigit()])==6
assert Path('template-copy.docx').read_bytes()==Path('../../Template.docx').read_bytes()
with zipfile.ZipFile(file) as z,zipfile.ZipFile('template-copy.docx') as orig:
 assert orig.read('word/media/image3.png') in [z.read(p) for p in z.namelist() if p.startswith('word/media')]
 xml=z.read('word/document.xml').decode()
 assert 'TOC ' in xml and 'Assignment 01' not in xml
 assert b'PAGE' in z.read('word/header1.xml')
 assert b'4472C4' not in z.read('word/theme/theme1.xml')
 links={x.get('Target') for x in E.fromstring(z.read('word/_rels/document.xml.rels')) if x.get('TargetMode')=='External'}
p=PdfReader('verified.pdf')
assert len(p.pages)==15
for i,a in enumerate(p.pages[1]['/Annots'],2):assert a.get_object()['/Dest'][0].idnum==p.pages[i].indirect_reference.idnum
assert len(p.pages[1]['/Annots'])==13
urls={a.get_object()['/A']['/URI'] for a in p.pages[-1]['/Annots']}
assert len(urls)==12 and urls==links
assert all(x['/MediaBox']==[0,0,612,792] for x in p.pages)
print('All document checks passed')
shutil.copyfile('verified.pdf','../HELIOS_Project_Report.pdf')
w=460;h=round(w*11/8.5);m=26;v=48
preview=Image.new('RGB',(5*w+6*m,3*(h+v)+120),'#F5EFE5')
draw=ImageDraw.Draw(preview)
def label(x,y,msg,size,c='#101D35'):
 draw.text((x,y),msg,font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',size),fill=c)
label(m,23,'HELIOS',46,'#C64D08');label(232,33,'Solar Intelligence System     /     Data Mining     /     End Semester Project Report',32)
labels=['Cover','Abstract and contents','Research question','SWAN-SF dataset','Methodology','Preprocessing','Feature selection','Clustering','Anomalies','Pattern mining','Classification','Model evaluation','Dashboard','Discussion','Conclusion and references']
for i,topic in enumerate(labels):
 im=Image.open('verified-%02d.png'%(i+1)).convert('RGB')
 x=m+(m+w)*(i%5);y=96+(h+v)*(i//5)
 preview.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
 label(x,y+h+7,f'{i+1:02d}',20,'#C64D08')
 label(x+42,y+h+7,topic,20)
preview.save('../HELIOS_Report_Preview.png')
preview.thumbnail((1150,1100));preview.save('contact.png')
