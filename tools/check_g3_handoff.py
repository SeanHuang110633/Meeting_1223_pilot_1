"""Read-only G3-001 preflight. Run from either the analysis or the remote checkout."""
import csv, json, hashlib
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'results/validator_v2_pilot'
def digest(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def main():
    for rel,h in json.loads((ROOT/'coordination/tasks/G3-001/inputs.json').read_text()).items():
        if digest(ROOT/rel)!=h:raise ValueError(rel)
    with (D/'rerun.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    changes=json.loads((D/'evidence.json').read_text())
    old=json.loads((D/'old_decisions.json').read_text())
    if len(rows)!=33 or len(changes)!=33 or {r['evidence_key'] for r in rows}!=set(changes):raise ValueError('IDs')
    if Counter(r['model'] for r in rows)!=dict(qwen3=9,deepseek=9,gemma3=15):raise ValueError('models')
    if Counter(r['reason'] for r in rows)!=dict(behavior=25,structure=8):raise ValueError('reasons')
    for r in rows:
        k=r['evidence_key']
        path=r['source']
        if r['arm']!='G3' or r['case']=='P04' or k!=path.replace('G1/diagram.json','G3/decision.json'):raise ValueError(k)
        e=changes[k]
        if e['original']!=old[k]['evidence'] or e['updated']==e['original']:raise ValueError(k)
        g=ROOT/'results'/path
        if not g.exists():g=ROOT/'runs/multimodel_c2ffac7'/path
        if not json.loads(g.read_text(encoding='utf-8')):raise ValueError(path)
    print('G3-001 OK: 33 unique G3 repairs, 25 behavior + 8 structure, zero P04')
if __name__=='__main__':main()
