"""Offline analysis of a completed batch. Run with the existing matcher environment."""
import csv, json, hashlib, sys, os, html, statistics
from pathlib import Path
from collections import Counter
from bmatch_adapter import compare
from functools import lru_cache

os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
legacy = Path(__file__).resolve().parent/'legacy_matcher'
sys.path.insert(0,str(legacy))
import bpmn_matcher
bpmn_matcher.Embedder = lru_cache(maxsize=1)(bpmn_matcher.Embedder)
batch = Path(sys.argv[1])
def read(f):
    return json.loads(f.read_text())
def save(name, rows):
    with (batch/name).open('w',encoding='utf-8-sig',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
for path,digest in read(batch/'input_hashes.json').items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,path
calls=[]
for req in sorted(batch.glob('P*/*/*/request.json')):
    cid,start,stage=req.relative_to(batch).parts[:3]
    messages=read(req)['messages']
    assert len(messages)==1 and messages[0]['role']=='user'
    if stage=='generation':
        expected=Path('prompts/generate.txt').read_text().format(
          variables=read(Path('cases')/cid/'spec.json')['variables'],
          description=(Path('private_sources')/cid/'description.txt').read_text(),
          format=Path('prompts/format.txt').read_text())
        assert messages[0]['content']==expected
    res=read(req.parent/'response.json')
    calls.append(dict(case=cid,start=start,stage=stage,seed=read(req).get('options',{}).get('seed'),
        input_tokens=res.get('prompt_eval_count'),output_tokens=res.get('eval_count'),
        seconds=read(req.parent/'timing.json')['elapsed_seconds'] if (req.parent/'timing.json').exists() else None,reason=res.get('done_reason'),
        original_prompt_verified='yes' if stage=='generation' else 'repair',request=str(req.relative_to(batch))))
assert sum(x['stage']=='generation' for x in calls)==9
save('calls.csv',calls)
rows=list(csv.DictReader((batch/'summary.csv').open()))
assert len(rows)==54
page=['<!doctype html><meta charset="utf-8"><title>Pilot 1</title><style>body{font:16px system-ui;margin:3%}section{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}article{background:#f5f5f5;padding:1em;overflow-wrap:anywhere}img{width:100%;max-height:720px}</style><h1>活動圖修正前後對照</h1><p>G1 原圖　G2 一般修正　G3 證據觸發修正。分數為節點與連線 F1。點選狀態查看逐條證據。</p>']
for i,r in enumerate(rows):
    cid,start,arm=[r[k] for k in ('case','start','arm')]
    d=batch/cid/start/arm
    ev=read(d/'evaluation.json')
    r['errors']=' | '.join(ev.get('format_errors',[]))
    r['node_f1']=r['edge_f1']=''
    if r['format_status']=='valid':
        match=compare(read(Path('cases')/cid/'gold.graph.json'),read(d/'diagram.json'),legacy)
        (d/'match.json').write_text(json.dumps(match,indent=2))
        for k in ('node_f1','edge_f1'):r[k]=round(match[k],5)
    if i%3==0:page.append(f'<h2>{cid} · {start}</h2><section>')
    prefix=str(d.relative_to(batch))
    page.append(f'<article><b>{arm}</b> · <a href="{prefix}/evaluation.json">{r["format_status"]}</a><p>{r["action"]}　{r["node_f1"]}　{r["edge_f1"]}</p>')
    if (d/'diagram.svg').exists():page.append(f'<a href="{prefix}/diagram.svg"><img src="{prefix}/diagram.svg"></a>')
    else:
        raw=d/'raw_output.txt'
        if not raw.exists():raw=d.parent/'generation/raw_output.txt'
        page.append(html.escape(r['errors'])+f' <a href="{raw.relative_to(batch)}">原始輸出</a>')
        if (d/'diagram.json').exists():
            graph=read(d/'diagram.json')
            try:
                names={n['id']:n['label'] or n['type'] for n in graph['nodes']}
                lines=[f"{names.get(e['source'],e['source'])} → {names.get(e['target'],e['target'])}  {e.get('guard','')}" for e in graph['edges']]
                page.append('<p>原始連線</p>'+'<br>'.join(map(html.escape,lines)))
            except (KeyError,TypeError):pass
    page.append('</article>')
    if i%3==2:page.append('</section>')
save('metrics.csv',rows)
(batch/'comparison.html').write_text(''.join(page))
for stage in sorted(set(x['stage'] for x in calls)):
    subset=[x for x in calls if x['stage']==stage]
    if subset[0]["seconds"] is None: print(stage,len(subset));continue
    print(stage,len(subset),round(sum(x['seconds'] for x in subset),1),sum(x['input_tokens'] for x in subset),sum(x['output_tokens'] for x in subset))
for key in ['natural','gold','equivalent','defect']:
    for arm in ['G1_keep','G2_generic','G3_evidence']:
        group=[r for r in rows if r['start'].startswith(key) and r['arm']==arm]
        valid=[r for r in group if r['format_status']=='valid']
        print(key,arm,len(valid),Counter('viol' if int(r['violated']) else 'pending' if int(r['pending']) else 'pass' for r in valid),*[round(statistics.mean(r[k] for r in valid),3) if valid else '-' for k in ('node_f1','edge_f1')])
