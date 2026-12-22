"""Single-case paired experiment. All requests are independent, with no automatic retries."""
import argparse,json,time,urllib.request
from pathlib import Path
from formal import evaluate,request,digest,load
from repair_compare import check_issues

ARMS=('G1','G2','G3','G4')

def save(path,obj):
    with path.open('x',encoding='utf8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)

def local(port):
    def call(payload):
        req=urllib.request.Request(f'http://127.0.0.1:{port}/api/chat',json.dumps(payload).encode(),
                                   {'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=300) as resp:return load(resp.read().decode())
    return call

def run(spec,out,model,seed,call,*,matcher_model=None,start=None):
    text,variables,criteria=spec['text'],spec['variables'],spec['criteria']
    if not criteria or not all(isinstance(x,str) and x.strip() for x in criteria):raise ValueError('criteria')
    if not isinstance(variables,dict) or not all(isinstance(v,str) for v in variables.values()):raise ValueError('variable definitions')
    evaluate(spec,None,'precheck')
    out.mkdir(parents=True,exist_ok=False)
    save(out/'spec.json',spec)
    records={}
    costs=[]
    meta=dict(model=model,matcher_model=matcher_model,seed=seed,spec_hash=digest(spec),
              source='generated' if start is None else 'control',retries=0)
    save(out/'settings.json',meta)

    def send(arm,stage,messages):
        if len(messages)!=1 or messages[0]['role']!='user':raise ValueError('context')
        uid=arm+'_'+stage
        payload=dict(model=matcher_model if stage=='match' else model,messages=messages,stream=False,
                     format='json',options=dict(seed=seed,temperature=0,num_ctx=8192,num_predict=2048))
        save(out/(uid+'.request.json'),payload)
        row=dict(id=uid,stage=stage,arm=arm,calls=1,request_hash=digest(payload))
        costs.append(row)
        t=time.monotonic()
        try:
            response=call(payload)
            save(out/(uid+'.response.json'),response)
            if all(type(response.get(k))==int for k in ('prompt_eval_count','eval_count')):
                row.update(input_tokens=response['prompt_eval_count'],output_tokens=response['eval_count'],
                           tokens=response['prompt_eval_count']+response['eval_count'])
            else:row['unknown_usage']=True
            if not response.get('done') or response.get('done_reason')=='length':
                raise ValueError('incomplete response')
            return response['message']['content']
        except (KeyError,ValueError,TypeError,OSError) as exc:
            row.update(error=str(exc),unknown_usage='tokens' not in row)
            return None
        finally:
            row['seconds']=time.monotonic()-t
            save(out/(uid+'.usage.json'),row)

    def interpret(arm,graph):
        def match(prompt):
            raw=send(arm,'match',[dict(role='user',content=prompt)])
            return dict(raw=raw,calls=1,source=matcher_model,incomplete=raw is None)
        return evaluate(spec,graph,arm,matcher=match if matcher_model else None)

    def decode(raw):
        if raw is None:return None
        try:
            if raw.strip().startswith('```') and raw.strip().endswith('```'):
                raw='\n'.join(raw.strip().splitlines()[1:-1])
            obj=load(raw)
            return obj if isinstance(obj,dict) else {}
        except (TypeError,ValueError):return {}

    if start is None:
        start=decode(send('G1','generate',request('G1',text,variables)))
        if start is None:raise RuntimeError('G1 incomplete, inspect saved usage; do not retry automatically')
    baseline=interpret('G1',start)
    records['G1']=dict(graph=start,evaluation=baseline,sent=False,status='original')
    save(out/'G1.json',records['G1'])
    def build(arm,critique=None):
        return request(arm,text,variables,criteria=criteria,graph=start,result=baseline,critique=critique)
    for arm in ARMS[1:]:
        record=dict(graph=start,evaluation=baseline,sent=False,status='keep')
        issues=None
        if arm=='G4' and baseline['layer'] not in ('data','structure'):
            reply=decode(send(arm,'critique',build('critic')))
            try:
                issues=check_issues(reply,start)
                issues=[dict(claim=i['claim'],node_ids=i['node_ids']) for i in issues]
            except (KeyError,TypeError,ValueError):
                record['status']='critique_error'
        messages=build(arm,issues)
        if messages:
            obj=decode(send(arm,'repair',messages))
            if obj is None:
                record=dict(graph=None,evaluation=None,sent=True,status='incomplete')
            else:
                diagram=obj.get('diagram')
                if not isinstance(diagram,dict):diagram={}
                record=dict(graph=diagram,evaluation=interpret(arm,diagram),sent=True,status='attempt')
        records[arm]=record
        save(out/(arm+'.json'),record)
    save(out/'costs.json',costs)
    return records

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('spec',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--model',required=True)
    p.add_argument('--seed',required=True,type=int)
    p.add_argument('--port',type=int,default=11434)
    p.add_argument('--matcher-model')
    p.add_argument('--control',type=Path)
    a=p.parse_args()
    run(load(a.spec.read_text()),a.out,a.model,a.seed,local(a.port),matcher_model=a.matcher_model,
        start=load(a.control.read_text()) if a.control else None)
