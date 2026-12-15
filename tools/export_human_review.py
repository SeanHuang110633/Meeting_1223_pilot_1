"""Create a blinded per-requirement worksheet and private key after a pilot batch."""
import argparse
import csv
import hashlib
import json
import random
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('batch',type=Path);a=p.parse_args()
records=[]
for path in a.batch.glob('P*/*/G*/evaluation.json'):
    arm=path.parent.name;start=path.parent.parent.name;cid=path.parent.parent.parent.name
    records.append((cid,start,arm,path.parent))
random.Random(20261215).shuffle(records)
out=a.batch/'human_review'
if out.exists():raise SystemExit('human_review already exists; preserve the original worksheet and key.')
out.mkdir();rows=[];claims=[];key={}
for i,(cid,start,arm,folder) in enumerate(records,1):
    blind='D'+str(i).zfill(3);key[blind]={'case':cid,'start':start,'arm':arm,'source':str(folder.relative_to(a.batch))}
    if (folder/'diagram.svg').exists():(out/(blind+'.svg')).write_bytes((folder/'diagram.svg').read_bytes())
    if (folder/'diagram.json').exists():(out/(blind+'.json')).write_bytes((folder/'diagram.json').read_bytes())
    raw=folder/'raw_output.txt'
    if not raw.exists():raw=folder.parent/'generation/raw_output.txt'
    if raw.exists():(out/(blind+'.txt')).write_bytes(raw.read_bytes())
    decision=json.loads((folder/'decision.json').read_text())
    for j,claim in enumerate(decision.get('reported_issues',[]),1):
        claims.append({'claim_id':blind+'-C'+str(j),'diagram':blind,'case':cid,'claim':json.dumps(claim,ensure_ascii=False),
                       'supported':'','covered_requirement_ids':'','reviewer':'','notes':''})
    # Exclude algorithmic judgments and group names from the reviewer worksheet.
    for requirement in json.loads((ROOT/'cases'/cid/'human_gold.json').read_text())['criteria']:
        rows.append({'diagram':blind,'case':cid,'requirement':requirement['id'],'description':requirement['description'],
                     'status':'','evidence':'','reviewer':'','notes':''})
with (out/'worksheet.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ['diagram']);writer.writeheader();writer.writerows(rows)
with (out/'claims.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=['claim_id','diagram','case','claim','supported','covered_requirement_ids','reviewer','notes']);writer.writeheader();writer.writerows(claims)
(a.batch/'blind_key.json').write_text(json.dumps(key,indent=2)+'\n')
print('Created blinded worksheet and separate key; assign statuses met / violated / pending / unassessable.')
