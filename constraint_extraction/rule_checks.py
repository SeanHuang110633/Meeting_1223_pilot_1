import activity as act
from constraint_rules import applies, unpack

def test(t,a,p,z,n=None):
    if t=='ExactCount':
        if type(n) is not int or n<1: raise ValueError('invalid n')
        return p.count(a[0])==n
    if t=='AtMostOne':return p.count(a[0])<=1
    if t=='Init':return p[:1]==a
    if t=='End':return p[-1:]==a
    if t=='Response':return all(a[1] in p[k+1:] for k,b in enumerate(p) if b==a[0])
    if t=='Synchronization':return all(test('Precedence',[x,a[2]],p,z) for x in a[:2])
    kind={'AtLeastOne':'occurs','Absence':'absent','Precedence':'precedence','PerCycle':'per_cycle'}[t]
    return act.check_rule(dict(kind=kind,a=a[0],b=a[-1],segment=a),p,z)
def examine(rule,sim,z,*,details=None,formal=False):
    try:
        t,a,g,anchor,n=unpack(rule)
    except ValueError:
        return 'pending',None
    if formal and rule[3]=="case": anchor=None
    if anchor and t=='ConcurrentEnable':
        return 'pending',None  # enabled sets are not indexed by round
    if formal and t=='ConcurrentEnable' and g=='true' and any(set(a)<=set(e) for e in sim['enabled_action_sets']):
        return 'supported',None
    if sim['unknown'] or sim['unmapped_actions'] or sim['deadlocks'] or not sim['complete_paths']:
        return 'pending',None
    seen=False
    pending=False
    applicable=False
    for p in sim['complete_paths']:
        if not formal and (t,a,g,anchor)==('Response',['upload','retry'],'message indicates an unsuccessful upload',None):
            # Historical P06 candidate only. Do not reinterpret all retry constraints.
            for i,x in enumerate(k for k,v in enumerate(p) if v=='upload'):
                failure=applies(g,z,p,i)
                if failure is None:
                    pending=True
                elif failure:
                    seen=True
                    if 'upload' not in p[x+1:]:return 'violated',p
            continue
        cuts=[k for k,v in enumerate(p) if v==anchor] if anchor else [0]
        if not cuts:
            pending=True
        for j,(left,right) in enumerate(zip(cuts,cuts[1:]+[len(p)])):
            segment=p[left:right]
            active=applies(g,z,segment,j if anchor else None)
            if active is None:
                pending=True
                continue
            if not active:continue
            applicable=True
            if formal and ((t=="Response" and a[0] not in segment) or
                           (t in ("Precedence","Synchronization") and a[-1] not in segment)):
                continue
            seen=True
            if t=='ConcurrentEnable':
                ok=any(set(a)<=set(enabled) for enabled in sim['enabled_action_sets'])
            else:
                ok=test(t,a,segment,z,n)
            if not ok:
                if details is not None and t in ('ExactCount','AtMostOne'):
                    details.update(activity=a[0],round=j+1 if anchor else None,
                                   expected=n if t=='ExactCount' else 1,
                                   operator='==' if t=='ExactCount' else '<=',
                                   actual=segment.count(a[0]),
                                   positions=[left+i+1 for i,x in enumerate(segment) if x==a[0]])
                return 'violated',p
    if pending:return 'pending',None
    if applicable and not seen:return 'untriggered',None
    return ('supported' if seen else 'inapplicable'),None
