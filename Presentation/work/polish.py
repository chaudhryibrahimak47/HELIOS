import zipfile,re
from pathlib import Path
from lxml import etree as ET
with zipfile.ZipFile('draft.pptx') as z: contents={x:z.read(x) for x in z.namelist()}
for f,b in contents.items():
 if f.endswith('.xml'):
  b=b.replace(b'typeface="Arial"',b'typeface="Segoe UI"')
  if re.fullmatch(r'ppt/slides/slide\d+.xml',f):
   b=b.replace(b'</p:sld>',b'<p:transition spd="fast"><p:fade/></p:transition></p:sld>')
  contents[f]=b
with zipfile.ZipFile('draft.pptx','w',zipfile.ZIP_DEFLATED) as z:
 for k,v in contents.items():z.writestr(k,v)
