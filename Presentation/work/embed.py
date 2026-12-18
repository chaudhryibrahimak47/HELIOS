import zipfile,re,io,openpyxl
from lxml import etree as E
with zipfile.ZipFile('draft.pptx') as z: items={x:z.read(x) for x in z.namelist()}
c='{http://schemas.openxmlformats.org/drawingml/2006/chart}'
r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
for f,b in list(items.items()):
 if '/charts/chart' not in f: continue
 n=f.split('/')[-1].split('.')[0]
 root=E.fromstring(b)
 wb=openpyxl.Workbook(); ws=wb.active;ws.title="Data"
 for i,ser in enumerate(root.iter(c+'ser')):
  for j,key in enumerate(['cat','val','xVal','yVal']):
   target=ser.find(c+key)
   if target is None:continue
   col=2*i+j%2+1;letter=chr(64+col)
   ws.column_dimensions[letter].width=29
   ws.cell(1,col,{'cat':'Minutes since start' if n=='chart1' else 'Category','xVal':'PC1','yVal':'PC2','val':'Value'}[key]+' / '+ser.findtext(c+'tx/'+c+'v'))
   lit=target[0];kind='num' if lit.tag==c+'numLit' else 'str'
   length=int(lit.find(c+'ptCount').get('val'))
   for pt in lit.findall(c+'pt'):
    v=pt.findtext(c+'v')
    if not v or v in ('NaN','nan','#N/A'):lit.remove(pt);continue
    if kind=='num':
     pt.find(c+'v').text=format(float(v),'.16g')
    ws.cell(int(pt.get('idx'))+2,col,float(v) if kind=='num' else v)
   target.remove(lit)
   ref=E.SubElement(target,c+kind+'Ref')
   E.SubElement(ref,c+'f').text=f'Data!${letter}$2:${letter}${length+1}'
   lit.tag=c+kind+'Cache';ref.append(lit)
 data=E.SubElement(root,c+'externalData',{'{'+r+'}id':'rId1'},nsmap={'r':r}); E.SubElement(data,c+'autoUpdate',val='0')
 stream=io.BytesIO();wb.save(stream)
 items[f'ppt/embeddings/{n}.xlsx']=stream.getvalue()
 items[f'ppt/slides/charts/_rels/{n}.xml.rels']=f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{r}/package" Target="../../embeddings/{n}.xlsx"/></Relationships>'.encode()
 items[f]=E.tostring(root,encoding='utf-8',xml_declaration=True)
items['[Content_Types].xml']=items['[Content_Types].xml'].replace(b'</Types>',b'<Default Extension="xlsx" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"/></Types>')
with zipfile.ZipFile('draft.pptx','w',zipfile.ZIP_DEFLATED) as z:
 for k,v in items.items():z.writestr(k,v)
