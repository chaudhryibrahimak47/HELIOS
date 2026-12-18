from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from lxml import etree as e
from PIL import Image
import io,collections
fn=Path('../../Template.docx').resolve()
with ZipFile(fn) as z,open('artifact.md','w',encoding='utf8') as f:
 print(fn,sha256(fn.read_bytes()).hexdigest(),file=f)
 print("""Word renders orig-1 and orig-2. One portrait letter section 12240 x 15840 twips, margins 1440, first and default headers at 720. No separate footer. 18 eighth-point single border 24pt from edge. Keep page start 0 with a hidden first number and add PAGE in regular header. Keep header three positions using aligned tabs. Body 6.5 by 9 inches. No lists or tables in original. Body paragraphs in document.xml following cover SDT have roles Heading, Subheading (Times New Roman bold 24 and 20 pt, theme accent5), indented Body (Calibri 12). Use native H1 and H2 at 19 and 14, 11.5 pt Calibri for multi-paragraph report. Retain title and subtitle core property bindings in cover SDT, first and last ornament, all three text box anchors, logo and ruled title block. Fill title, subtitle, group, university and both headers. Add project mark, replace sample text, use an automatic one-level TOC, 13 sections on pages 3–15. Recolour theme and ornament tint, preserve university image data. Verify Word render, page geometry, title binding, table headings, TOC and core brand assets against this manifest. See document.xml, styles.xml, header1.xml and header2.xml for exact individual run attributes and spacing.""",file=f)
 for name in z.namelist():
  b=z.read(name)
  print(name,len(b),sha256(b).hexdigest(),'preserve' if 'customXml' in name or 'numbering' in name or 'media' in name else 'editable or retained by Word',file=f)
  if name.endswith('.png'):
   im=Image.open(io.BytesIO(b));print(name,im.size,collections.Counter(im.convert("RGBA").getdata()).most_common(3))
t=e.parse('document.xml')
for p in t.xpath('//*[local-name()="sdtContent"]/*[local-name()="p"]'):
 print('p', ''.join(p.xpath('./*[local-name()="r"]/*[local-name()="t"]/text()')), [x.tag.split('}')[-1] for x in p if x.tag.endswith('sdt')])
for x in t.xpath('//*[local-name()="txbxContent"]'):print([ ''.join(p.itertext()).strip()[:20] for p in x if p.tag.endswith('}p')])

