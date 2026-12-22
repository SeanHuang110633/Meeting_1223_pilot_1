from inspect_repairs import *
def traces(c,g):
    i=int(c[1:]);spec=read(home(i)/'cases'/c/'spec.json')
    opts=spec['scenarios']
    labels={n['id']:[n['label']] for n in g['nodes'] if n['type']=='action'}
    data={}
    for z in opts:
        sim=act.explore(g,z,labels)
        paths=sim['complete_paths']
        data[z['id']]=dict(paths=paths,deadlocks=sim['deadlocks'],unresolved=sim['unknown'],enabled=sim['enabled_action_sets'])
    return data
if __name__=='__main__':
    results={}
    for k in read(F/'manifest.json'):
        g,e=newgraph(*k.split('/'))
        if not e:
            sim=traces(k[:3],g)
            results[k]=sim
            for s,x in sim.items():
                if x['unresolved'] or x['deadlocks'] or not x['paths']:print(k,s,x['unresolved'])
    write(F/'scenarios.json',results)
