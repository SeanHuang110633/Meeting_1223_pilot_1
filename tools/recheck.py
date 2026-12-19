"""Rescore saved diagrams without generation or changes to earlier batches."""
import json
import sys
from pathlib import Path
from collections import Counter
from activity import evaluate, repair_evidence

root = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads(path.read_text())

def status(ev):
    if ev['format_status'] != 'valid':
        return 'invalid'
    statuses = {r['status'] for r in ev['requirements']}
    return next((s for s in ['violated','pending'] if s in statuses),'supported')

if __name__ == '__main__':
    results = {}
    for batch in sys.argv[1:]:
        for file in sorted(Path(batch).glob('P*/*/G*/evaluation.json')):
            case = file.parts[-4]
            path = file.with_name('diagram.json')
            old = read(file)
            new = evaluate(read(path), read(root/'cases'/case/'spec.json'), embedding=True) if path.exists() and 'repair_response_schema' not in old.get('format_errors',[]) else old
            results[str(file)] = dict(previous=status(old),current=status(new),
                                      evidence=repair_evidence(new),evaluation=new)
    if not results:
        raise SystemExit('Supply a completed batch directory.')
    print(json.dumps(results,ensure_ascii=False,indent=2))
