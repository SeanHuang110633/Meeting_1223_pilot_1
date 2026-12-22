from review_stability import *
import re,csv,statistics
from collections import Counter
def compute():
    links={k:x for k,*x in (line.split() for line in m.read(m.D/'stability_links.txt').splitlines())}
    results={}; sessions=set()
    for j,x in links.items():
        p=root/j
        log=m.read(p/'cli0.log')
        assert 'model: gpt-5.6-luna' in log and 'reasoning effort: low' in log and not re.search('^(exec$|tool )',log,re.M)
        sessions.add(re.search('^session id: (.*)',log,re.M)[1])
        assert (p/'input.txt').read_bytes()==(v.folder/p.name/'input.txt').read_bytes()
        g,d,w,s=data(j)
        pairs=[(a[0],b[0]) for a,b in s['matched']]
        for link in x:
            i,k=map(int,link.split(':'))
            a,b=g['constraints'][i-1],d['constraints'][k-1]
            assert all(a.get(z)==b.get(z) for z in ('template','n')) and (a['scope']=='case')==(b['scope']=='case'),(j,link)
            pairs.append((a['id'],b['id']))
        assert len(set(a for a,b in pairs))==len(set(b for a,b in pairs))==len(pairs),(j,pairs)
        gold=len(m.normalized(g));pred=len(m.normalized(d))
        bad=[r.get('id',f'exception-{i}') for i,r in enumerate(d['constraints']+d.get('exceptions',[])) if any(q not in source(p.name) for q in r['evidence'])]
        hits=[a for a,b in pairs if b not in bad]
        results[j]=dict(gold=gold,pred=pred,strict=s['tp'],aligned=len(pairs),verified=len(hits),passed=w['passed'],structure=w['structure'],parsed=w['parsed'],F1=2*len(pairs)/(gold+pred),matches=pairs,bad=bad,hits=hits)
    assert len(sessions)==len(links)
    print(len(links),'checked')
    return results
if __name__=='__main__':compute()
def summary(R):
    assert set(R)==set(jobs)
    (root/'matches.json').write_text(m.json.dumps(R,indent=2))
    for j,row in sorted(R.items()):
        if not row['passed']:print(j,data(j)[2]['error'],row['bad'])
    with (root/'cases.csv').open('w') as f:
        wr=csv.writer(f);wr.writerow('case f1_1 f1_2 f1_3 mean range pass stable gold'.split())
        tally=Counter()
        for c in m.cases:
            rows=[R[f'r{r}/{c}'] for r in [1,2,3]]
            fs=[a['F1'] for a in rows]
            hits=Counter(i for a in rows for i,k in a['matches'])
            g=rows[0]['gold']
            tally.update(hits.values());tally[0]+=g-len(hits)
            line=[c,*[round(x*100,1) for x in [*fs,statistics.mean(fs),max(fs)-min(fs)]],sum(a['passed'] for a in rows),sum(v==3 for v in hits.values()),g]
            wr.writerow(line);print(*line)
    print('hits',tally)
    with (root/'metrics.csv').open('w') as f:
        wr=csv.writer(f);wr.writerow('run gold pred strict aligned verified parsed structure passed precision recall F1 strictF1 quoteF1 wholeF1'.split())
        for r in ['r1','r2','r3','']:
            rows=[a for j,a in R.items() if j.startswith(r)]
            values=[sum(a[k] for a in rows) for k in 'gold pred strict aligned verified parsed structure passed'.split()]
            g,p,s,a,v=values[:5]
            full=sum(x['aligned'] for x in rows if x['passed'])
            line=[r or 'micro',*values,*[round(100*z,1) for z in [a/p,a/g,2*a/(g+p),2*s/(g+p),2*v/(g+p),2*full/(g+p)]]]
            wr.writerow(line);print(*line)
if __name__=='__main__' and len(m.sys.argv)>1:summary(compute())
