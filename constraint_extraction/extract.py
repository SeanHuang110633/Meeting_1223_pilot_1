"""Single-input isolated extraction and auditable offline evaluation."""
import argparse,json,hashlib,urllib.request
from pathlib import Path
from validate_constraints import shape,load,validate,norm,key
D=Path(__file__).resolve().parent
def read(p):return Path(p).read_bytes().decode('utf-8')
def dump(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False)
SCHEMA=load(read(D/'26_extraction_schema.json'))
def formal_validate(data,text):
    shape(data,SCHEMA)
    return validate(data,text)
def prompt(text):
    return read(D/'26_extraction_prompt.txt')+'\nINPUT JSON\n'+json.dumps({'description':text},ensure_ascii=False)
def normalized(d,aliases=None):
    labels={a['id']:norm(a['label']) for a in d['activities']}
    aliases=aliases or {}
    labels={i:aliases.get(x,x) for i,x in labels.items()}
    result={}
    for c in d['constraints']:result.setdefault(key(c,labels),[]).append(c['id'])
    return result
def compare(g,p,aliases=None):
    a,b=normalized(g),normalized(p,aliases)
    tp=len(a.keys() & b.keys())
    def ratio(x,y):return x/y if y else None
    return dict(tp=tp,fp=len(b)-tp,fn=len(a)-tp,precision=ratio(tp,len(b)),recall=ratio(tp,len(a)),
        f1=ratio(2*tp,len(a)+len(b)),matched=[[a[k],b[k]] for k in a if k in b],
        extra=[b[k] for k in b if k not in a],missing=[a[k] for k in a if k not in b],
        duplicate_predictions=[v for v in b.values() if len(v)>1])
def _run(args):
    text=read(args.source)
    if not text.strip():raise ValueError('empty source')
    if args.mode=='prepare':return print(prompt(text))
    if args.mode=='run':
        path=Path(args.out)
        req=dict(model=args.model,stream=False,format=SCHEMA,options=dict(seed=args.seed,temperature=0.2,num_ctx=8192,num_predict=3072),
                 messages=[dict(role='user',content=prompt(text))])
        if args.model.startswith('gemma4:'):req['think']=False
        dump(path/'request.json',req)
        url='http://127.0.0.1:11434/api/chat'
        with urllib.request.urlopen(urllib.request.Request(url,json.dumps(req).encode(),{'Content-Type':'application/json'}),timeout=900) as res:
            raw=json.load(res)
        dump(path/'response.json',raw)
        if not raw.get('done') or raw.get('done_reason')=='length':raise ValueError('incomplete response')
        data=load(raw['message']['content'])
        dump(path/'candidate.json',data)
    else:data=load(read(args.candidate))
    report=formal_validate(data,text)
    report['unique_constraints']=len(normalized(data))
    if args.mode=='run':dump(path/'report.json',report)
    if args.mode=='compare':
        gold=load(read(args.gold))
        gr=formal_validate(gold,text)
        if gr['warnings']:raise ValueError(('review gold first',gr['warnings']))
        alias=load(read(args.aliases)) if args.aliases else {}
        valid={norm(a['label']) for a in gold['activities']}
        if not isinstance(alias,dict) or any(norm(v) not in valid or norm(k) in valid and norm(k)!=norm(v) for k,v in alias.items()):raise ValueError('invalid aliases')
        report.update(strict=compare(gold,data),gold_exceptions=gr['exceptions'])
        if alias:report['aligned']=compare(gold,data,{norm(k):norm(v) for k,v in alias.items()})
    print(json.dumps(report,ensure_ascii=False,indent=2))
def run(args):
    if args.mode!='run':return _run(args)
    path=Path(args.out)
    path.mkdir(parents=True)
    try:return _run(args)
    except Exception as error:
        dump(path/'failure.json',dict(error=str(error),status='manual_reconstruction',retry=False))
        raise

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    sub=cli.add_subparsers(dest='mode',required=True)
    for mode in ['run','prepare','validate','compare']:
        s=sub.add_parser(mode);s.add_argument('source')
        if mode=='run':
            s.add_argument('out');s.add_argument('--model',default='gemma4:12b');s.add_argument('--seed',type=int,default=1)
        if mode in ('validate','compare'):s.add_argument('candidate')
        if mode=='compare':s.add_argument('gold');s.add_argument('--aliases')
    run(cli.parse_args())
