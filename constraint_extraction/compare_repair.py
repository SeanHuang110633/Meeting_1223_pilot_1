from inspect_repairs import *
from collections import defaultdict
arms=['G1','G2','G3','G4','G3-A','G3-B','G3-D']
def archived(c,n,a):
    i=int(c[1:])
    if i<=3:
        p=origin(c,n).parent/('G2_generic' if a=='G2' else 'G3_evidence')
        if a=='G4':p=D/'runs/repair_compare_v1'/c/n/a
        if a=='G3' and i==3 and n.startswith('natural'):p=D/'runs/repair_redundancy_v1'/c/n/a
        decision=read(p/'decision.json')
        call=decision.get('trigger',decision.get('action')=='repair_attempt')
        failed=i==3 and ((a=='G2' and (n.startswith('natural') or n=='equivalent')) or (a=='G4' and n in ('defect','natural_2')))
        src='early recheck'
    else:
        p=batch(i)/c/n/a
        path=batch(i)/('ai_review/detail.csv' if i<=8 else 'human_detail.csv')
        with path.open(encoding='utf-8-sig') as f:
            row,=[r for r in csv.DictReader(f) if (r['case'],r['start'],r['arm'])==(c,n,a)]
        failed=row['review' if i<=8 else 'state']!='pass'
        call=read(p/'decision.json')['trigger']
        src=str(path.relative_to(D))
    return read(p/'diagram.json'),call,failed,src
def table(rows):
    out=[]
    for a in arms:
        for part in ['all','natural','control','P04-P15']:
            data=[r for r in rows if r['arm']==a and (part=='all' or part==r['type'] or (part=='P04-P15' and r['case']>'P03'))]
            count=lambda k:sum(r[k] for r in data)
            out.append(dict(arm=a,subset=part,N=len(data),correct=count('after'),original_errors=len(data)-count('before'),fixed=count('fixed'),regression=count('lost'),original_correct=count('before'),preserved=count('preserved'),unnecessary=count('unnecessary'),correct_edited=count('edited'),calls=count('call'),critique=len(data) if a=='G4' else 0,invalid=count('invalid')))
    return out
def savecsv(name,rows):
    with (F/name).open('w',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
def compare(old=False):
    jobs=read(F/'manifest.json')
    ratings={} if old else read(F/'judgments.json')
    rows=[]
    for c in m.cases:
        for n in starts:
            b=read(origin(c,n)/'diagram.json')
            wasbad,source=ref(c,n)
            for a in arms[:4] if old else arms:
                g,call,failed,src=b,False,wasbad,source
                if a in arms[1:4]:g,call,failed,src=archived(c,n,a)
                k='/'.join([c,n,a[-1]])
                if a.startswith('G3-') and k in jobs:
                    g,err=newgraph(c,n,a[-1])
                    call=True
                    assert err or ratings[k]['status'] in ('pass','fail')
                    failed=bool(err) or ratings[k]['status']=='fail'
                    src='repair review' if not err else str(err)
                invalid=bool(act.validate(g))
                if invalid:assert failed,(c,n,a)
                if not call:assert wasbad==failed and g==b,(c,n,a)
                rows.append(dict(case=c,start=n,arm=a,type='natural' if n.startswith('natural') else 'control',before=not wasbad,after=not failed,call=call,changed=g!=b,invalid=invalid,fixed=wasbad and not failed,lost=not wasbad and failed,preserved=not wasbad and not failed,unnecessary=not wasbad and call,edited=not wasbad and g!=b,source=src))
    metrics=table(rows)
    for row in metrics:
        if row['subset']=='all':print(*row.values())
    if not old:
        assert len(rows)==630
        savecsv('seven_groups.csv',rows);savecsv('summary.csv',metrics)
if __name__=='__main__':compare('old' in sys.argv)
