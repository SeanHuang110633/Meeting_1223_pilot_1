from stability import root,m
import csv,re,json
from collections import defaultdict,Counter
out=root/'votes';out.mkdir(exist_ok=True)
def canonical(c,k):
    t,args,n,g,s=k
    def label(a):
        if c=='P10':return a.split()[0]
        return {'retry image upload':'try again','start low inventory':'low inventory'}.get(a,a)
    g=re.sub(r'\b(the|if) +','',g.lower()).strip()
    if c=='P02' and g=='for resellers':g='true'
    if c=='P06' and 'successful' in g and 'unsuccessful' not in g:g='successful upload'
    if c=='P12':g=g.replace('is deemed ','').replace('report is ','report ')
    if c=='P13' and 'abort' in g:g='abort'
    if c=='P15' and g=='otherwise':g='stock is not rejected'
    return t,tuple(map(label,args)),n,g,s
def group(mode):
    groups=defaultdict(list)
    for p in sorted(root.glob('r?/P??')):
        w=m.load(m.read(p/'validation.json'))
        if not w['parsed'] or (mode=='pass' and not w['passed']):continue
        d=m.load(m.read(p/'raw.txt'))
        for k,ids in m.normalized(d).items():
            key=k if mode=='exact' else canonical(p.name,k)
            groups[p.name,key].append((p.parent.name,ids[0]))
    return groups
if __name__=='__main__':
    for mode in ['exact','semantic','pass']:
        rows=[(c,k,len(set(r for r,i in items)),items) for (c,k),items in sorted(group(mode).items())]
        (out/(mode+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2))
