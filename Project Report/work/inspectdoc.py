import zipfile,re
from lxml import etree as et
z=zipfile.ZipFile('template-copy.docx')
print(z.namelist())
for name in z.namelist():
 if name in ['word/document.xml','word/header1.xml','word/header2.xml','word/styles.xml','word/theme/theme1.xml']:
  b=z.read(name)
  print(name,sorted(set(re.findall(r'(?:"|#)([a-fA-F0-9]{6})(?:[ "])',b.decode()))))
  tree=et.fromstring(b)
  open(name.split('/')[-1],'wb').write(et.tostring(tree,pretty_print=True))
  if 'header' in name or 'document' in name:
   for e in tree:
    print(et.QName(e).localname, ' '.join(e.itertext())[:1600])

