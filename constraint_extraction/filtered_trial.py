from trigger import *
from credibility import folder,screen
from run_trigger import run
from summarize_trigger import summary
def trial():
    folder.mkdir(exist_ok=True)
    audit=screen()
    write(folder/'screen.json',audit)
    ids={};skipped={}
    def groups(c):
        orig=rules(c)
        active={a:[] for a in 'ABD'}
        for arm in active:
            src='B' if arm=='D' else arm
            for i,k in enumerate(orig[src],1):
                key=f'{c}-{src}{i:02}'
                if c=='P05' and 'receive' in k[1]:
                    skipped[key]='P05_context';continue
                if arm=='D' and not audit[key]['keep']:
                    skipped[key]=sorted({f for flags in audit[key]['reports'].values() for f in flags})
                    continue
                active[arm].append(k)
                ids[f'{c}-{arm}{len(active[arm]):02}']=key
        return active
    run(folder,groups,'ABD')
    summary(folder,'ABD')
    write(folder/'provenance.json',dict(source=ids,excluded=skipped))
    def rows(p):
        with (p/'results.csv').open(encoding='utf-8-sig') as f:return {(r['case'],r['start'],r['arm']):r for r in csv.DictReader(f)}
    base,now=rows(dest),rows(folder)
    diff=[]
    for c in m.cases:
        for n in starts:
            for a in 'AB':
                if c!='P05':assert base[c,n,a]['outcome']==now[c,n,a]['outcome']
            b,d=[now[c,n,a] for a in 'BD']
            assert d['trigger']=='False' or b['trigger']=='True'
            if b['outcome']!=d['outcome']:diff.append([c,n,b['outcome'],d['outcome'],b['bad']])
    with (folder/'changes.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['case','start','B','D','prior_evidence']);w.writerows(diff)
    print(skipped)
if __name__=='__main__':trial()
