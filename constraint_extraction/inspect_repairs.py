from repair_abd import *
from repair_compare import check_issues
def newgraph(c,n,a):
    f=F/c/n/a/'raw.txt'
    if not f.exists():return None,['pending']
    try:
        d=act.parse_response(m.read(f))
        if not isinstance(d.get('issues'),list):raise ValueError('issues not list')
        g=d['diagram']
        return g,act.validate(g)
    except Exception as err:return None,[str(err)]
def show(g):
    ids={v['id']:str(i) for i,v in enumerate(g['nodes'])}
    print(' '.join(str(i)+(v['label'] if v['type'] in ('action','decision') else v['type']) for i,v in enumerate(g['nodes'])))
    print(' '.join(ids[e['source']]+('['+e['guard']+']' if e['guard'] else '')+'>'+ids[e['target']] for e in g['edges']))
if __name__=='__main__':
    for k in read(F/'manifest.json'):
        c,n,a=k.split('/')
        if len(sys.argv)>1 and c not in sys.argv[1:]:continue
        g,e=newgraph(c,n,a)
        if e==['pending']:continue
        print(k,e)
        if g and not e:show(g)
