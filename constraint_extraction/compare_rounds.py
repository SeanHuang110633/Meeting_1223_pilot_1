from calibration2 import *
import score_phase4 as s
import csv,re
from collections import Counter
def run():
    prepare()
    sessions=set()
    for c in m.cases:
        log=m.read(folder/c/'cli0.log')
        assert 'model: gpt-5.6-luna' in log and 'reasoning effort: low' in log
        assert not re.search('^(exec$|tool )',log,re.M)
        sessions.add(re.search('^session id: (.*)',log,re.M)[1])
    assert len(sessions)==15
    s.B=folder
    s.extra=m.read(m.D/'alignment2.txt').splitlines()
    assert len(s.extra)==15
    errors={}
    def audit(d,text):
        try:return m.validate(d,text)
        except ValueError as err:
            if 'evidence not in source' not in str(err):raise
        bad=[r.get('id',f'exception-{j}') for j,r in enumerate(d['constraints']+d['exceptions']) if any(q not in text for q in r['evidence'])]
        c=next(c for c in m.cases if text==m.read(m.D.parent/'private_sources'/c/'description.txt'))
        errors[c]=bad
        valid={**d,'constraints':[r for r in d['constraints'] if r['id'] not in bad], 'exceptions':[r for r in d['exceptions'] if all(q in text for q in r['evidence'])]}
        v=m.validate(valid,text)
        v['warnings'].extend(i+' invalid quote; structural score only' for i in bad)
        return v
    s.validate=audit
    s.score()
    records=m.load(m.read(folder/'audit.json'))
    print('invalid quotes:',errors,'aligned affected:',sum(b in errors.get(c,[]) for c,row in records.items() for a,b in row['aligned']))
    print('duplicates',[(c,r['strict']['duplicate_predictions']) for c,r in records.items() if r['strict']['duplicate_predictions']])
    output=[]
    for p in (base,folder):
        with (p/'scores.csv').open() as f: output.append(list(csv.DictReader(f)))
    report=['|案例|Gold|抽取 v1|抽取 v2|命中 v1|命中 v2|嚴格 F1 v1|嚴格 F1 v2|對齊 F1 v1|對齊 F1 v2|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for a,b in zip(*output):
        assert a['case']==b['case'] and a['gold']==b['gold']
        report.append('|'+ '|'.join([a['case'],a['gold']]+[x[k] for k in ['unique','aligned','strict_F1','aligned_F1'] for x in (a,b)])+'|')
    (folder/'table.md').write_text('\n'.join(report)+'\n')
    print('\n'.join(report))
if __name__=='__main__':run()
