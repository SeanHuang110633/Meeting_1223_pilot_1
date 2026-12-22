from stability import *
from inspect4 import short
def data(j):
    p=root/j
    g=m.load(m.read(v.folder/p.name/'gold.json'))
    val=m.load(m.read(p/'validation.json'))
    raw=m.read(p/'raw.txt')
    assert val['sha256']==m.hashlib.sha256(raw.encode()).hexdigest()
    d=m.load(raw) if val['parsed'] else dict(activities=[],constraints=[])
    strict=m.compare(g,d)
    return g,d,val,strict
if __name__=='__main__':
    for j in jobs:
        if not (root/j/'validation.json').exists() or j.split('/')[0]!=m.sys.argv[1] or int(j[-2:]) not in map(int,m.sys.argv[2:]):continue
        g,d,w,s=data(j)
        print(j,w.get('error',''))
        short(g);short(d)
        print('strict Gold',*[a[0][1:] for a,b in s['matched']])
