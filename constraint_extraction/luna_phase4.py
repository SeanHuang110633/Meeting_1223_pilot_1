import concurrent.futures as cf,subprocess,tempfile,hashlib,sys
from extract import *
B=D/'work/luna_phase4_v1'
cases=[f'P{i:02}' for i in range(1,16)]
def freeze():
    B.mkdir(parents=True,exist_ok=True)
    hashes={}
    for c in cases:
        folder=B/c;folder.mkdir(exist_ok=True)
        text=read(D.parent/'private_sources'/c/'description.txt')
        g=read(D/'work/phase4'/c/'gold.json')
        assert not validate(load(g),text)['warnings']
        for name,s in [('gold.json',g),('input.txt',prompt(text))]:
            f=folder/name
            if not f.exists():f.write_bytes(s.encode())
            assert read(f)==s
            hashes[c+'/'+name]=hashlib.sha256(s.encode()).hexdigest()
    for f in ['extract.py','validate_constraints.py','schema_build.py','constraint_schema.json','extract_prompt.txt','08_Phase4_Review.md']:
        hashes[f]=hashlib.sha256((D/f).read_bytes()).hexdigest()
    path=B/'manifest.json'
    m=dict(model='gpt-5.6-luna',effort='low',repeats=1,sha256=hashes)
    if not path.exists():dump(path,m)
    assert load(read(path))==m
def ask(c):
    p=B/c
    if (p/'raw.txt').exists():return
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'answer'
        log=p/('cli'+str(len(list(p.glob('cli*.log'))))+'.log')
        with log.open('xb') as out:
            r=subprocess.run(['codex','exec','--ephemeral','--ignore-user-config','--no-subagents','--skip-git-repo-check','-s','read-only','-C',d,'-m','gpt-5.6-luna','-c','model_reasoning_effort="low"','-c','features.shell_tool=false','-c','features.memories=false','-o',str(f),'-'],input=(p/'input.txt').read_bytes(),stdout=out,stderr=subprocess.STDOUT,timeout=360)
        if f.exists() and f.stat().st_size:
            (p/'raw.txt').write_bytes(f.read_bytes())
        logtext=read(log)
        if r.returncode or 'model: gpt-5.6-luna' not in logtext or '\nexec\n' in logtext or '\ntool ' in logtext or not (p/'raw.txt').exists():raise RuntimeError(c)
        print(c,flush=True)
if __name__=='__main__':
    freeze()
    if 'run' in sys.argv:
        with cf.ThreadPoolExecutor(3) as pool:list(pool.map(ask,cases))
