"""Conservative proof for binary, cycle-stable boolean decisions."""
from collections import defaultdict

def detect(graph, aliases, policy, simulations, guard_value, normalize):
    incoming, outgoing = defaultdict(list), defaultdict(list)
    nodes = {n['id']:n for n in graph['nodes']}
    for edge in graph['edges']:
        incoming[edge['target']].append(edge)
        outgoing[edge['source']].append(edge)
    by_label = {normalize(v):k for k,vs in aliases.items() for v in vs}
    for key, unchanged in policy['stable_across'].items():
        def split(nid):
            edges = outgoing[nid]
            if len(edges)!=2:
                return {}
            result = {}
            for flag in (False, True):
                try:
                    selected = [e for e in edges if guard_value(e['guard'],{key:flag})]
                except (ValueError, SyntaxError, TypeError):
                    return {}
                if len(selected)!=1:
                    return {}
                result[flag]=selected[0]
            return result if result[True]!=result[False] else {}

        for second in nodes:
            scenarios = [s for s,v in simulations.items() if second in v['repeated_decisions']]
            if not scenarios or not split(second):
                continue
            # A single incoming chain excludes alternate entries and parallel writes.
            chain=[second]
            while len(incoming[chain[-1]])==1:
                edge=incoming[chain[-1]][0]
                prev=edge['source']
                if prev in chain:
                    break
                chain.append(prev)
                node=nodes[prev]
                if node['type']=='decision':
                    for flag,branch in split(prev).items():
                        if branch==edge:
                            yield dict(id='redundant_decision:'+second,status='violated',
                                node_ids=[prev,second],scenarios=scenarios,
                                witness=dict(path=chain[::-1],variable=key,value=flag,
                                             unreachable_guard=split(second)[not flag]['guard']),
                                claim=f'{prev} fixes {key} to {flag}. No intervening action updates it. The second decision {second} is redundant and its opposite branch is unreachable.')
                    break
                if node['type']=='merge':
                    continue
                if node['type']!='action' or by_label.get(normalize(node['label'])) not in unchanged:
                    break
