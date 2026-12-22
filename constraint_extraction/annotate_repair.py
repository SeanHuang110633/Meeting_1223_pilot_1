from inspect_repairs import *
def register():
    judgments={}
    for line in m.read(m.D/'repair_review.tsv').splitlines():
        if not line:continue
        keys,state,reason=line.split(maxsplit=2)
        for key in keys.split(','):
            assert key not in judgments and state in ('pass','fail','pending')
            g,e=newgraph(*key.split('/'))
            assert g and not e,(key,e)
            judgments[key]=dict(status=state,reason=reason)
    write(F/'judgments.json',judgments)
    for k in read(F/'manifest.json'):
        if (F/k/'raw.txt').exists() and k not in judgments:
            g,e=newgraph(*k.split('/'))
            if not e:print(k);show(g)
if __name__=='__main__':register()
