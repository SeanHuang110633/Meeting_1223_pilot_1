"""Prepare isolated semantic jobs or replay frozen responses on archived graphs."""
import json,sys,collections
from pathlib import Path
from activity import evaluate,normalize
root=Path(__file__).resolve().parents[1]
out=root/'runs'/'semantic_luna_v1'
def read(p):return json.loads(p.read_text())
def inputs(cid,spec,files):
    known={normalize(a) for vs in spec['aliases'].values() for a in vs}
    labels=sorted({n['label'] for p in files if p.exists() for n in read(p)['nodes']
                   if n['type']=='action' and normalize(n['label']) not in known})
    keys=list(spec['aliases'])
    body=dict(actions={'A'+str(i):spec['aliases'][k][0] for i,k in enumerate(keys)},
              queries={'Q'+str(i):v for i,v in enumerate(labels)})
    return keys,body

def mapping(keys,body,raw):
    def unique(items):
        if len(dict(items))!=len(items):raise ValueError('duplicate keys')
        return dict(items)
    obj=json.loads(raw,object_pairs_hook=unique)
    if not isinstance(obj,dict) or set(obj)!=set(body['queries']):raise ValueError('query mismatch')
    result={}
    for q,v in obj.items():
        if v not in [*body['actions'],'none','review']:raise ValueError(v)
        result[body['queries'][q]]=dict(match=keys[int(v[1:])] if v.startswith('A') else None,reason=v)
    return result

def main(stage):
    cases={}
    for i in range(1,4):
        cid='P0'+str(i)
        files=sorted((root/'runs').glob('pilot_20261217*/'+cid+'/*/G*/diagram.json'))
        spec=read(root/'cases'/cid/'spec.json')
        keys,body=inputs(cid,spec,files)
        folder=out/('job'+str(i))
        prompt=(root/'calibration/shared/prompt.txt').read_text()+json.dumps(body,indent=2)
        if stage=='prepare':
            folder.mkdir(parents=True,exist_ok=True)
            if body['queries']:
                with (folder/'prompt.txt').open('x') as f:f.write(prompt)
            print(cid,body['queries'])
            continue
        matches={}
        if body['queries']:
            if (folder/'prompt.txt').read_text()!=prompt:raise ValueError('input changed')
            matches=mapping(keys,body,(folder/'raw.txt').read_text())
        cases[cid]=dict(matches=matches,files=files,spec=spec)
    if stage=='compare':compare(cases)


def counts(ev):
    c=collections.Counter(r['status'] for r in ev['requirements'])
    state=('invalid' if ev['format_status']!='valid' else 'violated' if c['violated']
           else 'pending' if c['pending'] else 'pass')
    return dict(state=state,tests=dict(c))

def compare(cases):
    baseline=read(root/'runs/recheck_1219.json')
    rows={}
    for cid,case in cases.items():
        for file in case['files']:
            path=file.with_name('evaluation.json')
            key=str(path.relative_to(root))
            previous=read(path)
            check=baseline[key]['evaluation']
            new=evaluate(read(file),case['spec'],luna=case['matches'])
            rows[key]=dict(original=counts(previous),embedding=counts(check),luna=counts(new),evaluation=new)
    if set(rows)!=set(baseline):raise ValueError('Batch mismatch')
    summary={}
    for batch in ('pilot_20261217','pilot_20261217_luna'):
        for case in ('P01','P02','P03','all'):
            group=[v for k,v in rows.items() if k.split('/')[1]==batch and case in ('all',k.split('/')[2])]
            stats={}
            for stage in ('original','embedding','luna'):
                states=collections.Counter(v[stage]['state'] for v in group)
                tests=sum((collections.Counter(v[stage]['tests']) for v in group),collections.Counter())
                stats[stage]=[states['pending'],sum(v[stage]['tests'].get('pending',0)>0 for v in group),tests['pending'],sum(tests.values())]
            print(batch,case,stats)
            summary[batch+'/'+case]=stats
    print('changed vs embedding',sum(r['embedding']!=r['luna'] for r in rows.values()))
    with (out/'comparison.json').open('x') as f:
        json.dump(dict(model='gpt-5.6-luna',effort='low',matches={k:v['matches'] for k,v in cases.items()},
            columns=['pending_only','any_pending','pending_tests','scored_tests'],summary=summary,rows=rows),f,indent=2)

if __name__=='__main__':main(sys.argv[1])
