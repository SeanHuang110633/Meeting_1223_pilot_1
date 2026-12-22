from luna_phase4 import *
def get(c):
    p=B/c
    return load(read(p/'gold.json')),load(read(p/'raw.txt'))
def short(d):
    ids={a['id']:chr(97+i) for i,a in enumerate(d['activities'])}
    print(' '.join(ids[a['id']]+'='+a['label'] for a in d['activities']))
    names=dict(Precedence='P',AtLeastOne='A',Init='I',End='E',Absence='N',Response='F',ConcurrentEnable='C',Synchronization='S')
    print(' '.join(str(i+1)+names.get(r['template'],r['template'])+''.join(ids.get(k,'?') for k in r['args'])+('('+r['condition']+')' if r['condition']!='true' else '')+(':'+r['scope'] if r['scope']!='case' else '') for i,r in enumerate(d['constraints'])))
if __name__=='__main__':
 for c in cases:
    if len(sys.argv)>1 and c not in sys.argv[1:]:continue
    if not (B/c/'raw.txt').exists():continue
    print(c)
    try:
        g,d=get(c)
        short(g);short(d)
        print(validate(d,read(D.parent/'private_sources'/c/'description.txt'))['warnings'])
    except Exception as err:print(str(err)[:140],read(B/c/'raw.txt')[:80])
