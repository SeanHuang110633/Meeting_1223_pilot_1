"""Offline queue. A fresh worker sees a single numbered input, never the job log."""
from pathlib import Path
import sys,json,hashlib,collections,csv,io,random,argparse
D=Path(__file__).resolve().parent
ROOT=D.parent
sys.path.insert(0,str(ROOT/'tools'))
from activity import evaluate,validate,repair_evidence,parse_response,render
from run_pilot import neutral_ids
from repair_compare import check_issues,save,dump
from luna_match import read,inputs,mapping

import urllib.request, time, tempfile
CASES=[f'P{i:02}' for i in range(1,9)]
MODEL='gemma4:12b'
V=ROOT/'validation_v1'
def case_dir(cid):
    return (ROOT if cid in CASES[:3] else V)/'cases'/cid

def sources():
    for cid,c in zip(CASES,read(ROOT/'source_manifest.json')['cases'][:3]):
        assert c['id']==read(case_dir(cid)/'spec.json')['source_id']
        for a in c['files']:
            name='description.txt' if 'Process_Description/' in a['path'] else 'reference.csv.txt'
            yield ROOT/'private_sources'/cid/name,a['url'],a['sha256']
    for a in read(V/'sources.json'):
        yield ROOT/a['file'],a['url'].replace('github.com/','raw.githubusercontent.com/').replace('/blob/','/'),a['sha256']

def fetch():
    for f,url,digest in sources():
        if not f.exists():
            data=urllib.request.urlopen(url,timeout=60).read()
            if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(f)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        if sha(f)!=digest:raise ValueError(f)
        print('Verified',f.relative_to(ROOT))

STARTS=['gold','equivalent','defect','natural_1','natural_2','natural_3']
ARMS=['G1','G2','G3','G4']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prompt(name):return (ROOT/'prompts'/(name+'.txt')).read_text()
def generation(cid,spec):
    return dict(variables=spec['variables'],description=(ROOT/'private_sources'/cid/'description.txt').read_text(),format=prompt('format'))

def check():
    for line in (D/'inputs.sha256').read_text().splitlines():
        digest,name=line.split()
        if sha(ROOT/name)!=digest:raise ValueError(name)
    for f,url,digest in sources():
        if sha(f)!=digest:raise ValueError(f)
    for name,digest in read(V/'approved.json').items():
        if sha(ROOT/name)!=digest:raise ValueError(name)
    policy={**read(ROOT/'tools/replay_policy.json'),**read(V/'policy.json')}
    specs={}
    for cid in CASES:
        p=case_dir(cid)
        s=read(p/'spec.json')
        s['policy']=policy[cid]
        h=read(p/'human_gold.json')
        if {s['review_status'],h['status'],*[r['review_status'] for r in h['criteria']]}!={'approved_by_user'}:
            raise ValueError(cid)
        for name in STARTS[:3]:
            g=neutral_ids(read(p/(name+'.graph.json')))
            ev=evaluate(g,s,luna={})
            if ev['format_errors'] or any(r['status']=='pending' for r in ev['requirements']) or bool(repair_evidence(ev)['violations'])!=(name=='defect'):
                raise ValueError((cid,name))
        specs[cid]=s
    return specs

def csvfile(path,rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    save(path,'\ufeff'+buf.getvalue())

class Queue:
    def __init__(self,path):
        self.path=path
        self.jobs=[]
    def ask(self,folder,stage,text):
        # Stable numbering independent of completion order.
        key=folder.relative_to(self.path).as_posix()+'/'+stage
        number=hashlib.sha256(key.encode()).hexdigest()[:16]
        f=self.path/'exchange'/number
        save(f,text)
        log=dict(job=number,stage=stage,source=key,model=MODEL,
                 input_chars=len(text),input_sha256=sha(f))
        dump(folder/stage/'request.json',dict(log,prompt=text))
        answer=f.with_suffix('.out')
        raw=None
        if answer.exists():
            raw=answer.read_text()
            save(folder/stage/'raw.txt',raw)
        self.jobs.append(dict(log,complete=raw is not None,output_chars=len(raw) if raw is not None else None))
        return raw

def scored(q,folder,g,cid,spec):
    path=folder/'diagram.json'
    dump(path,g)
    try:errors=validate(g)
    except (TypeError,KeyError,AttributeError):errors=['invalid_schema']
    matches={}
    if not errors or all(x.startswith('degree: ') for x in errors):
        keys,body=inputs(cid,spec,[path])
        if body['queries']:
            raw=q.ask(folder,'match',(ROOT/'calibration/shared/prompt.txt').read_text()+json.dumps(body,indent=2))
            if raw is None:return None
            try:matches=mapping(keys,body,raw)
            except (ValueError,TypeError,IndexError):
                dump(folder/'match/error.json',{'error':'unresolved matcher response'})
    if errors and not all(x.startswith('degree: ') for x in errors):
        ev=dict(format_status='invalid',format_errors=errors,requirements=[])
    else:
        ev=evaluate(g,spec,luna=matches)
    def tag(x):
        if isinstance(x,dict):
            if x.get('model')=='gpt-5.6-luna':x['model']=MODEL
            for child in x.values():tag(child)
        elif isinstance(x,list):
            for child in x:tag(child)
    tag(ev)
    dump(folder/'evaluation.json',ev)
    if not errors and not (folder/'diagram.svg').exists():render(g,folder/'diagram.svg')
    return ev

def parse(raw,repair=False):
    try:
        data=parse_response(raw)
        if repair:
            if not isinstance(data,dict) or not isinstance(data.get('issues'),list):return None
            return data.get('diagram')
        return data
    except (ValueError,TypeError):return None

def run(path):
    specs=check()
    q=Queue(path)
    dump(path/'protocol.json',dict(model=MODEL,approved=sha(D/'inputs.sha256'),
         runner=sha(Path(__file__)),expected=192,exploratory=['P08']))
    generated={}
    for cid,s in specs.items():
        for name in STARTS[3:]:
            raw=q.ask(path/cid/name,'generation',prompt('generate').format(**generation(cid,s)))
            if raw is not None:generated[cid,name]=raw
    if len(generated)!=24:return q
    for cid,s in specs.items():
        criteria=json.dumps({k:s[k] for k in ['aliases','scenarios','rules']},ensure_ascii=False)
        for name in STARTS:
            base=path/cid/name
            raw=generated.get((cid,name))
            g=parse(raw) if raw is not None else read(case_dir(cid)/(name+'.graph.json'))
            try:g=neutral_ids(g)
            except (TypeError,KeyError,AttributeError):g=None
            candidate=json.dumps(g,ensure_ascii=False) if g is not None else raw
            context=dict(generation(cid,s),criteria=criteria,candidate=candidate)
            original=scored(q,base/'G1',g,cid,s)
            if original is None:continue
            dump(base/'G1/decision.json',dict(trigger=False))
            for arm in ARMS[1:]:
                folder=base/arm
                trigger=True
                evidence='No algorithmic evidence supplied. Inspect using the same reviewed criteria.'
                if arm=='G3':
                    evidence=repair_evidence(original)
                    trigger=bool(evidence['format_errors'] or evidence['violations'])
                if arm=='G4':
                    response=q.ask(folder,'critique',prompt('critique').format(**context))
                    if response is None:continue
                    try:
                        obj=parse_response(response)
                        issues=check_issues(obj,g) if not original['format_errors'] else obj['issues']
                        if not isinstance(issues,list):raise ValueError
                    except (TypeError,KeyError,ValueError,AttributeError):
                        issues=[]
                        dump(folder/'critique/error.json',dict(error='invalid_critique'))
                    evidence=dict(format_errors=original['format_errors'],critique=issues)
                    trigger=bool(original['format_errors'] or issues)
                dump(folder/'decision.json',dict(trigger=trigger,evidence=evidence))
                if trigger:
                    msg=prompt('repair').format(**context,evidence=evidence if arm=='G2' else json.dumps(evidence))
                    answer=q.ask(folder,'repair',msg)
                    if answer is None:continue
                    scored(q,folder,parse(answer,True),cid,s)
                else:
                    dump(folder/'diagram.json',g)
                    dump(folder/'evaluation.json',original)
                    if (base/'G1/diagram.svg').exists():save(folder/'diagram.svg',(base/'G1/diagram.svg').read_text())
    if len(list(path.glob('P*/*/G*/evaluation.json')))==192:
        dump(path/'calls.json',q.jobs)
        blind(path)
        report(path)
    return q

def blind(path):
    items=sorted(path.glob('P*/*/G*/evaluation.json'))
    keyfile=path/'blind_key.json'
    if keyfile.exists():key=read(keyfile)
    else:
        random.SystemRandom().shuffle(items)
        key={f'D{i:03}':f.parent.relative_to(path).as_posix() for i,f in enumerate(items,1)}
        dump(keyfile,key)
    dest=path/'human_review'
    rows=[]
    for label,rel in key.items():
        cid=rel.split('/')[0]
        folder=path/rel
        # Re-render from canonical IDs, without agent feedback, filenames or scores.
        g=read(folder/'diagram.json')
        if not read(folder/'evaluation.json')['format_errors']:
            if not (dest/(label+'.svg')).exists():
                dest.mkdir(exist_ok=True)
                render(neutral_ids(g),dest/(label+'.svg'))
        else:dump(dest/(label+'.json'),g)
        for r in read(case_dir(cid)/'human_gold.json')['criteria']:
            rows.append(dict(diagram=label,case=cid,requirement=r['id'],description=r['description'],status='',notes=''))
    csvfile(dest/'template.csv',rows)

def report(path,human=False):
    jobs=read(path/'calls.json')
    key=read(path/'blind_key.json')
    if len(set(key.values()))!=192:raise ValueError('incomplete key')
    labels={}
    if human:
        with (path/'human_review/worksheet.csv').open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                rel=key[row['diagram']]
                item=rel,row['requirement']
                if item in labels or row['case']!=rel.split('/')[0] or row['status'] not in ['met','violated','pending','unassessable']:
                    raise ValueError(item)
                labels[item]=row['status']
        if len(labels)!=sum(len(read(case_dir(c)/'human_gold.json')['criteria'])*24 for c in CASES):raise ValueError('incomplete worksheet')
    groups=collections.defaultdict(collections.Counter)
    detail=[]
    for cid in CASES:
        criteria=read(case_dir(cid)/'human_gold.json')['criteria']
        for start in STARTS:
            for arm in ARMS:
                rel=f'{cid}/{start}/{arm}'
                folder=path/rel
                ev=read(folder/'evaluation.json')
                invalid=bool(ev['format_errors'])
                if human:
                    vals={r['id']:labels[rel,r['id']] for r in criteria}
                else:
                    vals={r['id']:('met' if r['status']=='supported_on_tested_paths' else r['status']) for r in ev['requirements']}
                if invalid:vals={k:'unassessable' for k in vals}
                state=('invalid' if invalid else 'failed' if 'violated' in vals.values() or (not human and ev.get('decision_violations'))
                       else 'pass' if vals and set(vals.values())=={'met'} else 'pending')
                if (folder/'critique/error.json').exists() and not read(folder/'decision.json')['trigger']:
                    state='pending'
                    vals={k:'pending' for k in vals}
                if arm=='G1':before,base_state=vals,state
                trigger=read(folder/'decision.json')['trigger']
                origin='natural' if start.startswith('natural') else start
                c=groups[cid,origin,arm]
                c[state]+=1;c['triggers']+=int(trigger)
                c['correct_before']+=int(base_state=='pass')
                c['unnecessary']+=int(base_state=='pass' and trigger)
                c['critique_failure']+=int((folder/'critique/error.json').exists())
                c['match_failure']+=int((folder/'match/error.json').exists())
                for stage in ['generation','critique','repair','match']:
                    prefix=rel if stage!='generation' else f'{cid}/{start}'
                    c[stage]+=sum(j['source']==prefix+'/'+stage for j in jobs) if stage!='generation' or arm=='G1' else 0
                for k,pre in before.items():
                    post=vals.get(k,'unassessable')
                    if pre in ('met','violated'):
                        c[pre]+=1
                        c['lost' if pre=='met' else 'fixed']+=int(post==('violated' if pre=='met' else 'met'))
                        c['unresolved']+=int(post not in ('met','violated'))
                detail.append(dict(case=cid,start=start,arm=arm,state=state,trigger=trigger,format_errors=str(ev['format_errors'])))
    rows=[]
    for (cid,origin,arm),c in groups.items():
        def rate(a,b):return round(c[a]/c[b],5) if c[b] else 'NA'
        row=dict(case=cid,scope='supplement' if cid=='P08' else ('development' if cid in CASES[:3] else 'main'),origin=origin,arm=arm)
        row.update({k:c[k] for k in 'pass failed invalid pending triggers correct_before unnecessary met lost violated fixed unresolved generation critique repair match critique_failure match_failure'.split()})
        rows.append(dict(row,repair_rate=rate('fixed','violated'),regression_rate=rate('lost','met'),unnecessary_rate=rate('unnecessary','correct_before')))
    prefix='human' if human else 'auto'
    csvfile(path/(prefix+'_summary.csv'),rows)
    csvfile(path/(prefix+'_detail.csv'),detail)

OPTIONS=dict(num_ctx=8192,num_predict=3072,temperature=0.3)
def api(name,data=None):
    req=urllib.request.Request('http://127.0.0.1:11434/api/'+name,None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=900) as r:return json.load(r)

def execute(path):
    model=next(m for m in api('tags')['models'] if m['name']==MODEL)
    dump(path/'engine.json',dict(model=MODEL,digest=model['digest'],version=api('version')['version'],options=OPTIONS,think=False))
    while True:
        q=run(path)
        todo=[j for j in q.jobs if not j['complete']]
        print('Completed',len(q.jobs)-len(todo),'queued',len(todo),flush=True)
        if not todo:break
        for j in todo:
            f=path/'exchange'/j['job']
            seed=int(j['job'][:7],16)
            print(j['source'],seed,flush=True)
            record=f.with_suffix('.json')
            if not record.exists():
                result=api('chat',dict(model=MODEL,stream=False,think=False,options=dict(OPTIONS,seed=seed),
                                       messages=[dict(role='user',content=f.read_text())]))
                if not result.get('done') or not result['message']['content'].strip():raise ValueError(j['job'])
                tmp=record.with_suffix('.tmp')
                tmp.write_text(json.dumps(result,ensure_ascii=False))
                tmp.replace(record)
            data=read(record)
            tmp=f.with_suffix('.part')
            tmp.write_text(data['message']['content'])
            tmp.replace(f.with_suffix('.out'))
            if data.get('done_reason')=='length':print('Truncated',j['source'],flush=True)
    assert len(read(path/'blind_key.json'))==192
    metrics=[]
    for j in q.jobs:
        rec=read(path/'exchange'/(j['job']+'.json'))
        metrics.append(dict(j,seed=int(j['job'][:7],16),**{k:rec.get(k) for k in ('prompt_eval_count','eval_count','total_duration','done_reason')}))
    csvfile(path/'usage.csv',metrics)
    print('Finished',len(metrics),'calls, 192 diagrams')

def offline():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        for step in range(8):
            q=run(path)
            todo=[j for j in q.jobs if not j['complete']]
            if not step:assert len(todo)==24
            if not todo:break
            for j in todo:
                c,start=j['source'].split('/')[:2]
                f=path/'exchange'/j['job']
                g=read(case_dir(c)/'gold.graph.json')
                if j['stage']=='generation':
                    assert 'REVIEWED CRITERIA' not in f.read_text() and '"aliases"' not in f.read_text()
                    ans=g
                elif j['stage']=='critique':ans={'issues':[]}
                elif j['stage']=='match':ans={}
                else:ans=dict(issues=[],diagram=g)
                f.with_suffix('.out').write_text(json.dumps(ans))
        assert not todo and len(read(path/'blind_key.json'))==192
        print('Offline fixture OK, 192 diagrams, no model calls')

if __name__=='__main__':
    if not sys.flags.utf8_mode:raise SystemExit('Use python -X utf8 remote/pilot.py ...')
    a=argparse.ArgumentParser()
    a.add_argument('mode',choices=['fetch','check','offline','smoke','run'])
    mode=a.parse_args().mode
    if mode=='fetch':fetch()
    elif mode=='check':print(list(check()))
    elif mode=='offline':offline()
    elif mode=='smoke':
        r=api('chat',dict(model=MODEL,stream=False,think=False,options=OPTIONS,messages=[dict(role='user',content='Return only JSON {"ready":true}')]))
        print(r['message']['content'],r.get('eval_count'),r.get('eval_duration'))
        assert json.loads(r['message']['content'])=={'ready':True}
    else:
        check()
        execute(ROOT/'runs/remote_gemma4_12b_v1')
