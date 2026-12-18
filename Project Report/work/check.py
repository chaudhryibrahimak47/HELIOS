import sys
from pypdf import PdfReader
doc=PdfReader(sys.argv[1]+'.pdf')
for i,page in enumerate(doc.pages,1):
 txt=' '.join(page.extract_text().split())
 print(i,len(txt),txt[:57],txt[-48:])
 if i==2:print(txt[-655:])
