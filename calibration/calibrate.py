"""Run cache, tune, then test in separate steps."""
import hashlib, json, sys
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'tools'))
from semantic import suggest
from activity import normalize

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(name,data):
    with (base/name).open('x') as f:
        json.dump(data,f,indent=2,ensure_ascii=False)

def metrics(rows,threshold,gap):
    correct=accepted=positive=manual=0
    for label,ranked,blocked in rows:
        positive+=label.startswith('A')
        manual+=label=='review'
        best,second=ranked[:2]
        if not blocked and best[0]>=threshold and best[0]-second[0]>=gap:
            accepted+=1
            correct+=best[1]==label
    return dict(threshold=threshold,gap=gap,n=len(rows),manual=manual,correct=correct,
                accepted=accepted,wrong=accepted-correct,positive=positive,
                precision=correct/accepted if accepted else None,
                recall=correct/positive if positive else None,
                f1=2*correct/(accepted+positive) if accepted+positive else None,
                coverage=accepted/len(rows))

def grid(rows):
    return [metrics(rows,t/100,g/100) for t in range(65,96) for g in range(0,21,2)]

def main(stage):
    data=json.loads((base/'data.json').read_text())
    key=digest(base/'data.json')
    versions={str(p.name):digest(p) for p in [base/'queries.txt',base/'calibrate.py',base.parent/'tools/semantic.py',base.parent/'tools/legacy_matcher/bpmn_matcher.py']}
    items={}
    for cid,c in data['cases'].items():
        aliases={'A'+str(j):[a] for j,a in enumerate(c['actions'])}
        for i,q in enumerate(c['queries']):
            if normalize(q) in [normalize(a) for a in c['actions']]:
                raise ValueError('Exact alias bypasses embedding: '+q)
            items[cid+'-'+str(i)]=(q,aliases)
    if stage=='cache':
        cache={}
        from semantic import similarity
        for k,(q,aliases) in items.items():
            result=suggest(q,aliases)
            ranked=sorted([(similarity(q,v[0]),a) for a,v in aliases.items()],reverse=True)
            cache[k]=[ranked,result['reason']=='polarity_or_compound']
        write('scores.json',dict(key=key,versions=versions,items=cache))
        print(len(cache),'queries',sum(len(r) for r,b in cache.values()),'comparisons')
        return
    if stage not in ('tune','test'):raise SystemExit('cache | tune | test')
    paths=[base/'scores.json',base/'labels.json']
    scores,labels=[json.loads(p.read_text()) for p in paths]
    if scores['key']!=key or labels['key']!=key or scores['versions']!=versions:
        raise SystemExit('Version mismatch')
    lock=[digest(p) for p in paths]
    groups={'dev':[],'test':[]}
    for k,(_,aliases) in items.items():
        y=labels['labels'].get(k,{}).get('label')
        if y not in [*aliases,'none','review']:raise SystemExit('Missing/invalid label '+k)
        group='dev' if k.split('-')[0] in data['dev'] else 'test'
        groups[group].append((y,*scores['items'][k]))
    if stage=='tune':
        table=grid(groups['dev'])
        eligible=[r for r in table if (r['precision'] or 0)>=.95 and r['accepted']>=20]
        chosen=max(eligible,key=lambda r:(r['accepted'],r['precision'],r['threshold'],r['gap']),default=None)
        write('selection.json',dict(lock=lock,chosen=chosen,grid=table))
        print(chosen)
    else:
        selection=json.loads((base/'selection.json').read_text())
        chosen=selection['chosen']
        if selection['lock']!=lock or not chosen:raise SystemExit('No valid frozen selection')
        report=metrics(groups['test'],chosen['threshold'],chosen['gap'])
        write('heldout.json',report)
        print(report)

if __name__=='__main__':main(sys.argv[1])
