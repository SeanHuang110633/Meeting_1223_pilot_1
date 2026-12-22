"""Offline V2 adapter. Only the reviewed P04 sequence receives a compound mapping."""
import copy
from activity import normalize
from activity_v2 import evaluate
from match_compat_v2 import mapping

def review_graph(graph, spec, matches=None, raw=None):
    if raw is not None:
        if matches is not None:
            raise ValueError('use raw or cache')
        keys=list(spec['aliases'])
        known={normalize(v) for vs in spec['aliases'].values() for v in vs}
        labels=sorted({n['label'] for n in graph['nodes'] if n['type']=='action' and normalize(n['label']) not in known})
        body=dict(actions={f'A{i}':spec['aliases'][k][0] for i,k in enumerate(keys)},
                  queries={f'Q{i}':v for i,v in enumerate(labels)})
        lookup=mapping(keys,body,raw)
        matches={n['id']:dict(lookup[n['label']],label=n['label']) for n in graph['nodes']
                 if n['type']=='action' and n['label'] in lookup}
    if spec['id']!='P04' or not graph:
        return evaluate(graph,spec,matches)
    nodes={n['id']:n for n in graph['nodes']}
    labels={k:normalize(n['label']) for k,n in nodes.items() if n['type']=='action'}
    pairs=[]
    for a,label in labels.items():
        if label!='scheduleinterview':continue
        edges=[e for e in graph['edges'] if e['source']==a]
        if len(edges)!=1 or edges[0].get('guard','').strip():continue
        b=edges[0]['target']
        if labels.get(b)=='conductinterview' and sum(e['target']==b for e in graph['edges'])==1:
            pairs.append((a,b))
    paired={k for pair in pairs for k in pair}
    # Project the pair onto one event; retain every node and edge in token simulation.
    g=copy.deepcopy(graph)
    s=copy.deepcopy(spec)
    policy=s.setdefault('policy',{})
    context=policy.setdefault('context_only',[])
    keep=dict(matches or {})
    for n in g['nodes']:
        k=n['id']
        label=labels.get(k)
        if k in paired or label in ('scheduleandconductinterview','sendnegativeemail','invitecandidate'):
            keep.pop(k,None)
            if any(k==b for a,b in pairs) or label=='scheduleandconductinterview':
                n['label']=s['aliases']['interview'][0]
            else:
                n['label']='__p04_context_'+k
                context.append(n['label'])
        elif label in ('scheduleinterview','conductinterview'):
            keep.pop(k,None)
    result=evaluate(g,s,keep)
    result['pairs']=pairs
    if any(l in ('scheduleinterview','conductinterview') and k not in paired for k,l in labels.items()) and result['state']=='pass':
        result.update(state='pending',layer='incomplete_pair')
    return result
