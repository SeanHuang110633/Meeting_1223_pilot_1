"""Check preparation artifacts and controlled probes without calling an LLM."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from activity import evaluate

ROOT=Path(__file__).resolve().parents[1]
summary={'scope':'Deterministic preparation checks only, not pilot evidence','cases':[],'model_test':'see setup_check/summary.json'}
checks=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=ROOT,capture_output=True,text=True)
summary['unit_checks_passed']=checks.returncode==0
summary['unit_check_output']=checks.stdout+checks.stderr
for cid in ['P01','P02','P03']:
    folder=ROOT/'cases'/cid
    spec=json.loads((folder/'spec.json').read_text())
    source=(ROOT/'private_sources'/cid/'description.txt').read_text()
    human=json.loads((folder/'human_gold.json').read_text())
    probes={}
    for name in ['gold','equivalent','defect']:
        result=evaluate(json.loads((folder/(name+'.graph.json')).read_text()),spec)
        probes[name]={'format':result['format_status'],'supported':sum(r['status']=='supported_on_tested_paths' for r in result['requirements']),
                       'violated':sum(r['status']=='violated' for r in result['requirements']),'pending':sum(r['status']=='pending' for r in result['requirements']),
                       'svg_available':(folder/(name+'.svg')).exists()}
    summary['cases'].append({'id':cid,'review_status':spec['review_status'],'business_requirements':len(human['criteria']),
       'scenario_test_items':len(spec['rules']),'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'probes':probes})
summary['renderer_available']=bool(shutil.which('dot'))
summary['renderings_complete']=all(v['svg_available'] for c in summary['cases'] for v in c['probes'].values())
(ROOT/'docs/preflight.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='unit_check_output'},ensure_ascii=False,indent=2))
if not summary['unit_checks_passed']:raise SystemExit(1)
