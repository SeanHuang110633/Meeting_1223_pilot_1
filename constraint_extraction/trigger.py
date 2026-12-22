from constraint_rules import compile_rule
from vote import out,m
from stability import v
import sys,csv,json,re
from collections import Counter
D=m.D.parent
sys.path.insert(0,str(D/'tools'))
import activity as act
dest=out.parent/'trigger'
def read(p):return m.load(m.read(p))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1))
starts=['gold','equivalent','defect','natural_1','natural_2','natural_3']
early=read(D/'runs/semantic_policy_v2/comparison.json')
def home(i):return D if i<=3 else D/('validation_v1' if i<=8 else 'validation_v2')
def batch(i):return D/'runs'/('pilot_20261217_luna' if i<=3 else home(i).name+'_luna')
def ref(c,n):
    i=int(c[1:])
    if not n.startswith('natural'):return n=='defect','approved control'
    if i<=3:return i==3,'prior discussion + AI review'
    path=batch(i)/('ai_review/detail.csv' if i<=8 else 'human_detail.csv')
    with path.open(encoding='utf-8-sig') as f:
        row,=[x for x in csv.DictReader(f) if x['case']==c and x['start']==n and x['arm']=='G1']
    state=row['review' if i<=8 else 'state']
    assert state in ['invalid','failed','pass']
    return state!='pass','AI review' if i<=8 else 'mixed review'
def replay(c,n):
    i=int(c[1:]);p=batch(i)/c/n/('G1_keep' if i<=3 else 'G1')
    graph=read(p/'diagram.json')
    spec=read(home(i)/'cases'/c/'spec.json')
    old=early['rows'][str(p.relative_to(D)/'evaluation.json')] if i<=3 else read(p/'evaluation.json')
    errors=act.validate(graph)
    assert errors==old['format_errors']
    if errors:return errors,{},[]
    aliases=spec['aliases']
    for a in old['action_matches'].values():
        if a['match']:aliases[a['match']].append(a['label'])
    policy=(early['policy'] if i<=3 else read(home(i)/'policy.json'))[c].copy()
    if i==4:policy['ordered_actions']={'Arrange and conduct interview':['schedule','conduct']}
    if i==4:aliases.update(schedule=['Schedule interview'],conduct=['Conduct interview'],email=['Send negative email'])
    if i==5:aliases['receive']=['Receive loan application']
    if i==6:
        policy['ordered_actions']={'Add image description and upload image':['desc','upload']}
        aliases['error']=['Report upload error']
    if i==8:aliases['get']+=['Obtain letter','Obtain the letter']
    if i==11:aliases['c'].append('Enter required processing date from SLA into invoice entry form')
    if i==13:
        aliases['a']+=['Provide Flickr userdata','Provide Flickr userdata again']
        aliases['login']=['Log in to Flickr']
    if i in (7,8):
        var,after,action=('accepted','ship','check') if i==7 else ('member','get','membership')
        aliases[action]=[]
        for node in graph['nodes']:
            if node['type']=='decision' and any(e['source']==node['id'] and var in e['guard'] for e in graph['edges']):
                policy['decision_action']=dict(label=node['label'],variable=var,after=after,action=action);break
    spec.update(policy=policy,rules=[])
    result=act.score_valid(graph,spec,aliases,{})
    return [],result['simulations'],spec['scenarios']
goldids=['formal accuracy approve pay','order invoice ship payment','enter sheet review pay','cv schedule conduct','receive risk credit assess pack reject send','desc upload','pr po ship check notify pay','write get membership second fee card','a b c d e','a b c d e','a b c','a b c','a','a b','a b c d e f g h']
alts=['review purchase invoice|ensure invoice accuracy|approve purchase invoice|trigger payment','','|||pay out expenses','review incoming cv||','|||assess applicant eligibility|||','','create p.r.|submit p.o.||check shipment status||','|obtain letter||||','', 'gather|check|retrieve|record|order','||enter processing date into invoice entry form','verify amount||','provide userdata for flickr','','']
def rules(c):
    i=int(c[1:])-1
    g=read(v.folder/c/'gold.json')
    ids=goldids[i].split()
    assert len(ids)==len(g['activities'])
    names={a['label'].lower():k for a,k in zip(g['activities'],ids)}
    names.update({x:k for x,k in zip(alts[i].split('|'),ids) if x})
    names.update({'send negative email':'email','try again':'retry','occur error':'error','low inventory':'low'})
    groups={'A':list(m.normalized(g))}
    for arm,mode,t in [('B','pass',2),('C','semantic',3)]:
        groups[arm]=[k for case,k,n,x in read(out/(mode+'.json')) if case==c and n>=t]
    return {arm:[compile_rule(k,names) for k in items] for arm,items in groups.items()}
if __name__=='__main__':
 for c in m.cases:
    r=rules(c)
    for n in starts:
        e,s,z=replay(c,n)
        for sid,sim in s.items():
            if sim['unmapped_actions'] or sim['unknown'] or sim['deadlocks']:print(c,n,sid,sim['unmapped_actions'],sim['unknown'])
        if c in ['P07','P08'] and n=='gold':print(c,[a['complete_paths'] for a in s.values()])
