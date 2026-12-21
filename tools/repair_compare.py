"""Offline staged jobs. Give each isolated worker only its numbered input."""
from pathlib import Path
import json
from activity import evaluate, repair_evidence, validate, render, parse_response
from luna_match import read,root,out

batch=root/'runs/repair_compare_v1'
exchange=batch/'exchange'
source=root/'runs/pilot_20261217_luna'

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_text()!=data:
            raise ValueError(f'Frozen file changed: {path}')
    else:
        with path.open('x') as f:f.write(data)

def dump(path,obj):
    save(path,json.dumps(obj,ensure_ascii=False,indent=2))

def ask(idx,prompt,folder,job_dir):
    job=job_dir/str(idx)
    save(job,prompt)
    dump(folder/'request.json',dict(job=idx,model='gpt-5.6-luna',effort='low',fork_turns='none',
        input_chars=len(prompt),prompt=prompt))
    answer=job.with_suffix('.out')
    if not answer.exists():
        print('ready',idx)
        return None
    raw=answer.read_text()
    save(folder/'raw_output.txt',raw)
    dump(folder/'usage.json',dict(input_chars=len(prompt),output_chars=len(raw),tokens=None))
    return parse_response(raw)

def check_issues(obj,graph):
    ids={n['id'] for n in graph['nodes']}
    issues=obj['issues']
    if not isinstance(issues,list):raise ValueError('invalid issues')
    for item in issues:
        if not isinstance(item['claim'],str) or not item['claim'].strip() or not isinstance(item['node_ids'],list) or not set(item['node_ids'])<=ids:
            raise ValueError('invalid critique')
    return issues

def run(*, redundancy=False):
    target=root/"runs/repair_redundancy_v1" if redundancy else batch
    job_dir=target/"exchange" if redundancy else exchange
    matches=read(out/'comparison.json')['matches']
    policy=read(root/'tools/replay_policy.json')
    if redundancy:
        policy["P03"]["stable_across"]={"approved":["pay"]}
        dump(target/"policy.json",policy["P03"])
    summary=[]
    for i,file in enumerate(sorted(source.glob('P0*/*/G1_keep/diagram.json'))):
        cid,name=file.parts[-4:-2]
        graph=read(file)
        spec=read(root/'cases'/cid/'spec.json')
        spec['policy']=policy[cid]
        common=dict(variables=spec['variables'],description=(root/'private_sources'/cid/'description.txt').read_text(),
            format=(root/'prompts/format.txt').read_text(),candidate=json.dumps(graph,ensure_ascii=False),
            criteria=json.dumps({k:spec[k] for k in ['aliases','scenarios','rules']},ensure_ascii=False))
        for arm in (['G3'] if redundancy else ['G3','G4']):
            folder=target/cid/name/arm
            if arm=='G3':
                if cid!='P03' or not name.startswith('natural_'):continue
                evidence=repair_evidence(evaluate(graph,spec,luna=matches[cid]))
                trigger=bool(evidence['format_errors'] or evidence['violations'])
                job=int(name[-1])
            else:
                errors=validate(graph)
                prompt=(root/'prompts/critique.txt').read_text().format(**common)
                response=ask(101+i,prompt,folder/'critique',job_dir)
                if response is None:continue
                issues=check_issues(response,graph)
                evidence=dict(format_errors=errors,critique=issues)
                trigger=bool(errors or issues)
                job=201+i
            dump(folder/'decision.json',dict(trigger=trigger,evidence=evidence))
            final=graph
            if trigger:
                prompt=(root/'prompts/repair.txt').read_text().format(**common,evidence=json.dumps(evidence))
                response=ask(job,prompt,folder/'repair',job_dir)
                if response is None:continue
                if not isinstance(response.get('issues'),list):raise ValueError('invalid repair')
                final=response['diagram']
            ev=evaluate(final,spec,luna=matches[cid])
            dump(folder/'diagram.json',final)
            dump(folder/'evaluation.json',ev)
            if not ev['format_errors'] and not (folder/'diagram.svg').exists():
                render(final,folder/'diagram.svg')
            summary.append(dict(case=cid,start=name,arm=arm,calls=int(arm=='G4')+int(trigger),
                errors=ev['format_errors'],violations=len(ev.get('decision_violations',[]))+sum(r['status']=='violated' for r in ev['requirements']),
                pending=sum(r['status']=='pending' for r in ev['requirements'])))
    for arm,n in [('G3',3),('G4',18)]:
        group=[r for r in summary if r['arm']==arm]
        if len(group)==n:dump(target/(arm+'.json'),group)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--redundancy',action='store_true')
    run(**vars(parser.parse_args()))
