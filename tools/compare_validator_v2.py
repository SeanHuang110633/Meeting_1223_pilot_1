"""Frozen c2ffac7 automatic scores. No generation, repair or matcher calls."""
from pathlib import Path
import csv, json, collections, ast
import activity as old
from activity_v2 import evaluate

root=Path(__file__).resolve().parents[1]
base=root/'runs/multimodel_c2ffac7'
if not (base/'remote_qwen3_14b_v1').exists():
    base=root/'results'
out=root/'runs/multimodel_c2ffac7/validator_v2'
out.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text())
def save(name,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader()
        w.writerows(rows)
policies={**read(root/'tools/replay_policy.json'),**read(root/'validation_v1/policy.json')}
specs={}
controls=[]
for cid,policy in policies.items():
    d=(root if cid<'P04' else root/'validation_v1')/'cases'/cid
    specs[cid]=dict(read(d/'spec.json'),policy=policy)
    for kind in ('gold','equivalent','defect'):
        g=read(d/(kind+'.graph.json'))
        s=specs[cid]
        v1=old.evaluate(g,s)
        v2=evaluate(g,s)
        expected='failed' if kind=='defect' else 'pass'
        assert not v1['format_errors'] and not any(r['status']=='pending' for r in v1['requirements'])
        assert bool(old.repair_evidence(v1)['violations'])==(kind=='defect')
        assert v2['state']==expected,(cid,kind,v2)
        controls.append(dict(case=cid,kind=kind,old=expected,new=v2['state']))
save('controls.csv',controls)
matches=read(root/'results/validator_v2_pilot/matches.json')
rows=[]
evidence={}
for f in sorted(base.glob('remote*/auto_detail.csv')):
    if f.parent.name not in ('remote_qwen3_14b_v1','remote_deepseek_r1_14b_v1','remote_gemma3_12b_v1'):continue
    for r in csv.DictReader(f.open(encoding='utf-8-sig')):
        cid,start,arm=r['case'],r['start'],r['arm']
        p=f.parent/'review'/cid/start/arm/'diagram.json'
        key=str(p.relative_to(base))
        prev=r['state']
        if p.exists():
            graph=read(p)
            assert old.validate(graph)==ast.literal_eval(r['format_errors']),key
        else:
            assert start in ('gold','equivalent','defect') and r['trigger']=='False' and prev!='invalid'
        if prev=='invalid':
            ev=evaluate(graph,specs[cid],matches.get(key))
            evidence[key]=ev
            new,layer=ev['state'],ev['layer']
        else:
            # Keep archived matcher, critique fallback, and policy decisions for V1-compliant graphs.
            new,layer=prev,'cached'
            if p.exists():
                check=evaluate(graph,specs[cid])
                assert check['layer'] not in ('behavior','structure','data','scope'),key
            else:
                assert not r['start'].startswith('natural')
                assert any(c['case']==cid and c['kind']==start for c in controls)
        rows.append(dict(model=f.parent.name.split('_')[1],case=cid,start=start,arm=arm,old=prev,new=new,
                         layer=layer,trigger=r['trigger'],path=key))
assert len(rows)==576 and len(evidence)==234
save('comparison.csv',rows)
(out/'evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=1))
index={(r['model'],r['case'],r['start'],r['arm']):r for r in rows}
triggers=[]
for r in rows:
    if r['arm']!='G1':continue
    original=index[r['model'],r['case'],r['start'],'G3']['trigger']=='True'
    new=original if r['old']!='invalid' else r['new'] in ('failed','invalid')
    change=('still_invalid' if r['new']=='invalid' else 'changed_evidence' if new else 'pending' if r['new']=='pending' else 'skip') if r['old']=='invalid' else 'unchanged'
    triggers.append(dict(model=r['model'],case=r['case'],start=r['start'],old=original,new=new,review=change))
save('triggers.csv',triggers)
summary=[]
for col in ('model','arm','all'):
    for k in sorted(set(r.get(col,'all') for r in rows)):
        group=[r for r in rows if r.get(col,'all')==k]
        stat=dict(group=k,n=len(group))
        for state in ('invalid','failed','pending','pass'):
            for v in ('old','new'):stat[v+'_'+state]=sum(r[v]==state for r in group)
        summary.append(stat)
        print(*stat.values())
save('summary.csv',summary)
print(collections.Counter(r['layer'] for r in rows))
print(collections.Counter((r['model'],r['review'],r['old'],r['new']) for r in triggers))
for r in rows:
    if r['old']=='invalid' and r['new'] in ('pass','pending'):print(r['model'],r['case'],r['start'],r['arm'],r['new'],r['layer'])
