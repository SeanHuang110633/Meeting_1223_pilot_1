import calibration2 as v, luna_phase4 as m
from validate_constraints import shape,schema
root=m.D/'work/stability_v2'
jobs=[f'r{r}/{c}' for r in range(1,4) for c in m.cases]
def check(raw,text):
    out=dict(parsed=False,structure=False,invalid=[],warnings=[])
    try:
        d=m.load(raw)
        out['parsed']=True
        shape(d,schema)
        for j,r in enumerate(d['constraints']+d['exceptions']):
            if any(q not in text for q in r['evidence']):out['invalid'].append(r.get('id',f'exception-{j}'))
        if out['invalid']:
            import copy
            probe=copy.deepcopy(d)
            for r in probe['constraints']+probe['exceptions']:r['evidence']=[text]
            m.validate(probe,text) # reference integrity only, never score probe
        out['structure']=True
        out.update(m.validate(d,text))
    except (ValueError,TypeError,KeyError) as e:out['error']=str(e)
    out['passed']='error' not in out
    return out
def source(c):return m.read(m.D.parent/'private_sources'/c/'description.txt')
def run(j):
    p=root/j
    m.ask(j)
    raw=m.read(p/'raw.txt')
    result=check(raw,source(p.name))
    result['sha256']=m.hashlib.sha256(raw.encode()).hexdigest()
    f=p/'validation.json'
    if not f.exists():m.dump(f,result)
    assert m.load(m.read(f))==result
if __name__=='__main__':
    v.prepare()
    assert not check('{','text')['parsed']
    assert not check('{}','text')['structure']
    assert check(m.read(v.folder/'P05/raw.txt'),source('P05'))['invalid']==['C14','C17']
    assert not check(m.read(root.parent/'luna_phase4_v3/P07/raw.txt'),source('P07'))['structure']
    for j in jobs:
        p=root/j;p.mkdir(parents=True,exist_ok=True)
        data=(v.folder/p.name/'input.txt').read_bytes()
        f=p/'input.txt'
        if not f.exists():f.write_bytes(data)
        assert f.read_bytes()==data
    m.B=root
    if 'run' in m.sys.argv:
        with m.cf.ThreadPoolExecutor(5) as pool:list(pool.map(run,jobs))
