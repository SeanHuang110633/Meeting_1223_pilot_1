"""Check recorded single-turn payloads against approved visible fields and gating policy."""
from pathlib import Path
import sys
from formal_runner import ARMS,request,load,digest,check_issues

def audit(folder):
    def read(name):return load((folder/(name+'.json')).read_text())
    spec=read('spec')
    meta=read('settings')
    if digest(spec)!=meta['spec_hash'] or meta['retries']!=0:raise ValueError('version')
    rows={a:read(a) for a in ARMS}
    g=rows['G1']['graph']
    ev=rows['G1']['evaluation']
    text,variables=spec['text'],spec['variables']
    def build(arm,issues=None):
        return request(arm,text,variables,criteria=spec['criteria'],graph=g,result=ev,critique=issues)
    expected={}
    if meta['source']=='generated':expected['G1_generate']=request('G1',text,variables)
    issues=None
    if ev['layer'] not in ('data','structure'):
        expected['G4_critique']=build('critic')
        if rows['G4']['status']!='critique_error':
            body=read('G4_critique.response')['message']['content'].strip()
            if body.startswith('```') and body.endswith('```'):body='\n'.join(body.splitlines()[1:-1])
            issues=[dict(claim=i['claim'],node_ids=i['node_ids']) for i in check_issues(load(body),g)]
    for a in ARMS:
        row=rows[a]
        if a!='G1':
            messages=build(a,issues)
            if bool(messages)!=row['sent']:raise ValueError('gate '+a)
            if messages:expected[a+'_repair']=messages
            elif row['graph']!=g:raise ValueError('changed without request')
        if meta['matcher_model'] and (a=='G1' or row['sent']) and (row['evaluation'] or {}).get('semantic_match'):
            from semantic_assist import prepare
            match=row['evaluation']['semantic_match']
            labels=match.get('baseline_matches',row['evaluation']['matches'])
            expected[a+'_match']=[dict(role='user',content=prepare(spec['document'],labels)[2])]
    costs=read('costs')
    if len(costs)!=len(expected) or set(expected)!={r['id'] for r in costs}:raise ValueError('missing or duplicate calls')
    if set(expected)!={p.name.split('.')[0] for p in folder.glob('*.request.json')}:raise ValueError('unexpected call')
    for c in costs:
        uid=c['id']
        req=read(uid+'.request')
        model=meta['matcher_model'] if uid.endswith('_match') else meta['model']
        payload=dict(model=model,messages=expected[uid],stream=False,format='json',
                     options=dict(seed=meta['seed'],temperature=0,num_ctx=8192,num_predict=2048))
        if req!=payload or digest(req)!=c['request_hash'] or len(req['messages'])!=1:
            raise ValueError(uid)
    return sorted(expected)

if __name__=='__main__':
    for name in sys.argv[1:]:print(name,audit(Path(name)))
