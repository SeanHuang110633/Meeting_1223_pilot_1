"""G3-001 allowlisted evidence substitution; one response per request."""
import json
import sys
from pathlib import Path
from remote import pilot as p, replay_json
from remote.replay import rows, require, digest
from remote.multimodel_runner import MODELS
from integrated_validator import review_graph
D = Path('results/validator_v2_pilot')
OUT = Path('runs/g3_001')
RECORDS = rows(D/'rerun.csv')
EVIDENCE = p.read(D/'evidence.json')
SPECS = p.check()


def snapshot():
    return {f.as_posix():p.sha(f) for d in Path('runs').glob('remote_*')
            for f in d.rglob('*') if f.is_file()}


def prepare():
    require(len(RECORDS)==33,'allowlist')
    for r in RECORDS:
        path = Path('runs')/r['source'].replace('/review/','/')
        graph = p.read(path)
        require(graph==p.read(Path('results')/r['source']),'G1 mismatch')
        folder = path.parent.parent/'G3'
        old = p.read(folder/'repair/request.json')
        decision = p.read(folder/'decision.json')
        evidence = EVIDENCE[r['evidence_key']]
        require(decision['evidence']==evidence['original'],'old evidence')
        candidate = p.neutral_ids(graph)
        ctx = dict(p.generation(r['case'],SPECS[r['case']]),
            criteria=json.dumps({k:SPECS[r['case']][k] for k in ['aliases','scenarios','rules']},ensure_ascii=False),
            candidate=json.dumps(candidate,ensure_ascii=False))
        original = p.prompt('repair').format(**ctx,evidence=json.dumps(evidence['original']))
        require(original==old['prompt'],'non-evidence prompt difference')
        text = p.prompt('repair').format(**ctx,evidence=json.dumps(evidence['updated']))
        base = Path('runs')/path.parts[1]
        engine = p.read(base/'engine.json')
        req = p.read(base/'exchange'/(old['job']+'.request.json'))
        require(req==dict(model=engine['model'],stream=False,think=False,
            options=dict(p.OPTIONS,seed=int(old['job'][:7],16)),
            messages=[dict(role='user',content=original)]),'original request')
        require(engine['digest']==MODELS[engine['model']],'digest')
        yield r,engine,old['job'],text,folder


def call(folder,stage,job,text,engine):
    target=folder/stage
    req=dict(model=engine['model'],stream=False,think=False,
             options=dict(p.OPTIONS,seed=int(job[:7],16)),messages=[dict(role='user',content=text)])
    p.dump(target/'request.json',req)
    response=target/'response.json'
    if not response.exists():
        require(not (target/'attempt.json').exists(),'attempt without response; manual resolution required')
        cached = None
        for f in Path('runs').glob('remote_*/exchange/*.request.json'):
            record=f.with_name(f.name.replace('.request.json','.json'))
            if record.exists() and p.read(f)==req:
                candidate=p.read(record)
                if candidate.get('done') and candidate.get('model')==engine['model']:
                    cached=(candidate,f)
                    break
        if cached:
            result,f=cached
            p.dump(target/'cache.json',dict(source=f.as_posix(),sha256=p.sha(f)))
        else:
            p.dump(target/'attempt.json',dict(job=job,input_sha256=digest(text)))
            result=p.api('chat',req)
        p.dump(response,result)
    result=p.read(response)
    require(result.get('done') and result['model']==engine['model'],'incomplete response')
    raw=result['message']['content']
    p.save(target/'raw.txt',raw)
    return raw


def run():
    require(sys.flags.utf8_mode,'utf8')
    prepared=list(prepare())
    before=snapshot()
    OUT.mkdir(exist_ok=True)
    if (OUT/'before.json').exists():require(p.read(OUT/'before.json')==before,'source changed')
    else:p.dump(OUT/'before.json',before)
    local={m['name']:m for m in p.api('tags')['models']}
    for r,e,job,text,old in prepared:
        require(local[e['model']]['digest']==e['digest'],'local model')
    for r,engine,job,text,old in prepared:
        folder=OUT/r['model']/r['case']/r['start']
        p.dump(folder/'evidence.json',EVIDENCE[r['evidence_key']])
        raw=call(folder,'repair',job,text,engine)
        try:
            obj=replay_json.parse(raw)
            graph=obj.get('diagram') if isinstance(obj,dict) and isinstance(obj.get('issues'),list) else None
        except ValueError:graph=None
        p.dump(folder/'diagram.json',graph)
        score=review_graph(graph,SPECS[r['case']])
        # Scope/data failures cannot be settled by matching.
        if graph and score['layer'] not in ('data','structure','scope'):
            keys,body=p.inputs(r['case'],SPECS[r['case']],[folder/'diagram.json'])
            if body['queries']:
                matching=(p.ROOT/'calibration/shared/prompt.txt').read_text()+json.dumps(body,indent=2)
                matchjob=digest(f"{r['case']}/{r['start']}/G3/match")[:16]
                rawmatch=call(folder,'match',matchjob,matching,engine)
                try:score=review_graph(graph,SPECS[r['case']],raw=rawmatch)
                except (ValueError,TypeError,KeyError,IndexError):
                    p.dump(folder/'match/error.json',dict(error='unresolved matcher response'))
        p.dump(folder/'evaluation.json',score)
        if graph and not p.validate(graph) and not (folder/'diagram.svg').exists():
            p.render(graph,folder/'diagram.svg')
        print(r['model'],r['case'],r['start'],score['state'],flush=True)
    require(snapshot()==before,'source changed')
    p.dump(OUT/'after.json',before)


if __name__=='__main__':
    run()
