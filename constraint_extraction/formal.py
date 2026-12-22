"""Offline entry. No historical case bank, model calls or reference diagrams."""
import hashlib
import json
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from extract import formal_validate, key, load, D
from constraint_rules import compile_rule

sys.path.insert(0,str(D.parent/'tools'))
import activity_v2 as v2
from rule_checks import examine


def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def clean(label):
    return ' '.join(unicodedata.normalize('NFC',label).casefold().split())


def project(graph, spec, names):
    # Use unique transport labels so V1's punctuation-stripping normalize cannot merge guards.
    table=defaultdict(set)
    aliases={i:[] for i in names}
    for i,label in names.items():
        for value in [label,*spec.get('aliases',{}).get(i,[])]:
            table[clean(value)].add((i,))
    for label,events in spec.get('ordered_actions',{}).items():
        if not events or not set(events)<=names.keys():raise ValueError('invalid ordered actions')
        table[clean(label)].add(tuple(events))
    for label in spec.get('context_only',[]):table[clean(label)].add(())
    policy=dict(ordered_actions={}, context_only=[],cycle_start=spec.get('cycle_start',{}))
    if 'decision_action' in spec:
        implicit=spec['decision_action']
        if not {implicit['action'],implicit['after']}<=names.keys():raise ValueError('invalid decision')
        policy['decision_action']=implicit
    nodes={n['id']:n for n in graph['nodes']}
    incoming,outgoing=defaultdict(list),defaultdict(list)
    for e in graph['edges']:
        outgoing[e['source']].append(e)
        incoming[e['target']].append(e)
    pairs=defaultdict(set)
    for first,last,event in spec.get('pairs',[]):
        if event not in names:raise ValueError('invalid pair')
        pairs[clean(first)].add((clean(last),event))
    matches={}
    for k,node in nodes.items():
        if node['type']!='action':continue
        label=clean(node['label'])
        choices=table[label].copy()
        if label in pairs:
            choices.clear()
            if len(outgoing[k])==1:
                edge=outgoing[k][0]
                other=nodes[edge['target']]
                last=clean(other['label'])
                if other['type']=='action' and len(incoming[other['id']])==1 and not edge['guard'].strip():
                    if any(last==end and table[last]=={(event,)} for end,event in pairs[label]):
                        choices.add(())
        events=next(iter(choices)) if len(choices)==1 else None
        matches[k]=dict(label=node['label'],events=events)
        code='node'+str(len(matches))
        node['label']=code
        if events is None:continue
        if not events:policy['context_only'].append(code)
        elif len(events)==1:aliases[events[0]].append(code)
        else:policy['ordered_actions'][code]=list(events)
    return aliases,policy,matches


def check(rule,sim,z,extra):
    # Unknown actions can fill a gap, but cannot erase confirmed occurrences.
    if sim['unmapped_actions'] and rule[3]=='case' and rule[2]=='true' and rule[0] in ('Absence','AtMostOne','ExactCount'):
        cap={'Absence':0,'AtMostOne':1}.get(rule[0],rule[-1])
        for path in sim['complete_paths']:
            count=path.count(rule[1][0])
            if count>cap:
                extra.update(actual=count,limit=cap)
                return 'violated',path
    return examine(rule,sim,z,details=extra,formal=True)


def evaluate(spec,graph,graph_id,*,matcher=None):
    from semantic_assist import assist
    return assist(spec,graph,graph_id,_evaluate(spec,graph,graph_id),matcher,_evaluate)


def _evaluate(spec,graph,graph_id):
    doc=spec['document']
    audit=formal_validate(doc,spec['text'])
    if spec.get('approved') is not True or not spec.get('version') or not spec.get('reviewer'):
        raise ValueError('review required')
    if audit['warnings'] and not spec.get('review_notes'):raise ValueError(audit['warnings'])
    names={a['id']:a['label'] for a in doc['activities']}
    ids={k:k for k in names}
    scenarios=sorted(spec['scenarios'],key=lambda z:z['id'])
    if not scenarios or len({z['id'] for z in scenarios})!=len(scenarios):raise ValueError('scenarios')
    rules={}
    for c in sorted(doc['constraints'],key=lambda x:x['id']):
        cid=c['id']
        if not spec['parents'][cid]:raise ValueError('missing parent')
        rules[cid]=compile_rule(key(c,ids),ids)
    base=dict(inputs=scenarios,graph_id=graph_id,version=spec['version'],spec_hash=digest(spec),source=audit,
              parents=spec['parents'],rules=rules,checks=[],evidence=[],trigger=False)
    try:
        if isinstance(graph,str):graph=load(graph)
        initial=v2.preflight(graph)
    except (ValueError,TypeError) as error:
        initial=dict(state='invalid',layer='data',evidence=[str(error)])
    if initial['state']!='ready':
        base.update(initial)
        base['trigger']=initial['layer']=='structure'
        return base
    g=initial['graph']
    if any(w.startswith(('guard_missing:', 'unreachable:')) for w in initial['warnings']):
        return dict(base,state='pending',layer='scope',warnings=initial['warnings'])
    if any(c['template']=='PerCycle' and c['scope'] not in ('case','cycle:'+c['args'][0])
           for c in doc['constraints']):
        return dict(base,state='pending',layer='scope',reason='nested rounds')
    aliases,policy,matches=project(g,spec,names)
    base.update(matches=matches,warnings=initial['warnings'],simulations={})
    if not set(policy['cycle_start'].values())<=names.keys():raise ValueError('unknown cycle anchor')
    pending=bool(doc['exceptions']) or not rules
    for z in scenarios:
        sid=z['id']
        if set(z.get('sequences',{})) & set(z.get('values',{})):raise ValueError('duplicate variable')
        sim=v2.explore(g,z,aliases,policy=policy,formal=True)
        base['simulations'][sid]=sim
        pending |= bool(sim['unknown'] or sim['unmapped_actions'])
        if sim['unmapped_actions'] and policy['cycle_start'] and z.get('sequences'):
            sim['unknown'].append('ambiguous_cycle_mapping')
        elif sim['deadlocks']:
            base['evidence'].append(dict(reason='blocked',scenario=sid,observed_inputs=z,blocked=sim['blocked'],witness=sim['deadlocks'][0]))
        for cid,rule in rules.items():
            extra={}
            status,witness=check(rule,sim,z,extra)
            if rule[0]=='ConcurrentEnable' and rule[3]!='case':status='unsupported'
            pending |= status in ('pending','unsupported')
            row=dict(id=cid+'/'+sid,parent=cid,scenario=sid,status=status,witness=witness,**extra)
            base['checks'].append(row)
            if status=='violated':
                base['evidence'].append(dict(row,expected=rule,observed_inputs=z,
                    activities={i:names[i] for i in set(rule[1]).union(witness or []) if i in names},
                    enabled=sim['enabled_action_sets'] if rule[0]=='ConcurrentEnable' else None))
    fired=bool(base['evidence'])
    covered={r['parent'] for r in base['checks'] if r['status'] in ('supported','violated')}
    pending |= covered!=rules.keys()
    base.update(trigger=fired,state='failed' if fired else 'pending' if pending else 'pass',
                layer=('behavior' if any(e.get('reason')=='blocked' for e in base['evidence']) else
                       'requirements' if fired else 'unresolved' if pending else 'tested'))
    return base


def request(arm,text,variables,*,criteria=None,graph=None,result=None,critique=None):
    """Return a single fresh request, or None to retain the original."""
    if arm not in ('G1','G2','G3','G4','critic'):raise ValueError(arm)
    def encode(x):return json.dumps(x,ensure_ascii=False,sort_keys=True)
    path=D.parent/'prompts'
    fields=dict(description=text,variables=encode(variables),format=(path/'format.txt').read_text())
    template='generate'
    if arm!='G1':
        if not isinstance(criteria,list) or not all(isinstance(x,str) for x in criteria):raise ValueError('business text only')
        if result['layer']=='data':return None
        structural=result['layer']=='structure'
        if arm=='G3' and not result['trigger']:return None
        if arm=='G4' and not structural and not critique:return None
        template='critique' if arm=='critic' else 'repair'
        evidence=result['evidence'] if arm=='G3' or structural else critique if arm=='G4' else []
        fields.update(criteria=encode(criteria),candidate=encode(graph),evidence=encode(evidence))
    raw=(path/(template+'.txt')).read_text().replace(' AND TEST SCENARIOS','')
    return [dict(role='user',content=raw.format(**fields))]


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('spec',type=Path)
    parser.add_argument('graph',type=Path)
    from semantic_assist import ollama,replay
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--ollama')
    mode.add_argument('--replay',type=Path)
    parser.add_argument('--prepare-match',type=Path)
    args=parser.parse_args()
    matcher=ollama(args.ollama) if args.ollama else replay(args.replay) if args.replay else None
    result=evaluate(load(args.spec.read_text()),args.graph.read_text(),args.graph.stem,matcher=matcher)
    if args.prepare_match and 'semantic_match' in result:
        args.prepare_match.mkdir(parents=True,exist_ok=False)
        (args.prepare_match/'prompt.txt').write_text(result['semantic_match']['prompt'])
    print(json.dumps(result,ensure_ascii=False,indent=2))
