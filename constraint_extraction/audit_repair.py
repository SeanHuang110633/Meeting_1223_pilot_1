from inspect_repairs import *
import re
def audit():
    seen=set();dirs=set();rows=[]
    for k,digest in read(F/'manifest.json').items():
        f=F/k
        assert hashlib.sha256((f/'input.txt').read_bytes()).hexdigest()==digest
        if not (f/'raw.txt').exists():continue
        logs=sorted(f.glob('cli*.log'))
        log=m.read(logs[-1])
        assert 'model: gpt-5.6-luna' in log and 'reasoning effort: low' in log and 'sandbox: read-only' in log
        assert not re.search(r'^(exec$|tool )',log,re.M)
        sid=re.search('^session id: (.*)',log,re.M)[1]
        tmp=re.search('^workdir: (.*)',log,re.M)[1]
        assert sid not in seen and tmp not in dirs
        seen.add(sid);dirs.add(tmp)
        g,e=newgraph(*k.split('/'))
        if g:
            write(f/'diagram.json',g)
            act.portable_svg(g,f/'diagram.svg')
        issue_status='ok'
        try:check_issues(act.parse_response(m.read(f/'raw.txt')),read(origin(*k.split('/')[:2])/'diagram.json'))
        except Exception as ex:issue_status=str(ex)
        rows.append(dict(key=k,issue_status=issue_status,session=sid,attempts=len(logs),sha256=hashlib.sha256((f/'raw.txt').read_bytes()).hexdigest(),errors=e))
    write(F/'audit.json',rows)
    print(len(rows),'unique sessions',sum(x['attempts']-1 for x in rows),'restarts')
    for r in rows:
        if r['errors']:print(r['key'],r['errors'])
if __name__=='__main__':audit()
