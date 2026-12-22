import luna_phase4 as m
import inspect4 as view
import sys
base=m.B
folder=base.with_name('luna_phase4_v2')
def prepare():
    m.B=base
    m.freeze()
    m.B=folder
    view.B=folder
    prefix=m.read(m.D/'extract_prompt_v2_candidate.txt')
    old=m.read(m.D/'extract_prompt.txt')
    def prompt(text):
        return prefix+m.json.dumps({'description':text},ensure_ascii=False).join(['\nINPUT JSON\n',''])
    m.prompt=prompt
    m.freeze()
    for c in m.cases:
        assert m.read(folder/c/'input.txt')==m.read(base/c/'input.txt').replace(old,prefix,1)
        assert m.read(folder/c/'gold.json')==m.read(base/c/'gold.json')
if __name__=='__main__':
    prepare()
    if 'run' in sys.argv:
        with m.cf.ThreadPoolExecutor(3) as pool:list(pool.map(m.ask,m.cases))

def inspect():
    prepare()
    for c in m.cases:
        if not (folder/c/'raw.txt').exists() or (len(sys.argv)>1 and c not in sys.argv[1:]):continue
        print(c)
        g,d=view.get(c)
        view.short(g);view.short(d)
        print('strict',[(a[0],b[0]) for a,b in m.compare(g,d)['matched']])
        try:print(m.validate(d,m.read(m.D.parent/'private_sources'/c/'description.txt'))['warnings'][:3])
        except ValueError as e:print(str(e)[:150])
