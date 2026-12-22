from trigger import *
def summary(dest=dest, arms='ABC'):
    with (dest/'results.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    details=read(dest/'checks.json')
    def pairs(r,start):
        x=details['/'.join([r['case'],start,r['arm']])]['evidence']
        return set((v['id'],v['scenario']) for v in x['violations'])
    output=[];diagnoses=[]
    for a in arms:
        data=[r for r in rows if r['arm']==a]
        for label,part in [('all',data),('controls',data[:0]+[r for r in data if not r['start'].startswith('natural')]),('natural',[r for r in data if r['start'].startswith('natural')]),('format_valid',[r for r in data if r['format']=='False'])]:
            count=Counter(r['outcome'] for r in part)
            t,f,n,u=[count[x] for x in ('TP','FP','FN','TN')]
            output.append([a,label,t,f,n,u,sum(r['pending']=='True' for r in part),*[f'{x:.1%}' for x in (f/(f+u),n/(t+n),t/(t+f),t/(t+n),2*t/(2*t+f+n))]])
        for r in data:
            if r['outcome']!='TP':continue
            delta=pairs(r,r['start'])-pairs(r,'gold')-pairs(r,'equivalent')
            diagnoses.append([a,r['case'],r['start'],'format' if r['format']=='True' else 'distinct' if delta else 'shared_only',str(sorted(delta))])
        print(a,Counter(row[3] for row in diagnoses if row[0]==a),Counter(r['case'] for r in data if r['outcome']=='FP'))
    for name,head,body in [('metrics','group subset TP FP FN TN pending FPR FNR precision recall F1',output),('tp_review','group case start evidence extra_rule_scenario',diagnoses)]:
        with (dest/(name+'.csv')).open('w',encoding='utf-8-sig') as f:
            w=csv.writer(f);w.writerow(head.split());w.writerows(body)
if __name__=='__main__':summary()
