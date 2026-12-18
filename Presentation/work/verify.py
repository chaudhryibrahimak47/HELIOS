from pathlib import Path
import zipfile,json,io,shutil
from lxml import etree as E
from PIL import Image,ImageChops
import pypdf,openpyxl
ppt=Path('validated/revised.pptx')
notes=json.load(open("notes.json",encoding='utf8'))
with zipfile.ZipFile(ppt) as z:
 assert not z.testzip()
 for i,n in enumerate(notes,1):
  note=E.fromstring(z.read('ppt/notesSlides/notesSlide%d.xml'%i))
  body=''.join(note.itertext())
  assert n[2] in body and n[3] in body
 print('12 notes verified')
 assert len([p for p in z.namelist() if p.endswith('.xlsx')])==9
 for f in z.namelist():
  if f.endswith('.xlsx'):
   ws=openpyxl.load_workbook(io.BytesIO(z.read(f)),read_only=True).active
   print(f,ws.max_row,ws.max_column)
  if f.endswith('.rels'):
   assert b'TargetMode="External"' not in z.read(f)
pdf=pypdf.PdfReader('rev.pdf')
assert len(pdf.pages)==12
for p in pdf.pages: assert len(p.extract_text())>25
for source,target in [(ppt,'Final_Presentation.pptx'),('rev.pdf','Final_Presentation.pdf'),('script.docx','Presentation_Script.docx'),('viva.docx','Viva_Preparation.docx')]:
 dst=Path('..')/('HELIOS_'+target)
 if not dst.exists():shutil.copyfile(source,dst)
 assert dst.read_bytes()==Path(source).read_bytes()
def grid(prefix,w,h,file,first=1):
 gap=round(w/40)
 preview=Image.new("RGB",(3*w+gap*4,4*h+gap*5),"#D5D9DA")
 for k in range(12):
  im=Image.open(prefix+str(k+first)+'.png').convert('RGB')
  preview.paste(im.resize((w,h),Image.Resampling.LANCZOS),(gap+k%3*(gap+w),gap+k//3*(gap+h)))
 preview.save(file)
grid('rev',880,495,'../HELIOS_Presentation_Preview.png')
grid('rev',432,243,'all.png')

