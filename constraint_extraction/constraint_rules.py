"""Compile reviewed text constraints; never evaluate free-form input as code."""
from decimal import Decimal
import operator
import re
from schema_build import arity

TEMPLATES = set(arity) - {'NotCoExistence'}
OPS = {'>':operator.gt, '>=':operator.ge, '<':operator.lt, '<=':operator.le,
       '==':operator.eq, '!=':operator.ne}
ALIASES = {
    'invited':'invite', 'decision is to invite candidate':'invite',
    'decision is to send a negative email':'not invite',
    'applicant is eligible':'eligible', 'applicant is not eligible':'not eligible',
    'answer is yes':'member', 'not_member':'not member',
    'part is found to be available locally':'local',
    'part is not available locally':'not local',
    'sla details are not known from memory':'not known',
    'stock is rejected':'rejected', 'stock is not rejected':'not rejected',
    'expense report acceptable':'acceptable', 'expense report not satisfactory':'not acceptable',
    'shipment is okay':'accepted', 'there are any problems with shipment':'not accepted',
    'successful upload':'success', 'login is successful':'success',
}
EVENTS={'payment_sent':'pay','payment_triggered':'pay','paid':'pay','payment_received':'h'}
AMOUNT=re.compile(r'(?:invoice )?amount\s*(>=|<=|==|!=|>|<)\s*(\$)?(\d+(?:\.\d+)?)\s*(usd|eur|€)?')

def compile_rule(key, names):
    """Source normalized by validate_constraints.key; keep historical four fields, append n if present."""
    t, args, n, guard, scope = key
    if t not in TEMPLATES:
        raise ValueError('unsupported template: '+t)
    if (arity[t] and len(args)!=arity[t]) or (not arity[t] and len(args)<2):
        raise ValueError('invalid arguments')
    if t=='ExactCount':
        if type(n) is not int or n<1:
            raise ValueError('expected a positive integer n')
    elif n is not None:
        raise ValueError('unexpected n')
    if scope!='case':
        if not scope.startswith('cycle:') or not scope[6:]:
            raise ValueError('invalid scope')
        scope='cycle:'+names[scope[6:]]
    rule=(t,[names[a] for a in args],guard,scope)
    return rule+(n,) if n is not None else rule

def unpack(rule):
    t,a,g,s,*tail=rule
    if t not in TEMPLATES or len(tail)!=int(t=='ExactCount'):
        raise ValueError('unsupported or incomplete rule')
    n=tail[0] if tail else None
    if tail and (type(n) is not int or n<1):
        raise ValueError('invalid n')
    if s=='case':
        # Legacy P07 candidates omitted the per-shipment anchor.
        anchor='ship' if g in ('shipment is okay','there are any problems with shipment') else None
    else:
        anchor=s[6:] if s.startswith('cycle:') else s
        if not re.fullmatch('[A-Za-z][A-Za-z0-9_]*',anchor):
            raise ValueError('invalid anchor')
    return t,a,g,anchor,n

def atom(term,z,path,index):
    term=ALIASES.get(term,term)
    if term in ('true','false'):
        return term=='true'
    if term in EVENTS:
        return EVENTS[term] in path
    values=z.get('values',{})
    seq=z.get('sequences',{})
    m=AMOUNT.fullmatch(term)
    if m:
        op,dollar,num,unit=m.groups()
        if dollar and unit not in (None,'usd'):
            return None
        currency='usd' if dollar else 'eur' if unit=='€' else unit
        actual=values.get('currency',z.get('currency'))
        if actual and currency and str(actual).casefold()!=currency:
            return None
        amount=values.get('amount')
        if type(amount) not in (int,float):
            return None
        value=Decimal(str(amount))
        return OPS[op](value,Decimal(num)) if value.is_finite() else None
    if term in ('option to try again is not selected','there were any shipment problems',
                'message indicates an unsuccessful upload'):
        key={'option to try again is not selected':'retry',
             'there were any shipment problems':'accepted',
             'message indicates an unsuccessful upload':'success'}[term]
        if key not in seq or any(type(v)!=bool for v in seq[key]):
            return None
        if index is None:
            return False in seq[key]
        return not seq[key][index] if index<len(seq[key]) else None
    neg=term.startswith('not ')
    name=term[4:] if neg else term
    name=ALIASES.get(name,name)
    if name=='abort':
        name,neg='success',not neg
    if name in seq:
        series=seq[name]
        if not series or (index is None and name!='success' and len(series)!=1):
            return None
        i=-1 if index is None else index
        if i>=len(series):
            return None
        value=series[i]
    else:
        value=values.get(name)
    return value!=neg if type(value) is bool else None

def applies(guard,z,path,index=None):
    # Three-valued logic. Unrecognized phrases are never treated as unconditional.
    text=' '.join(guard.casefold().split())
    clauses=[]
    for part in text.split(' or '):
        terms=[atom(s,z,path,index) for s in part.split(' and ')]
        clauses.append(False if False in terms else None if None in terms else True)
    return True if True in clauses else None if None in clauses else False
