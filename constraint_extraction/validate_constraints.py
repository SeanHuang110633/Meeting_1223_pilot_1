"""Check exactly the JSON Schema subset used in this project, then cross-references."""
from pathlib import Path
import json,re,hashlib
from schema_build import schema

def unique(items):
    if len(dict(items))!=len(items):raise ValueError('duplicate JSON key')
    return dict(items)
def load(s):return json.loads(s,object_pairs_hook=unique)
def shape(v,s,path='$'):
    if 'oneOf' in s:
        matches=[x for x in s['oneOf'] if isinstance(v,dict) and x['properties']['template']['const']==v.get('template')]
        if len(matches)!=1:raise ValueError(path+' template')
        return shape(v,matches[0],path)
    if 'enum' in s and v not in s['enum']:raise ValueError(path)
    if 'const' in s and v!=s['const']:raise ValueError(path)
    t=s.get('type')
    if not t:return
    if type(v)!=dict(object=dict,array=list,string=str,integer=int)[t]:raise ValueError(path+' expected '+t)
    if t=='object':
        if set(v)!=set(s['required']):raise ValueError(path+' wrong fields '+str(set(v)^set(s['required'])))
        for k,x in v.items():shape(x,s['properties'][k],path+'.'+k)
    if t=='array':
        if not s['minItems']<=len(v)<=s.get('maxItems',len(v)):raise ValueError(path+' length')
        for i,x in enumerate(v):shape(x,s['items'],f'{path}[{i}]')
    if t=='string' and (not v.strip() or ('pattern' in s and not re.fullmatch(s['pattern'],v))):raise ValueError(path)
    if t=='integer' and v<s['minimum']:raise ValueError(path)

def norm(x):return ' '.join(x.casefold().split())
def key(r,labels):
    a=[labels[i] for i in r['args']]
    t=r['template']
    if t in ('NotCoExistence','ConcurrentEnable','Synchronization'):a[:2]=sorted(a[:2])
    scope=r['scope']
    if scope!='case':scope='cycle:'+labels[scope[6:]]
    return (t,tuple(a),r.get('n'), ' '.join(r['condition'].split()),scope)

def validate(d,text):
    shape(d,schema)
    labels={a['id']:norm(a['label']) for a in d['activities']}
    if len(labels)!=len(d['activities']) or len(set(labels.values()))!=len(labels):raise ValueError('duplicate activity ID or label')
    warnings=[];seen={};ids=set();bounds={};spans={}
    for j,r in enumerate(d['constraints']+d['exceptions']):
        name=r.get('id',f'exception-{j}')
        if name in ids:raise ValueError('duplicate ID '+name)
        ids.add(name);spans[name]=[]
        for quote in r['evidence']:
            pos=[[m.start(),m.end()] for m in re.finditer(re.escape(quote),text)]
            if not pos:raise ValueError(name+' evidence not in source')
            if len(pos)>1:warnings.append(name+' repeated evidence, verify offset')
            spans[name].append(pos)
        if 'template' not in r:continue
        if not set(r['args'])<=labels.keys() or (r['scope']!='case' and r['scope'][6:] not in labels):raise ValueError(name+' unknown activity')
        if len(set(r['args']))!=len(r['args']):warnings.append(name+' repeated argument')
        t,a,n,c,s=k=key(r,labels)
        if k in seen:warnings.append(name+' duplicate of '+seen[k])
        seen[k]=name
        if t in ['AtLeastOne','AtMostOne','Absence','ExactCount','Init','End']:
            lo,hi=bounds.get((a,c,s),(0,float('inf')))
            low,high={'Absence':(0,0),'AtMostOne':(0,1),'ExactCount':(n,n)}.get(t,(1,float('inf')))
            bounds[a,c,s]=(max(lo,low),min(hi,high))
    for (a,c,s),(lo,hi) in bounds.items():
        if lo>hi:warnings.append('contradiction '+str((a,c,s)))
    if not seen:warnings.append('no supported constraints')
    return dict(text_sha256=hashlib.sha256(text.encode()).hexdigest(),spans=spans,warnings=warnings,exceptions=len(d['exceptions']))
