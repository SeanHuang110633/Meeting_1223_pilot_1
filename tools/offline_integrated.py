"""Freeze the G3 repair delta. Never generate or send a request."""
import csv,json,collections,hashlib
from pathlib import Path
from integrated_validator import review_graph
from activity import validate

root=Path(__file__).resolve().parents[1]
base=root/'runs/multimodel_c2ffac7'
if not (base/'remote_qwen3_14b_v1').exists():
    base=root/'results'
v=root/'runs/multimodel_c2ffac7/validator_v2'
out=v/'integrated'
out.mkdir(parents=True,exist_ok=True)
plan=v/'plan_1473477'
def read(p):return json.loads(p.read_text())
def table(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def save(name,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader()
        w.writerows(rows)
policies={**read(root/'tools/replay_policy.json'),**read(root/'validation_v1/policy.json')}
specs={}
for cid,policy in policies.items():
    d=(root if cid<'P04' else root/'validation_v1')/'cases'/cid
    specs[cid]=dict(read(d/'spec.json'),policy=policy)
    for kind in ('gold','equivalent','defect'):
        ev=review_graph(read(d/(kind+'.graph.json')),specs[cid])
        assert ev['state']==('failed' if kind=='defect' else 'pass'),(cid,kind)
old=read(root/'results/validator_v2_pilot/old_decisions.json')
matches=read(root/'results/validator_v2_pilot/matches.json')
remote={}
for m in ['deepseek','qwen3']:
    diff=plan/(m+'_differences.csv')
    if not diff.exists():diff=next((root/'results').glob('remote_'+m+'_*_v1_match_replay/differences.csv'))
    for r in table(diff):
        remote[m,r['case_id'],r['start_id'],r['arm']]=r
assert len(remote)==384
rows=table(v/'comparison.csv')
index={}
decisions=[]
changes={}
checks={}
for r in rows:
    k=(r['model'],r['case'],r['start'],r['arm'])
    key=r['path']
    p=base/key
    replay=remote.get(k)
    assert replay is None or replay['old_state']==r['old']
    state=replay['new_state'] if replay else r['old']
    mode='archived'
    if r['old']=='invalid' or (k[1]=='P04' and k[2].startswith('natural')):
        graph=read(p)
        ev=review_graph(graph,specs[k[1]],matches.get(key))
        state=ev['state']
        mode=ev['layer']
        checks[key]=ev
    assert state!='NEEDS_RERUN'
    r.update(replay=replay['new_state'] if replay else '',integrated=state,mode=mode)
    index[k]=r
    if k[3]!='G1':continue
    source=key.replace('G1/diagram.json','G3/decision.json')
    before=old.get(source,{}).get('evidence')
    trigger=state in ('invalid','failed')
    after=before
    if not trigger:after=None
    elif mode=='behavior':
        assert ev['blocked']
        after=dict(format_errors=[],violations=[dict(kind='blocked',scenario=sc,**b)
          for sc,items in ev['blocked'].items() for b in items])
    elif mode=='structure':
        required={x[0] for x in ev['evidence']}
        errors=[e for e in validate(graph) if e.startswith('degree: ') and e.split()[1] in required]
        assert len(errors)==len(required)
        after=dict(format_errors=errors,violations=[])
    elif mode=='data':after=dict(format_errors=ev['evidence'],violations=[])
    elif mode=='requirements':after=dict(format_errors=[],violations=ev['evidence'])
    assert bool(after)==trigger,k
    status=('repair' if before!=after else 'reuse') if trigger else ('hold' if state=='pending' else 'keep')
    if status=='repair':
        changes[source]=dict(original=before,updated=after)
    decisions.append(dict(model=k[0],case=k[1],start=k[2],arm='G3',old_trigger=bool(before),trigger=trigger,
        state=state,reason=mode,decision=status,source=key,evidence_key=source if status=='repair' else ''))
for r in decisions:
    g3=index[r['model'],r['case'],r['start'],'G3']
    assert r['old_trigger']==(g3['trigger']=='True')
    g3['policy_outcome']=('NEEDS_RERUN' if r['decision']=='repair' else g3['integrated'] if r['decision']=='reuse' else r['state'])
for r in rows:r.setdefault('policy_outcome','')
assert len(decisions)==144 and len(old)==71
save('scores.csv',rows)
save('decisions.csv',decisions)
save('rerun.csv',[r for r in decisions if r['decision']=='repair'])
for name,data in [('evidence',changes),('checks',checks)]:
    (out/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2))
print(collections.Counter((r['model'],r['decision']) for r in decisions))
print(collections.Counter((r['case'],r['reason']) for r in decisions if r['decision']=='repair'))
print(collections.Counter((r['model'],r['integrated']) for r in rows if r['case']=='P04' and r['start'].startswith('natural')))
print(collections.Counter(r['policy_outcome'] for r in rows if r['arm']=='G3'))
print(collections.Counter((r['arm'],r['integrated']) for r in rows))
