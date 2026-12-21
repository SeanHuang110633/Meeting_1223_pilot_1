"""Run python -X utf8 -m remote.multimodel_runner MODEL smoke|run."""
import json
import sys
from pathlib import Path
from unittest.mock import patch
from remote import pilot as p, replay_json
from remote.replay import digest, require

MODELS = {
    'qwen3:14b':'bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8',
    'deepseek-r1:14b':'c333b7232bdb521236694ffbb5f5a6b11cc45d98e9142c73123b670fca400b09',
    'gemma3:12b':'b92b218582c521ba287f38f1d6057dcd3c6cbff036f13cac97b5d861f5e58ec3'}
original = p.mapping


def mapping(keys, body, raw):
    return original(keys, body, replay_json.payload(raw))


def root(model):
    if model == 'deepseek-r1:14b':
        return Path('runs/remote_deepseek_r1_14b_v1')
    return Path('runs') / ('remote_'+model.replace(':','_').replace('-','_')+'_v1')


def call(base, job, text, engine):
    f = base/'exchange'/job
    seed = int(job[:7],16)
    req = dict(model=engine['model'],stream=False,options=dict(p.OPTIONS,seed=seed),
               messages=[dict(role='user',content=text)])
    if engine['think'] is not None:
        req['think'] = engine['think']
    p.dump(f.with_suffix('.request.json'),req)
    record = f.with_suffix('.json')
    if not record.exists():
        result = p.api('chat',req)
        tmp = f.with_suffix('.tmp')
        tmp.write_text(json.dumps(result,ensure_ascii=False))
        tmp.replace(record)
    result = p.read(record)
    require(result['model']==engine['model'] and result['done'],job)
    answer = result['message']['content']
    out = f.with_suffix('.out')
    if not out.exists():
        temp = f.with_suffix('.part')
        temp.write_text(answer)
        temp.replace(out)
    require(out.read_text()==answer, job)
    return answer


def smoke(base, engine):
    ctx = dict(description='Ring the bell and then open the gate.', variables='{}',format=p.prompt('format'))
    body = dict(actions={'A0':'Ring the bell'},queries={'Q0':'Sound the bell'})
    checks = {}
    for stage in ('generate','match','critique','repair'):
        text = ((p.ROOT/'calibration/shared/prompt.txt').read_text()+json.dumps(body,indent=2)
                if stage=='match' else p.prompt(stage).format(**ctx))
        job = digest('smoke/'+stage)[:16]
        raw = call(base,job,text,engine)
        r = p.read(base/'exchange'/(job+'.json'))
        valid = False
        try:
            obj = replay_json.parse(raw)
            if stage=='match':
                valid = bool(mapping(['bell'],body,raw))
            elif stage=='critique':
                p.check_issues(obj,graph)
                valid = True
            else:
                valid = not p.validate(p.parse(raw,stage=='repair'))
        except (ValueError,KeyError,TypeError,AttributeError,IndexError):
            pass
        if stage=='generate':
            graph = p.parse(raw)
            ctx.update(criteria='Ring bell before opening gate.',candidate=raw,evidence='Inspect using reviewed criteria.')
        gpu = next(x for x in p.api('ps')['models'] if x['digest']==engine['digest'])
        checks[stage] = dict(valid=valid,tokens=r['eval_count'],reason=r['done_reason'],
            thinking=bool(r['message'].get('thinking')),fence=raw.strip().startswith(chr(96)*3),
            gpu=gpu['size_vram']==gpu['size'],context=gpu['context_length'])
        print(stage,checks[stage],flush=True)
    p.dump(base/'checks.json',checks)


def execute(base, engine):
    checks = p.read(base/'smoke/checks.json')
    require(len(checks)==4 and all(x['gpu'] and x['context']==8192 for x in checks.values()),checks)
    require(p.read(base/'smoke/engine.json')==engine,'smoke settings')
    p.dump(base/'engine.json',engine)
    while True:
        jobs = p.run(base).jobs
        todo = [j for j in jobs if not j['complete']]
        print(len(jobs)-len(todo),'complete',len(todo),'queued',flush=True)
        for j in jobs:
            f = base/'exchange'/j['job']
            require(p.sha(f)==j['input_sha256'] and j['model']==engine['model'],j['source'])
            if j['complete']:
                require(f.with_suffix('.json').exists(),j['job'])
            call(base,j['job'],f.read_text(),engine)
        if not todo:
            break
    metrics = []
    for j in jobs:
        r = p.read(base/'exchange'/(j['job']+'.json'))
        metrics.append(dict(j,seed=int(j['job'][:7],16),thinking=bool(r['message'].get('thinking')),
                            empty=not r['message']['content'].strip(),
                            **{k:r.get(k,0) for k in ('prompt_eval_count','eval_count','total_duration','eval_duration','done_reason')}))
    p.csvfile(base/'usage.csv',metrics)


if __name__=='__main__':
    model, mode = sys.argv[1:]
    require(sys.flags.utf8_mode and mode in ('smoke','run'),mode)
    local = next(x for x in p.api('tags')['models'] if x['name']==model)
    require(local['digest']==MODELS[model],model)
    engine = dict(model=model,digest=local['digest'],version=p.api('version')['version'],
                  options=p.OPTIONS,think=False,quant=local['details']['quantization_level'])
    base = root(model)
    with patch.multiple(p, MODEL=model,parse_response=replay_json.parse,mapping=mapping):
        p.check()
        if mode=='smoke':
            p.dump(base/'smoke/engine.json',engine)
            smoke(base/'smoke',engine)
        else:
            execute(base,engine)
