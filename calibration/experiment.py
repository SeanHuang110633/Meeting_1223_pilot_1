"""Prepare identical requests, dispatch locally or export isolated jobs, then score."""
import argparse, hashlib, json, time, urllib.request
from pathlib import Path


ROOT=Path(__file__).resolve().parent
METHODS=['M2_gemma','M3_luna']

def read(path):
    return json.loads(path.read_text())

def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:
        json.dump(obj,f,indent=2,ensure_ascii=False)

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def jobs():
    text=(ROOT/'shared/data.json').read_text()
    if digest(text)!='9230135322bf7788feb221ee4d3bceeb2a6e40a2cd98aeb67d11eb5e1582ab85':
        raise ValueError('Source data differs from the reviewed version')
    data=json.loads(text)
    template=(ROOT/'shared/prompt.txt').read_text()
    for i,(cid,case) in enumerate(data['cases'].items(),1):
        refs={'A'+str(j):s for j,s in enumerate(case['actions'])}
        queries={'Q%02d'%(j+1):s for j,s in enumerate(case['queries'])}
        body=dict(actions=refs,queries=queries)
        yield 'job%02d'%i,cid,body,template+json.dumps(body,ensure_ascii=False,indent=2)

def prepare():
    for method in METHODS:
        folder=ROOT/method/'inputs'
        folder.mkdir(exist_ok=True)
        for job,_,_,prompt in jobs():
            path=folder/(job+'.txt')
            if path.exists() and path.read_text()!=prompt:
                raise ValueError('Input changed: '+str(path))
            path.write_text(prompt)

def api(endpoint,body=None):
    req=urllib.request.Request('http://127.0.0.1:11434/api/'+endpoint,
        data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=300) as r:return json.load(r)

def batch_path(method,name):
    if not name.isidentifier():raise ValueError('Invalid batch name')
    return ROOT/method/'runs'/name

def dispatch(method,name):
    cfg=read(ROOT/method/'config.json')
    batch=batch_path(method,name)
    batch.mkdir(parents=True,exist_ok=False)
    save(batch/'config.json',cfg)
    if method=='M2_gemma':
        tags=api('tags')['models']
        save(batch/'model.json',next(m for m in tags if m['name']==cfg['model']))
    for job,_,_,prompt in jobs():
        if (ROOT/method/'inputs'/(job+'.txt')).read_text()!=prompt:raise ValueError(job)
        folder=batch/job
        folder.mkdir()
        (folder/'prompt.txt').write_text(prompt)
        if method=='M3_luna':continue
        req=dict(**cfg,stream=False,messages=[dict(role='user',content=prompt)])
        save(folder/'request.json',req)
        t=time.monotonic()
        try:res=api('chat',req)
        except Exception as e:
            save(folder/'transport_error.json',dict(error=str(e)))
            raise
        save(folder/'response.json',res)
        save(folder/'timing.json',dict(seconds=time.monotonic()-t))
        (folder/'raw.txt').write_text(res.get('message',{}).get('content',''))
        print(job,flush=True)

def decode(text,body):
    def unique(pairs):
        if len(dict(pairs))!=len(pairs):raise ValueError('duplicate ID')
        return dict(pairs)
    try:
        obj=json.loads(text,object_pairs_hook=unique)
        if not isinstance(obj,dict) or set(obj)!=set(body['queries']):return {}
        return {k:v for k,v in obj.items() if v in [*body['actions'],'none','review']}
    except ValueError:return {}

def metrics(rows):
    correct=sum(y==p and p.startswith('A') for y,p in rows)
    accepted=sum(p.startswith('A') for y,p in rows)
    positive=sum(y.startswith('A') for y,p in rows)
    return dict(n=len(rows),correct=correct,accepted=accepted,wrong=accepted-correct,
        positive=positive,invalid=sum(p=='invalid' for y,p in rows),
        precision=correct/accepted if accepted else None,recall=correct/positive if positive else None,
        coverage=accepted/len(rows),f1=2*correct/(accepted+positive) if accepted+positive else None)

def compare(name):
    base=ROOT/'M1_embedding'
    chosen=read(base/'selection.json')['chosen']
    truth={r['id']:r for r in read(base/'evaluation_rows.json')}
    result={}
    for k,r in truth.items():
        first,second=r['ranking'][:2]
        accepted=not r['blocked'] and first[0]>=chosen['threshold'] and first[0]-second[0]>=chosen['gap']
        result[k]=dict(expected=r['expected'],split=r['split'],M1_embedding=first[1] if accepted else 'abstain')
    for method in METHODS:
        for job,cid,body,prompt in jobs():
            folder=batch_path(method,name)/job
            if (folder/'prompt.txt').read_text()!=prompt:raise ValueError('Prompt drift')
            raw=(folder/'raw.txt').read_text()
            preds=decode(raw,body)
            if method=='M2_gemma':
                response=read(folder/'response.json')
                if not response.get('done') or response.get('done_reason')=='length':preds={}
            for j,q in enumerate(body['queries']):
                result[cid+'-'+str(j)][method]=preds.get(q,'invalid')
    stats={split:{m:metrics([(r['expected'],r[m]) for r in result.values()
                  if split=='all' or r['split']==split]) for m in ['M1_embedding',*METHODS]}
                  for split in ['dev','test','all']}
    out=batch_path('comparison',name)
    out.mkdir(parents=True,exist_ok=False)
    save(out/'rows.json',result)
    save(out/'summary.json',stats)
    print(stats['test'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['prepare','gemma','luna','compare'])
    p.add_argument('--batch',default='trial01')
    args=p.parse_args()
    if args.stage=='prepare':prepare()
    elif args.stage=='compare':compare(args.batch)
    else:dispatch(METHODS[args.stage=='luna'],args.batch)
