from run_pilot import *
import shutil
parser=argparse.ArgumentParser()
parser.add_argument('--batch',required=True)
args=parser.parse_args()
if not args.batch.isidentifier():
    parser.error('Choose a fresh batch name using letters, digits and underscores.')
b=ROOT/'runs'/args.batch
temp=b/'exchange'
if b.exists() and (not temp.is_dir() or (temp/'done').exists()):
    raise SystemExit('Existing or finished batch is protected.')
temp.mkdir(parents=True,exist_ok=True)
model='gpt-5.6-luna'
meta=dict(model=model,reasoning_effort='low',fork_turns='none',seed=None,temperature=None)
dump(b/'model_environment.json',meta)
tracked=list((ROOT/'prompts').glob('*.txt'))+list((ROOT/'cases').glob('*/*.json'))+list((ROOT/'tools').glob('*.py'))+list((ROOT/'private_sources').glob('*/description.txt'))
hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
if (b/'input_hashes.json').exists(): assert json.loads((b/'input_hashes.json').read_text())==hashes
else:dump(b/'input_hashes.json',hashes)
def call(i,prompt,folder):
    path=temp/str(i)
    if path.exists():assert path.read_text()==prompt
    else:path.write_text(prompt)
    dump(folder/'request.json',dict(**meta,messages=[dict(role='user',content=prompt)],job=i))
    out=path.with_suffix('.out')
    if not out.exists():return None,None
    content=out.read_text()
    (folder/'raw_output.txt').write_text(content)
    dump(folder/'response.json',dict(message=dict(content=content),job=i))
    try:return parse_response(content),None
    except (ValueError,TypeError) as ex:return None,dict(format_status='invalid',format_errors=[str(ex)],requirements=[])
template=(ROOT/'prompts/generate.txt').read_text();repair=(ROOT/'prompts/repair.txt').read_text();fmt=(ROOT/'prompts/format.txt').read_text()
summary=[]
for idx,cid in enumerate(['P01','P02','P03']):
    folder=ROOT/'cases'/cid;spec=json.loads((folder/'spec.json').read_text())
    common=dict(variables=spec['variables'],description=(ROOT/'private_sources'/cid/'description.txt').read_text(),format=fmt)
    for j,name in enumerate(['gold','equivalent','defect','natural_1','natural_2','natural_3']):
        root=b/cid/name
        if j<3:graph=json.loads((folder/(name+'.graph.json')).read_text());error=None
        else:
            graph,error=call(idx*3+j-2,template.format(**common),root/'generation')
            if graph is None and error is None:continue
        graph=neutral_ids(graph)
        evaluation=error or evaluate(graph,spec,embedding=True)
        candidate=json.dumps(graph,ensure_ascii=False) if graph is not None else (root/'generation/raw_output.txt').read_text()
        for arm in ['G1_keep','G2_generic','G3_evidence']:
            output=root/arm
            evidence=repair_evidence(evaluation)
            trigger=bool(evidence['format_errors'] or evidence['violations'])
            if arm=='G1_keep' or (arm=='G3_evidence' and not trigger):
                final=graph;scored=evaluation;issues=[];action='kept' if arm=='G1_keep' else 'deferred' if any(r['status']=='pending' for r in evaluation.get('requirements',[])) else 'no_trigger'
            else:
                criteria=json.dumps({'aliases':spec['aliases'],'scenarios':spec['scenarios'],'rules':spec['rules']},ensure_ascii=False)
                prompt=repair.format(**common,criteria=criteria,candidate=candidate,evidence=json.dumps(evidence) if arm=='G3_evidence' else 'No algorithmic evidence supplied. Inspect using the same reviewed criteria.')
                result,err=call(10+idx*12+j*2+int(arm=='G3_evidence'),prompt,output)
                if result is None and err is None:continue
                if err is None and (not isinstance(result,dict) or not isinstance(result.get('issues'),list) or not isinstance(result.get('diagram'),dict)):
                    err={'format_status':'invalid','format_errors':['repair_response_schema'],'requirements':[]}
                final=result.get('diagram') if isinstance(result,dict) else None
                issues=result.get('issues',[]) if isinstance(result,dict) else []
                scored=err or evaluate(final,spec,embedding=True);action='repair_attempt'
            if final is not None:dump(output/'diagram.json',final)
            dump(output/'evaluation.json',scored);dump(output/'decision.json',{'action':action,'reported_issues':issues,'trigger_evidence':evidence if arm=='G3_evidence' else None})
            if final is not None and scored['format_status']=='valid':render(final,output/'diagram.svg')
            counts={s:sum(r['status']==s for r in scored.get('requirements',[])) for s in ['supported_on_tested_paths','violated','pending']}
            summary.append({'case':cid,'start':name,'arm':arm,'format_status':scored['format_status'],'action':action,**counts,'human_verdict':'','human_new_errors':'','human_fixed_errors':'','human_notes':''})

print(len(summary),sorted(int(x.name) for x in temp.iterdir() if x.name.isdigit() and not x.with_suffix('.out').exists()))
if len(summary)==54:
    with (b/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary[0]));writer.writeheader();writer.writerows(summary)
    (temp/'done').touch()
