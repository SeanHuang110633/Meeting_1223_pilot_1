import experiment as e
import re,sys
name=sys.argv[1]
out=e.batch_path('comparison',name)
rows=e.read(out/'rows.json')
for m in e.METHODS:
    frames=0
    for job,cid,body,prompt in e.jobs():
        folder=e.batch_path(m,name)/job
        raw=(folder/'raw.txt').read_text()
        match=re.fullmatch(r'\s*```(?:json)?\s*(.*?)\s*```\s*',raw,re.S)
        if match:
            frames+=1
            pred=e.decode(match[1],body)
            for j,q in enumerate(body['queries']):
                rows[cid+'-'+str(j)][m]=pred.get(q,'invalid')
    print(m,frames)
print(sum(e.read(p)['seconds'] for p in e.batch_path('M2_gemma',name).glob('*/timing.json')))
metrics={}
for split in ['test','all']:
    metrics[split]={}
    for m in ['M1_embedding',*e.METHODS]:
        group=[(r['expected'],r[m]) for r in rows.values() if split=='all' or r['split']==split]
        metrics[split][m]=e.metrics(group)
        print(split,m,metrics[split][m])
for k,r in rows.items():
    if any(r[m].startswith('A') and r[m]!=r['expected'] for m in e.METHODS) or r['split']=='test' and r['M1_embedding'].startswith('A') and r['M1_embedding']!=r['expected']:
        cid,j=k.split('-')
        print(k,e.read(e.ROOT/'shared/data.json')['cases'][cid]['queries'][int(j)],*r.values())
e.save(out/'diagnostic.json',dict(metrics=metrics,rows=rows))
