from inspect4 import *
import csv
from collections import Counter
# Post-hoc review, 1-based Gold:prediction rows beyond exact matches
extra=['5:4','1:1 6:2','','1:1','','','3:3 5:4 6:5','','1:1 3:2 8:5 9:6','1:1 3:2 4:3 7:4 8:5','6:3','5:2 6:3 1:4','1:1','','14:10']
def score():
    freeze()
    rows=[];counts=Counter(); audit={}
    for c,links in zip(cases,extra):
        g,d=get(c)
        v=validate(d,read(D.parent/'private_sources'/c/'description.txt'))
        s=compare(g,d)
        pairs=[(a[0],b[0]) for a,b in s['matched']]
        for link in links.split():
            i,j=map(int,link.split(':'))
            a,b=g['constraints'][i-1],d['constraints'][j-1]
            assert all(a.get(k)==b.get(k) for k in ['template','scope','n'])
            pairs.append((a['id'],b['id']))
        left={i for i,j in pairs};right={j for i,j in pairs}
        assert len(left)==len(right)==len(pairs)
        missed=[r for r in g['constraints'] if r['id'] not in left]
        unmatched=[ids for ids in normalized(d).values() if not right.intersection(ids)]
        counts.update(r['template'] for r in missed)
        audit[c]=dict(strict=s,aligned=pairs,missing=missed,unmatched=unmatched,warnings=v['warnings'],raw_sha256=hashlib.sha256((B/c/'raw.txt').read_bytes()).hexdigest())
        rows.append([c,len(normalized(g)),len(normalized(d)),s['tp'],len(pairs)])
    rows.append(['micro',*map(sum,zip(*(r[1:] for r in rows)))])
    with (B/'scores.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case gold unique strict aligned strict_F1 aligned_P aligned_R aligned_F1'.split())
        for c,g,p,s,t in rows:
            r=[c,g,p,s,t,*[f'{x:.1%}' for x in (2*s/(g+p),t/p if p else float("nan"),t/g,2*t/(g+p))]]
            if not p:r[6]="N/A"
            w.writerow(r);print('|'+ '|'.join(map(str,r))+'|')
    (B/'audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False))
    print(counts)
if __name__=='__main__':score()
