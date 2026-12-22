"""Render anonymous diagrams, then join independent judgments with private records."""
import argparse,random,secrets,csv,math
from pathlib import Path
from formal_runner import ARMS,save,load,digest
from formal_metrics import summarize
from activity import portable_svg

def read(p):return load(p.read_text())
def neutral(g):
    ids={n['id']:str(i) for i,n in enumerate(g['nodes'])}
    return dict(nodes=[dict(id=ids[n['id']],label=n['label'],type=n['type']) for n in g['nodes']],
                edges=[dict(source=ids[e['source']],target=ids[e['target']],guard=e.get('guard','')) for e in g['edges']])

def export(dest,folders):
    public=dest/'blind'
    public.mkdir(parents=True,exist_ok=False)
    entries=[]
    key={}
    costs=[]
    views={}
    if len(set(f.resolve() for f in folders))!=len(folders):raise ValueError('duplicate run')
    for folder in folders:
        spec=read(folder/'spec.json')
        meta=read(folder/'settings.json')
        if meta['spec_hash']!=digest(spec):raise ValueError('spec changed')
        uid=secrets.token_hex(8)
        for c in read(folder/'costs.json'):
            costs.append(dict(c,id=uid+'/'+c['id']))
        for arm in ARMS:
            r=read(folder/(arm+'.json'))
            rec=dict(run=uid,arm=arm,model=meta['model'],source=meta['source'],sent=r['sent'],status=r['status'])
            entries.append(rec)
            if r['evaluation'] is None:continue
            ev=r['evaluation']
            rec['decision']=ev['state']
            if ev['layer']=='data':
                rec['unreadable']=True
                continue
            g=neutral(r['graph'])
            h=digest([spec['text'],spec['variables'],g])
            if h not in views:
                name=secrets.token_hex(8)
                views[h]=name
                key[name]=dict(text=spec['text'],variables=spec['variables'],graph=g)
            rec['blind']=views[h]
    first={r['run']:r.get('blind') for r in entries if r['arm']=='G1'}
    pairs=set()
    for r in entries:
        a,b=first[r['run']],r.get('blind')
        if a and b and a!=b:pairs.add(tuple(sorted([a,b])))
    save(dest/'private.json',dict(entries=entries,costs=costs,pairs=sorted(pairs)))
    with (dest/'pairs.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['left','right','equivalent','minutes'])
        for a,b in sorted(pairs):w.writerow([a,b,'',''])
    names=list(key)
    random.SystemRandom().shuffle(names)
    with (public/'ratings.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['id','verdict','minutes','notes'])
        for name in names:
            item=key[name]
            portable_svg(item['graph'],public/(name+'.svg'))
            save(public/(name+'.json'),item)
            w.writerow([name,'','',''])

def report(dest,ratings,extra=()):
    private=read(dest/'private.json')
    entries=private['entries']
    costs=private['costs']+list(extra)
    grades={}
    with ratings.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            name=row['id']
            if name in grades or row['verdict'] not in ('pass','failed','invalid','pending'):raise ValueError(name)
            minutes=float(row['minutes'])
            if not math.isfinite(minutes) or minutes<0:raise ValueError('minutes')
            costs.append(dict(id='blind/'+name,stage='review',minutes=minutes))
            grades[name]=row['verdict']
    if grades.keys()!={r['blind'] for r in entries if 'blind' in r}:raise ValueError('worksheet mismatch')
    def grade(r):return 'invalid' if r.get('unreadable') else grades[r['blind']]
    starts={r['run']:r for r in entries if r['arm']=='G1'}
    equivalence={}
    with (dest/'pairs.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            pair=(row['left'],row['right'])
            if pair in equivalence or list(pair) not in private['pairs']:raise ValueError('pair mismatch')
            value=row['equivalent'] or 'pending'
            if value not in ('yes','no','pending'):raise ValueError('equivalence')
            equivalence[pair]=value
            minutes=float(row['minutes'] or 0)
            if not math.isfinite(minutes) or minutes<0:raise ValueError('minutes')
            costs.append(dict(id='pair/'+'/'.join(pair),stage='review',minutes=minutes))
    if len(equivalence)!=len(private['pairs']):raise ValueError('missing pair')
    groups={}
    for r in entries:
        group=groups.setdefault((r['model'],r['source'],r['arm']),dict(rows=[],incomplete=0,critique_errors=0))
        if r['status']=='incomplete':
            group['incomplete']+=1
            continue
        group['critique_errors']+=r['status']=='critique_error'
        first=starts[r['run']]
        before,after=grade(first),grade(r)
        changed=first.get('blind')!=r.get('blind')
        eq='no'
        if changed and before==after=='pass':
            eq=equivalence[tuple(sorted([first['blind'],r['blind']]))]
        group['rows'].append(dict(id=r['run'],before=before,after=after,sent=r['sent'],
            decision=first['decision'],changed=changed,
            equivalent=eq=='yes',equivalence_pending=eq=='pending'))
    output=[]
    for (model,source,arm),group in groups.items():
        rows=group.pop('rows')
        stats=summarize(rows)
        stats['counts']['changed']=sum(r['changed'] for r in rows)
        stats['counts']['equivalence_pending']=sum(r['equivalence_pending'] for r in rows)
        output.append(dict(model=model,source=source,arm=arm,**group,**stats))
    return dict(groups=output,costs=summarize([],costs)['costs'],
                unknown_usage=sum(bool(c.get('unknown_usage')) for c in costs),
                arm_costs={a:summarize([],[c for c in costs if c.get('arm')==a])['costs'] for a in ARMS})

if __name__=='__main__':
    p=argparse.ArgumentParser()
    cmd=p.add_subparsers(dest='cmd',required=True)
    exp=cmd.add_parser('export')
    exp.add_argument('dest',type=Path)
    exp.add_argument('folders',nargs='+',type=Path)
    rep=cmd.add_parser('report')
    rep.add_argument('dest',type=Path)
    rep.add_argument('ratings',type=Path)
    rep.add_argument('--costs',type=Path)
    a=p.parse_args()
    if a.cmd=='export':export(a.dest,a.folders)
    else:save(a.dest/'report.json',report(a.dest,a.ratings,read(a.costs) if a.costs else []))
