from trigger import *
from credibility import folder
from stability import source
from run_trigger import run
from summarize_trigger import summary
import hashlib
F=folder.parent/'repair_abd'
def policy(c):
    groups=read(folder/'rules.json')[c]
    for arm,L in groups.items():
        groups[arm]=[x for x in L if not (
            (c=='P07' and x[0]=='Precedence' and x[1]==['notify','ship'] and x[3]=='case') or
            (c=='P15' and x[1]==['h'] and x[2]=='true' and x[0] in ('End','AtLeastOne')))]
    return groups
def origin(c,n):
    i=int(c[1:])
    return batch(i)/c/n/('G1_keep' if i<=3 else 'G1')
def prepare():
    F.mkdir(exist_ok=True)
    if not (F/'manifest.json').exists():
        run(F,policy,'ABD');summary(F,'ABD')
    bank=read(F/'rules.json');details=read(F/'checks.json')
    template=m.read(D/'prompts/repair.txt').replace('reviewed criteria','candidate constraints').replace('REVIEWED CRITERIA AND TEST SCENARIOS','CANDIDATE CONSTRAINTS (verify against the description; each row is template, arguments, guard, scope; true means unconditional) AND SCENARIOS')
    jobs={}
    for c in m.cases:
        spec=read(home(int(c[1:]))/'cases'/c/'spec.json')
        for n in starts:
            g=read(origin(c,n)/'diagram.json')
            for a in 'ABD':
                key='/'.join([c,n,a])
                ev=details[key]['evidence']
                if not (ev['format_errors'] or ev['violations']):continue
                for x in ev['violations']:x.pop('id')
                prompt=template.format(variables=spec['variables'],description=source(c),criteria=json.dumps(dict(scenarios=spec['scenarios'],constraints=bank[c][a])),candidate=json.dumps(g),evidence=json.dumps(ev),format=m.read(D/'prompts/format.txt'))
                p=F/key;p.mkdir(exist_ok=True,parents=True)
                f=p/'input.txt'
                if not f.exists():f.write_bytes(prompt.encode())
                assert m.read(f)==prompt
                jobs[key]=hashlib.sha256(prompt.encode()).hexdigest()
    if not (F/'manifest.json').exists():write(F/'manifest.json',jobs)
    assert read(F/'manifest.json')==jobs
    print(Counter(k[-1] for k in jobs))
    return jobs
if __name__=='__main__':
    jobs=prepare()
    if 'run' in sys.argv:
        m.B=F
        with m.cf.ThreadPoolExecutor(6) as pool:list(pool.map(m.ask,jobs))
