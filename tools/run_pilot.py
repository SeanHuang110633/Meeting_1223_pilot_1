"""Sequential local-only runner. Default is a plan; execution requires explicit flags."""
import argparse
import csv
import datetime
import hashlib
import json
import time
import urllib.request
from pathlib import Path
from activity import evaluate, parse_response, render

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:11434/api'


def dump(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')


def neutral_ids(graph):
    if graph is None or not isinstance(graph,dict) or not isinstance(graph.get('nodes'),list) or not isinstance(graph.get('edges'),list):return graph
    from activity import validate
    if validate(graph):return graph  # Preserve malformed evidence exactly.
    ids={n['id']:'n'+str(i).zfill(2) for i,n in enumerate(graph['nodes'],1)}
    return {'nodes':[dict(n,id=ids[n['id']]) for n in graph['nodes']],
            'edges':[dict(e,source=ids[e['source']],target=ids[e['target']]) for e in graph['edges']]}


def api(path,data=None):
    req=urllib.request.Request(BASE+path,None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=600) as r:return json.load(r)


def generate(model,prompt,seed,folder):
    body={'model':model,'messages':[{'role':'user','content':prompt}], 'stream':False,'keep_alive':'5m',
          'options':{'temperature':0.2,'seed':seed,'num_ctx':8192,'num_predict':4096}}
    dump(folder/'request.json',body)
    started_at=datetime.datetime.now(datetime.timezone.utc).isoformat()
    started=time.monotonic()
    try:
        response=api('/chat',body)
    except Exception as exc:
        dump(folder/'transport_error.json',{'type':type(exc).__name__,'message':str(exc)})
        raise  # No silent retries or regeneration.
    dump(folder/'response.json',response)
    dump(folder/'timing.json',{'started_at':started_at,'finished_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_seconds':time.monotonic()-started})
    content=response.get('message',{}).get('content','')
    (folder/'raw_output.txt').write_text(content)
    if response.get('done_reason')=='length' or not response.get('done'):
        return None,{'format_status':'invalid','format_errors':['truncated_or_incomplete_output'],'requirements':[]}
    try:return parse_response(content),None
    except (ValueError,TypeError) as exc:return None,{'format_status':'invalid','format_errors':['json_parse: '+str(exc)],'requirements':[]}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--review-approved',action='store_true',help='Only after user approves Gold and protocol')
    parser.add_argument('--model',default='gemma3:4b')
    parser.add_argument('--batch',default=datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    args=parser.parse_args()
    planned=[{'case':cid,'starts':['gold','equivalent','defect']+['natural_'+str(i) for i in range(1,4)],'arms':['G1_keep','G2_generic','G3_evidence']} for cid in ['P01','P02','P03']]
    if not args.execute:
        print(json.dumps({'status':'plan_only','plan':planned,'starting_graphs':18,'generation_calls':9,'generic_repair_calls':18,'evidence_repair_calls_max':18,'gold_review_required':True},indent=2));return
    if not args.review_approved:parser.error('Approve Gold/protocol before using --execute --review-approved')
    batch=ROOT/'runs'/args.batch
    if batch.exists():raise SystemExit('Batch already exists; use a new batch ID to avoid overwriting evidence.')
    batch.mkdir(parents=True)
    tags=api('/tags')
    if not any(m.get('name')==args.model for m in tags.get('models',[])):
        raise SystemExit('The selected model must already be downloaded locally. No cloud tags are allowed.')
    dump(batch/'model_environment.json',{'version':api('/version'),'models':tags,'model':api('/show',{'model':args.model}),'plan':planned})
    tracked=list((ROOT/'prompts').glob('*.txt'))+list((ROOT/'cases').glob('*/*.json'))+list((ROOT/'tools').glob('*.py'))
    tracked+=list((ROOT/'private_sources').glob('*/description.txt'))
    dump(batch/'input_hashes.json',{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked})
    template=(ROOT/'prompts/generate.txt').read_text();repair=(ROOT/'prompts/repair.txt').read_text();fmt=(ROOT/'prompts/format.txt').read_text()
    summary=[]
    for case_index,cid in enumerate(['P01','P02','P03']):
        folder=ROOT/'cases'/cid;spec=json.loads((folder/'spec.json').read_text())
        description=(ROOT/'private_sources'/cid/'description.txt').read_text()
        common={'variables':spec['variables'],'description':description,'format':fmt}
        starts=[]
        for kind in ['gold','equivalent','defect']:
            graph=json.loads((folder/(kind+'.graph.json')).read_text());starts.append((kind,graph,None,0))
        for rep in range(1,4):
            name='natural_'+str(rep);seed=1000+case_index*100+rep
            graph,error=generate(args.model,template.format(**common),seed,batch/cid/name/'generation')
            starts.append((name,graph,error,seed))
        for name,graph,error,seed in starts:
            root=batch/cid/name
            graph=neutral_ids(graph)
            evaluation=error or evaluate(graph,spec)
            candidate=json.dumps(graph,ensure_ascii=False) if graph is not None else (root/'generation/raw_output.txt').read_text()
            for arm in ['G1_keep','G2_generic','G3_evidence']:
                output=root/arm
                evidence={'format_errors':evaluation.get('format_errors',[]),
                          'violations':[r for r in evaluation.get('requirements',[]) if r['status']=='violated']}
                trigger=bool(evidence['format_errors'] or evidence['violations'])
                if arm=='G1_keep' or (arm=='G3_evidence' and not trigger):
                    final=graph;scored=evaluation;issues=[];action='kept' if arm=='G1_keep' else 'deferred' if any(r['status']=='pending' for r in evaluation.get('requirements',[])) else 'no_trigger'
                else:
                    criteria=json.dumps({'aliases':spec['aliases'],'scenarios':spec['scenarios'],'rules':spec['rules']},ensure_ascii=False)
                    prompt=repair.format(**common,criteria=criteria,candidate=candidate,evidence=json.dumps(evidence) if arm=='G3_evidence' else 'No algorithmic evidence supplied. Inspect using the same reviewed criteria.')
                    result,err=generate(args.model,prompt,seed+5000,output)
                    if err is None and (not isinstance(result,dict) or not isinstance(result.get('issues'),list) or not isinstance(result.get('diagram'),dict)):
                        err={'format_status':'invalid','format_errors':['repair_response_schema'],'requirements':[]}
                    final=result.get('diagram') if isinstance(result,dict) else None
                    issues=result.get('issues',[]) if isinstance(result,dict) else []
                    scored=err or evaluate(final,spec);action='repair_attempt'
                if final is not None:dump(output/'diagram.json',final)
                dump(output/'evaluation.json',scored);dump(output/'decision.json',{'action':action,'reported_issues':issues,'trigger_evidence':evidence if arm=='G3_evidence' else None})
                if final is not None and scored['format_status']=='valid':render(final,output/'diagram.svg')
                counts={s:sum(r['status']==s for r in scored.get('requirements',[])) for s in ['supported_on_tested_paths','violated','pending']}
                summary.append({'case':cid,'start':name,'arm':arm,'format_status':scored['format_status'],'action':action,**counts,'human_verdict':'','human_new_errors':'','human_fixed_errors':'','human_notes':''})
                print(cid,name,arm,scored['format_status'],counts,flush=True)
    with (batch/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary[0]));writer.writeheader();writer.writerows(summary)
    print('Finished. Human review remains required:',batch)


if __name__=='__main__':main()
