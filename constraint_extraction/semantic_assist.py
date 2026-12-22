"""One isolated label-only matching request per graph. Never authorize a repair."""
import json,re,urllib.request
from pathlib import Path
from copy import deepcopy
from validate_constraints import load

PROMPT=(Path(__file__).resolve().parents[1]/'calibration/shared/prompt.txt').read_text()

def prepare(doc,matches):
    keys={f'A{i}':a for i,a in enumerate(doc['activities'])}
    labels=list(dict.fromkeys(m['label'] for m in matches.values() if m['events'] is None))
    body=dict(actions={k:a['label'] for k,a in keys.items()},
              queries={f'Q{i:02}':v for i,v in enumerate(labels,1)})
    return keys,body,PROMPT+json.dumps(body,ensure_ascii=False,indent=2)

def signature(label):
    return sorted(re.findall(r'!=|>=|<=|[<>=€$£¥%]|[-+]?\d+(?:[.,]\d+)*|\b(?:not|never|no|without|deny|reject|rejected|approve|approved|receive|send|usd|eur|thb|gbp|before|after|from|to)\b',label.casefold()))

def parse(keys,body,raw):
    data=load(raw)
    if not isinstance(data,dict) or data.keys()!=body['queries'].keys():raise ValueError('query IDs')
    out={}
    for q,label in body['queries'].items():
        v=data[q]
        if not isinstance(v,str) or v not in (*keys,'review','none'):raise ValueError('action ID')
        if v in keys:
            status='candidate' if signature(label)==signature(keys[v]['label']) else 'conflict'
            out[label]=dict(status=status,action=keys[v]['id'])
        else:out[label]=dict(status=v)
    return out

def replay(folder):
    folder=Path(folder)
    def call(prompt):
        if (folder/'prompt.txt').read_text()!=prompt:raise ValueError('replay input mismatch')
        return dict(raw=(folder/'raw.txt').read_text(),source='replay',calls=0)
    return call

def ollama(model,port=11434):
    def call(prompt):
        payload=dict(model=model,stream=False,format='json',options=dict(temperature=0,seed=0),
                     messages=[dict(role='user',content=prompt)])
        req=urllib.request.Request(f'http://127.0.0.1:{int(port)}/api/chat',json.dumps(payload).encode(),
                                   {'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=120) as f:res=json.load(f)
        return dict(raw=res['message']['content'],source=model,calls=1,
                    incomplete=not res.get('done') or res.get('done_reason')=='length',
                    input_tokens=res.get('prompt_eval_count'),output_tokens=res.get('eval_count'))
    return call

def assist(spec,graph,graph_id,original,matcher,evaluate):
    if not any(m['events'] is None for m in original.get('matches',{}).values()):return original
    keys,body,prompt=prepare(spec['document'],original['matches'])
    audit=original['semantic_match']=dict(prompt=prompt,status='prepared')
    if matcher is None:return original
    try:
        audit.update(matcher(prompt))
        if audit.get('incomplete'):raise ValueError('truncated')
        choices=parse(keys,body,audit['raw'])
    except (ValueError,KeyError,TypeError,OSError) as exc:
        audit.update(status='error',error=str(exc))
        return original
    audit.update(status='parsed',choices=choices)
    alternative=deepcopy(spec)
    for label,c in choices.items():
        if c['status']=='candidate':
            alternative.setdefault('aliases',{}).setdefault(c['action'],[]).append(label)
    if alternative==spec:return original
    trial=evaluate(alternative,graph,graph_id)
    audit.update(candidate_state=trial['state'],candidate_checks=trial['checks'],
                 candidate_trigger=trial['trigger'],candidate_matches=trial['matches'])
    # Only credit a fully resolved, nonviolating interpretation. Never send candidate-only evidence.
    if original['state']=='pending' and trial['state']=='pass':
        audit['baseline_checks']=original['checks']
        audit['baseline_state']='pending'
        audit['baseline_matches']=original['matches']
        audit['baseline_simulations']=original['simulations']
        for k in ('checks','matches','simulations','state','layer'):original[k]=trial[k]
        original['match_basis']='LLM-assisted'
    elif trial['trigger']!=original['trigger']:
        audit['review_required']=True
    return original
