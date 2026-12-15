"""Summarize human labels with explicit denominators; no significance claims."""
import argparse
import collections
import csv
import json
from pathlib import Path

p=argparse.ArgumentParser();p.add_argument('batch',type=Path);a=p.parse_args()
key=json.loads((a.batch/'blind_key.json').read_text())
with (a.batch/'human_review/worksheet.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
allowed={'met','violated','pending','unassessable'}
if any(r['status'] not in allowed for r in rows):raise SystemExit('Finish all human labels first: met / violated / pending / unassessable.')
indexed={}
for row in rows:
    k=key[row['diagram']];index=(k['case'],k['start'],k['arm'],row['requirement'])
    if index in indexed:raise SystemExit('Duplicate human label: '+str(index))
    indexed[index]=row['status']
buckets=collections.defaultdict(collections.Counter)
for (cid,start,arm,req),status in indexed.items():
    origin='natural' if start.startswith('natural_') else 'controlled'
    b=buckets[(cid,origin,arm)]
    for field in ['total','met','violated','pending','unassessable','original_met','original_violated','damaged','fixed','post_unresolved_from_assessable']:
        b.setdefault(field,0)
    b['total']+=1;b[status]+=1
    pre=indexed.get((cid,start,'G1_keep',req))
    if pre is None:raise SystemExit('Missing G1 baseline for '+str((cid,start,req)))
    if pre=='met':
        b['original_met']+=1
        if status=='violated':b['damaged']+=1
    if pre=='violated':
        b['original_violated']+=1
        if status=='met':b['fixed']+=1
    if pre in {'met','violated'} and status in {'pending','unassessable'}:b['post_unresolved_from_assessable']+=1
output=[]
for (cid,origin,arm),b in sorted(buckets.items()):
    ratio=lambda n,d:round(b[n]/b[d],4) if b[d] else None
    output.append({'case':cid,'origin':origin,'arm':arm,**dict(b),
                   'confirmed_met_over_all':ratio('met','total'),'fix_rate':ratio('fixed','original_violated'),
                   'damage_rate':ratio('damaged','original_met')})
claim_summary=[]
claims_file=a.batch/'human_review/claims.csv'
if claims_file.exists():
    with claims_file.open(encoding='utf-8-sig') as f:claims=list(csv.DictReader(f))
    claim_counts=collections.defaultdict(collections.Counter)
    for claim in claims:
        info=key[claim['diagram']];group=(info['case'],'natural' if info['start'].startswith('natural_') else 'controlled',info['arm'])
        state=claim['supported'].strip() or 'pending'
        if state not in {'yes','no','pending'}:raise SystemExit('Claim supported must be yes / no / pending.')
        claim_counts[group][state]+=1
    for (cid,origin,arm),counts in sorted(claim_counts.items()):
        assessed=counts['yes']+counts['no']
        claim_summary.append({'case':cid,'origin':origin,'arm':arm,'supported':counts['yes'],'unsupported':counts['no'],'pending':counts['pending'],
                              'false_claim_rate':counts['no']/assessed if assessed else None})
(a.batch/'human_summary.json').write_text(json.dumps({'scope':'Human judgments; repeated runs grouped by case; no statistical independence assumed','results':output,'claims':claim_summary},indent=2)+'\n')
print(json.dumps(output,indent=2))
