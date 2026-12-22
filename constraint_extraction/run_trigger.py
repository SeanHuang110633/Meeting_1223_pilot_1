from trigger import *
from rule_checks import test, examine

def run(dest=dest, rules=rules, arms='ABC'):
    dest.mkdir(exist_ok=True)
    details={};results=[];bank={}
    for c in m.cases:
        bank[c]=rules(c)
        for n in starts:
            err,sims,scenarios=replay(c,n)
            for arm,L in bank[c].items():
                tests=[]
                for i,rule in enumerate(L,1):
                    for z in scenarios:
                        extra={}
                        status,witness=examine(rule,sims[z['id']],z,details=extra)
                        tests.append(dict(id=f'{c}-{arm}{i:02}',scenario=z['id'],status=status,witness=witness,rule=rule,**extra))
                evidence=act.repair_evidence(dict(format_errors=err,requirements=tests))
                bad=sorted(set(a['id'] for a in evidence['violations']))
                key='/'.join([c,n,arm])
                if key in details: raise ValueError(key)
                details[key]=dict(evidence=evidence,checks=tests,skip_reason="format" if err else "no_rules" if not L else None)
                fail,src=ref(c,n)
                trigger=bool(err or bad)
                pending=not L or any(x['status']=='pending' for x in tests)
                results.append(dict(case=c,start=n,arm=arm,ref=src,failed=fail,trigger=trigger,pending=pending,format=bool(err),outcome=('T' if fail==trigger else 'F')+('P' if trigger else 'N'),bad=' '.join(bad)))
    if len(results)!=len(details) or len(details)!=len(starts)*sum(map(len,bank.values())): raise ValueError("batch mismatch")
    write(dest/'rules.json',bank);write(dest/'checks.json',details)
    with open(dest/'results.csv','w',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,results[0].keys());w.writeheader();w.writerows(results)
    for arm in arms:
        r=[x for x in results if x['arm']==arm]
        print(arm,sum(len(g[arm]) for g in bank.values()),sum(x['pending'] for x in r))
        for group in (r,[x for x in r if not x['start'].startswith('natural')],[x for x in r if x['start'].startswith('natural')],[x for x in r if not x['format']]):
            print(Counter(x['outcome'] for x in group))
        for x in r:
            if x['start']!='equivalent' and not x['format'] and (x['trigger'] or x['failed']):print(x['case'],x['start'],x['outcome'],x['bad'])
if __name__=='__main__':run()
