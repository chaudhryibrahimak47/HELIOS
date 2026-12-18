from pathlib import Path
import hashlib,json,csv
root=Path('../..')
checks=[]
for r in csv.DictReader(open(root/'results/tables/verified_archives.csv')):
 p=next((root/'data/raw').rglob(r['archive']))
 with p.open('rb') as f:d=hashlib.file_digest(f,'md5').hexdigest()
 assert d==r['md5'] and p.stat().st_size==int(r['bytes'])
 checks.append(f"| {p.name} | {p.stat().st_size:,} | {d} |")
for n,v in json.load(open(root/'data/metadata/final_verification.json'))['frozen_model_sha256'].items():
 p=root/'models'/n
 data=p.read_bytes()
 sha=lambda x:hashlib.sha256(x).hexdigest()
 if sha(data)!=v:
  print(n,sha(data),sha(data.replace(b'\r\n',b'\n'))==v,sha(data.replace(b'\n',b'\r\n'))==v)
  assert n=='registry.json' and v in [sha(data.replace(b'\r\n',b'\n')),sha(data.replace(b'\n',b'\r\n'))]
Path('digests.md').write_text('\n'.join(checks))
print(len(checks),'archives verified')
