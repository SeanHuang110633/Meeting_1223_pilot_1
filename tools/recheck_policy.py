"""Offline rescore. Reuse the archived Luna decisions without new generation."""
from collections import Counter
import json
from luna_match import read, root, out
from activity import evaluate

def main():
    previous = read(out/'comparison.json')
    policy = read(root/'tools/replay_policy.json')
    rows = {}
    totals = {}
    for key, row in previous['rows'].items():
        _, batch, cid, *_ = key.split('/')
        spec = read(root/'cases'/cid/'spec.json')
        spec['policy'] = policy[cid]
        graph = read((root/key).with_name('diagram.json'))
        new = evaluate(graph, spec, luna=previous['matches'][cid])
        rows[key] = new
        old = row['evaluation']
        assert new['format_status'] == old['format_status']
        for stage, ev in [('old',old),('new',new)]:
            c = totals.setdefault('/'.join((batch,cid,stage)),Counter())
            statuses = Counter(r['status'] for r in ev['requirements'])
            c.update(statuses)
            c['any_pending'] += bool(statuses['pending'])
            c['diagram_'+('invalid' if ev['format_errors'] else 'failed' if statuses['violated']
                          else 'pending' if statuses['pending'] else 'pass')] += 1
        assert [r['id'] for r in old['requirements']] == [r['id'] for r in new['requirements']]
    print(json.dumps(totals,indent=1))
    folder = root/'runs/semantic_policy_v2'
    folder.mkdir(exist_ok=True)
    with (folder/'comparison.json').open('x') as f:
        json.dump(dict(policy=policy, summary=totals, rows=rows),f,indent=2)

if __name__ == '__main__':
    main()
