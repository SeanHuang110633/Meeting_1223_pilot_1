"""Generate a blinded offline review with disjoint source processes."""
from pathlib import Path
import hashlib, json, random, sys, subprocess, csv
here=Path(__file__).resolve().parent
repo=Path(sys.argv[1])
commit=json.loads((here.parents[1]/'source_manifest.json').read_text())['commit']
assert subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()==commit
rng=random.Random(1219)
cases={}
for line in (here/'queries.txt').read_text().splitlines():
    cid,*queries=line.split('|')
    path='Dataset/PAGED_Dataset/Acitivty_Diagrams/'+cid+'.txt'
    raw=subprocess.check_output(['git','-C',repo,'show',commit+':'+path])
    actions=list(dict.fromkeys(r[1].strip('; ') for r in csv.reader(raw.decode().splitlines()) if len(r)>2 and r[2]=='entity'))
    assert len(set(queries))==12 and len(actions)>=4 and cid not in cases
    rng.shuffle(queries)
    cases[cid]=dict(path=path,source_sha256=hashlib.sha256(raw).hexdigest(),actions=actions,queries=queries)
ids=list(cases)
rng.shuffle(ids)
assert len(ids)==10
data=dict(commit=commit,cases=cases,dev=ids[:7],test=ids[7:])
s=json.dumps(data,ensure_ascii=False,indent=2)
key=hashlib.sha256(s.encode()).hexdigest()
(here/'data.json').write_text(s)
(here/'review.html').write_text((here/'review.template').read_text().replace('DATA_HERE',s.replace('<','\\u003c')).replace('HASH_HERE',key))
print(ids[:7],ids[7:],key)
