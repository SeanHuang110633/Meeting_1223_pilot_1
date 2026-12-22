"""Evidence-only screening of frozen pass2 candidates. No diagrams or reference rules."""
import re,json
from pathlib import Path
from collections import defaultdict
D=Path(__file__).resolve().parent
base=D/'work/stability_v2'
folder=base/'filter_abd'
def load(p):return json.loads(p.read_text(encoding='utf8'))
def words(s):
    forms={'sent':'send','paid':'pay','written':'write','shipping':'ship','submitted':'submit','received':'receive','approval':'approve','denied':'deny','billing':'bill'}
    return {forms.get(w,w)[:4] for w in re.findall('[a-z]+',s.lower()) if len(w)>2 and w not in 'the and for from with this that into are was has been not will'.split()}
def checks(key,label,evidence,text):
    t,args,_,guard,scope=key
    q=' '.join(evidence).lower()
    src=text.lower()
    flags=set()
    if any(re.match(r'^(low|high|pending|available|unavailable|insufficient|invalid|occur|be|is|have|remain)\b',a) for a in args):
        flags.add('state_or_event')
    if any('decision is to '+a in re.sub(r'\b(a|an|the) ','',q) for a in args):
        flags.add('decision_only')
    if any(not (words(a)&words(q)) for a in label):flags.add('activity_evidence')
    if guard!='true' and not (words(guard)&words(q)) and not re.search(r'\b(otherwise|else)\b',q):
        flags.add('guard_evidence')
    if t in ('Response','AtLeastOne','ExactCount','End'):
        target=args[-1]
        if re.search(r'\b(?:can|may|might|option to|choose to|decide to)\s+(?:be )?'+re.escape(target)+r'\b',src) or re.search(r'\b(can|may|might)\b',q):
            flags.add('optional')
    if guard=='true' and t in ('End','AtLeastOne','Response','ExactCount'):
        early=re.search(r'\b(if|otherwise|unless)\b[^.]*\b(process (?:will )?ends?|comes to an end)\b',src)
        if early and all(src.find(quote.lower())>early.start() for quote in evidence):
            flags.add('unguarded_after_exit')
    return flags
def conflict(keys):
    bad=set()
    for i,(t,a,n,g,s) in enumerate(keys):
        for j,(u,b,k,h,r) in enumerate(keys[:i]):
            if (s,g)!=(r,h):continue
            if (a==b and 'Absence' in (t,u) and {t,u}&{'AtLeastOne','Init','End','ExactCount'}) or (t==u and t in ('Init','End') and a!=b) or (t==u=='ExactCount' and a==b and n!=k):
                bad.update([i,j])
    return bad
def screen():
    bycase=defaultdict(list)
    for c,key,n,items in load(base/'votes/pass.json'):
        if n>=2:bycase[c].append((key,items))
    audit={}
    for c,entries in bycase.items():
        text=(D.parent/'private_sources'/c/'description.txt').read_text()
        conflicts=conflict([k for k,x in entries])
        for i,(key,items) in enumerate(entries):
            reports={};ok=set()
            for r,idx in items:
                d=load(base/r/c/'raw.txt')
                names={x['id']:x['label'] for x in d['activities']}
                rule=next(x for x in d['constraints'] if x['id']==idx)
                flags=checks(key,[names[a] for a in rule['args']],rule['evidence'],text)
                if i in conflicts:flags.add('contradiction')
                reports[r+'/'+idx]=sorted(flags)
                if not flags:ok.add(r)
            audit[f'{c}-B{i+1:02}']=dict(key=key,reports=reports,clean_votes=len(ok),keep=len(ok)>=2)
    assert len(audit)==123
    return audit
if __name__=='__main__':
    folder.mkdir(exist_ok=True)
    (folder/'screen.json').write_text(json.dumps(screen(),ensure_ascii=False,indent=1))
