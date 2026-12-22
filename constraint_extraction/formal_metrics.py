"""One strategy per summary. Adjudications and automatic decisions remain separate."""
from collections import Counter

def summarize(rows,costs=()):
    rows=list(rows)
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('duplicate pair')
    counts=Counter()
    for r in rows:
        before,after=r['before'],r['after']
        if not {before,after}<={'pass','failed','invalid','pending'}:raise ValueError('unknown verdict')
        if r['decision'] not in ('pass','failed','pending','invalid'):raise ValueError('unknown decision')
        counts['total']+=1
        counts['after_'+after]+=1
        counts['before_'+before]+=1
        if before in ('pass','failed'):
            if r['decision'] in ('pass','failed'):
                truth=before=='failed'
                predicted=r['decision']=='failed'
                counts[('T' if truth==predicted else 'F')+('P' if predicted else 'N')]+=1
            else:counts['undecided']+=1
            counts['missed']+=before=='failed' and not r['sent']
        if before in ('failed','invalid'):
            counts['fixed']+=after=='pass'
        if before=='pass':
            counts['damaged']+=after in ('failed','invalid')
            counts['unnecessary']+=bool(r['sent'])
            counts['equivalent_rewrite']+=after=='pass' and r['changed'] and r['equivalent']
    def ratio(n,d):return n/d if d else None
    c=counts
    tp,fp,fn,tn=(c[k] for k in ('TP','FP','FN','TN'))
    rates=dict(precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn),
               false_positive=ratio(fp,fp+tn),false_negative=ratio(fn,fn+tp),
               coverage=ratio(tp+fp+fn+tn,c['before_pass']+c['before_failed']),
               fixed=ratio(c['fixed'],c['before_failed']+c['before_invalid']),
               damage=ratio(c['damaged'],c['before_pass']),
               unnecessary=ratio(c['unnecessary'],c['before_pass']),
               overall=ratio(c['after_pass'],c['total']),
               semantic=ratio(c['after_pass'],c['after_pass']+c['after_failed']))
    ledger={}
    for item in costs:
        if item['id'] in ledger and item!=ledger[item['id']]:raise ValueError('conflicting cost')
        ledger[item['id']]=item
    totals={}
    for item in ledger.values():
        stage=totals.setdefault(item['stage'],Counter())
        for key in ('calls','tokens','input_tokens','output_tokens','minutes','seconds','unknown_usage'):stage[key]+=item.get(key,0)
    return dict(counts=dict(c),rates=rates,costs=totals)
