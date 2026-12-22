from calibration3 import *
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
    s.extra=m.read(m.D/'alignment3.txt').splitlines()
    assert len(s.extra)==15
    errors={}
    failures={}
    def get(c):
        try:return view.get(c)
        except ValueError as err:
            failures[c]=str(err)
            return m.load(m.read(folder/c/'gold.json')),dict(activities=[],constraints=[],exceptions=[])
    s.get=get
    def audit(d,text):
        if not d['activities'] and not d['constraints']:return {'warnings':['unparseable JSON']}
        c=next(c for c in m.cases if text==m.read(m.D.parent/'private_sources'/c/'description.txt'))
        try:return m.validate(d,text)
        except ValueError as err:
            if 'evidence not in source' not in str(err):
                failures[c]=str(err)
                if not str(err).startswith('$.exceptions'):raise
        bad=[r.get('id',f'exception-{j}') for j,r in enumerate(d['constraints']+d['exceptions']) if any(q not in text for q in r['evidence'])]
        c=next(c for c in m.cases if text==m.read(m.D.parent/'private_sources'/c/'description.txt'))
        errors[c]=bad
        valid={**d,'constraints':[r for r in d['constraints'] if r['id'] not in bad], 'exceptions':[r for r in d['exceptions'] if c not in failures and all(q in text for q in r['evidence'])]}
        v=m.validate(valid,text)
        v['warnings'].extend(i+' invalid quote; structural score only' for i in bad)
        return v
    s.validate=audit
    s.score()
    print('format failures', failures)
    (folder/'validation.json').write_text(m.json.dumps(dict(format=failures,quotes=errors),indent=2))
    records=m.load(m.read(folder/'audit.json'))
    print('invalid quotes:',errors,'aligned affected:',sum(b in errors.get(c,[]) for c,row in records.items() for a,b in row['aligned']))
    print('duplicates',[(c,r['strict']['duplicate_predictions']) for c,r in records.items() if r['strict']['duplicate_predictions']])
    output=[]
    ids=set()
    for p in (base,base.with_name('luna_phase4_v2'),folder):
        prev=m.load(m.read(p/'audit.json'))
        for c in m.cases:
            assert m.hashlib.sha256((p/c/'raw.txt').read_bytes()).hexdigest()==prev[c]['raw_sha256']
            ids.add(re.search('^session id: (.*)',m.read(p/c/'cli0.log'),re.M)[1])
        with (p/'scores.csv').open() as f: output.append(list(csv.DictReader(f)))
    assert len(ids)==45
    report=['|案例|Gold|命中 v1|命中 v2|命中 v3|F1 v1|F1 v2|F1 v3|','|---|---:|---:|---:|---:|---:|---:|---:|']
    for rows in zip(*output):
        assert len({(x['case'],x['gold']) for x in rows})==1
        report.append('|'+ '|'.join([rows[0]['case'],rows[0]['gold']]+[x[k] for k in ['aligned','aligned_F1'] for x in rows])+'|')
    (folder/'table.md').write_text('\n'.join(report)+'\n')
    print('\n'.join(report))
if __name__=='__main__':run()
