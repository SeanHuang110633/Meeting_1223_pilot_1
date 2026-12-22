"""Offline audit of the public handoff and paired outcomes."""
import csv,json
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'results'
v=root/'validator_v2_pilot'
g=root/'g3_001'
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def key(r):return r['model'],r['case'],r['start']
def index(rows):
    out={key(r):r for r in rows}
    assert len(out)==len(rows)
    return out
if __name__=='__main__':
    pairs=index(read(g/'comparison.csv'))
    jobs=index(read(v/'rerun.csv'))
    decisions=index(read(v/'decisions.csv'))
    scores={(key(r),r['arm']):r['integrated'] for r in read(v/'scores.csv')}
    evidence=json.loads((v/'evidence.json').read_text())
    calls=read(g/'usage.csv')
    repairs=index([x for x in calls if x['stage']=='repair'])
    assert len(pairs)==33 and pairs.keys()==jobs.keys() and repairs.keys()=={k for k,r in pairs.items() if r['after']!='INCOMPLETE'}
    assert len(decisions)==144 and set(pairs)=={k for k,r in decisions.items() if r['decision']=='repair'}
    print(Counter(r['decision'] for r in decisions.values()))
    for k,r in pairs.items():
        p=g.joinpath('review',*k)
        assert json.loads((p/'evidence.json').read_text())==evidence[jobs[k]['evidence_key']]
        assert r['g1']==scores[k,'G1'] and r['before']==scores[k,'G3']
        assert r['reason']==jobs[k]['reason']
        if r['after']=='INCOMPLETE':
            assert not (p/'evaluation.json').exists() and k not in repairs
            continue
        ev=json.loads((p/'evaluation.json').read_text())
        assert (ev['state'],ev['layer'])==(r['after'],r['layer'])
    for m in sorted({k[0] for k in pairs}):
        rows=[r for k,r in pairs.items() if k[0]==m and r['after']!='INCOMPLETE']
        print(m,*[Counter(r[col] for r in rows) for col in ['g1','before','after','layer']])
    print(Counter((r['before'],r['after']) for r in pairs.values()))
    print(Counter((r['stage'],r['cached'],bool(r['response_sha256'])) for r in calls))
    print('confirmed tokens',*[sum(int(r[col]) for r in calls if r['cached']=='False' and r['response_sha256']) for col in ['prompt_eval_count','eval_count']])
    for subset in ('natural','control'):
        keys=[k for k in decisions if k[2].startswith('natural')==(subset=='natural')]
        def outcome(k):
            if k in pairs:return pairs[k]['after']
            return scores[k,'G3'] if decisions[k]['decision']=='reuse' else decisions[k]['state']
        for arm in ['G1','G2','G3','G4','updated']:
            print(subset,arm,Counter(outcome(k) if arm=='updated' else scores[k,arm] for k in keys))
            if arm!='G1':
                print('retained, gained',*[sum((outcome(k) if arm=='updated' else scores[k,arm])=='pass' and (scores[k,'G1']=='pass')==prior for k in keys) for prior in (True,False)])

def replay_public():
    """Recheck published topology without reconstructing private LLM mappings."""
    from integrated_validator import review_graph
    from activity_v2 import preflight
    import re
    def read_json(p):return json.loads(p.read_text())
    policies={**read_json(root.parent/'tools/replay_policy.json'),**read_json(root.parent/'validation_v1/policy.json')}
    calls=read(g/'usage.csv')
    assert all(re.fullmatch('[0-9a-f]{64}',r[f]) for r in calls for f in ('input_sha256','response_sha256'))
    assert len(index([r for r in calls if r['stage']=='match']))==17
    assert Counter(r['reason'] for r in pairs.values())=={'behavior':25,'structure':8}
    assert len(repairs)==33
    for k,r in pairs.items():
        p=g.joinpath('review',*k)
        graph=read_json(p/'diagram.json')
        ev=read_json(p/'evaluation.json')
        cid=k[1]
        home=root.parent if cid<'P04' else root.parent/'validation_v1'
        spec=dict(read_json(home/'cases'/cid/'spec.json'),policy=policies[cid])
        original=read_json(root/jobs[k]['source'])
        assert review_graph(original,spec)['layer']==r['reason'],k
        if r['layer'] in ('structure','data'):
            result=preflight(graph)
            assert result['layer']==r['layer'] and result['evidence']==ev['evidence'],k
        elif r['layer']=='behavior':
            result=review_graph(graph,spec)
            assert result['blocked']==ev['blocked'] and bool(result['blocked']),k
        elif k==('qwen3','P07','natural_2'):
            assert [n['label'] for n in graph['nodes']].count('Create P.R.')==2
            assert all(any(e['source']==a and e['target']==b for e in graph['edges'])
                       for a,b in [('low_inventory','create_pr_1'),('create_pr_1','create_pr_2'),('create_pr_2','submit_po')])
        elif k==('deepseek','P01','natural_1'):
            for events,state in [(['accuracy'],'failed'),(['formal','accuracy'],'pass')]:
                s=dict(spec,policy=dict(spec['policy'],ordered_actions={'Review Purchase Invoice':events}))
                assert review_graph(graph,s)['state']==state
        else:raise ValueError(k)
    print('33 published records checked')

if __name__=='__main__':replay_public()

def review_table(pairs, scores_path):
    paths={(key(r),r['arm']):root/r['path'] for r in read(scores_path)}
    rows=[]
    for k,r in sorted(pairs.items()):
        folder=g.joinpath('review',*k)
        graph=json.loads((folder/'diagram.json').read_text())
        ev=json.loads((folder/'evaluation.json').read_text())
        layer=ev['layer']
        verdict='invalid' if layer in ('data','structure') else 'failed'
        if layer=='data':
            assert graph is None
            why='公開圖為 null，無可讀圖'+('，輸出截斷' if repairs[k]['done_reason']=='length' else '')
        elif layer=='structure':
            why='、'.join(f'{n} ({t}) {i} 入 {o} 出' for n,t,i,o in ev['evidence'])
        elif layer=='behavior':
            sid=next(iter(ev['blocked']))
            b=ev['blocked'][sid][0]
            why=f"{sid} 情境的 {b['node']} 等待 {', '.join(b['missing'])}"
        elif layer=='requirements':
            verdict='pass'
            why='沿用 P01 合併審查裁決，已在付款前新增 merge，三種金額均通過'
        else:
            assert layer=='unresolved' and k==('qwen3','P07','natural_2')
            why='create_pr_1 → create_pr_2 連續請購兩次，違反 P07-R1'
        def identical(arm):
            f=paths[k,arm]
            if graph is None or not f.is_file():return 'n/a'
            other=json.loads(f.read_text())
            return 'n/a' if other is None else 'yes' if graph==other else 'no'
        rows.append(dict(model=k[0],case=k[1],start=k[2],G1=r['g1'],old_G3=r['before'],
                         updated_G3=r['after'],layer=layer,review=verdict,same_G1=identical('G1'),
                         same_old_G3=identical('G3'),reason=why))
    return rows

if __name__=='__main__':
    import sys
    rows=review_table(pairs,v/'scores.csv')
    print('review',Counter(r['review'] for r in rows),'same G1',Counter(r['same_G1'] for r in rows))
    if '--export' in sys.argv:
        with (g/'local_review.csv').open('x',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    else:
        assert rows==read(g/'local_review.csv')
