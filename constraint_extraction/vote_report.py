from audit_vote import *
from stability import v
groups={
'衍生或較弱':[6,16,17,21,23,36,40,43,47,48,54,83,101,117,128,133,137,149],
'原文支持的替代表達':[15,22,52,62,77,102,104,115,116,118,124,174,175],
'需裁決':[61],
'結構或自我引用':[12,173],
'將狀態或決策當活動':[25,27,29,55,57,69,72],
'條件、方向或作用域不同':[3,18,19,41,63,65,68,70,75,76,81,82,84,109,111,114,135,150,152,156,158,162,164,171],
'原文未充分支持':[4,5,11,31,129,138,139,144,145,146,147,159,160,168,169]}
tags={i:k for k,group in groups.items() for i in group}
rows=score('semantic')
assert set(tags)=={j for j,r in enumerate(rows) if not r[-1]}
def write(name,header,seq):
    with (out/name).open('w',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(seq)
def measures(label,g,p,t):
    return [label,g,p,t,p-t,g-t,*[f'{x:.1%}' for x in (t/p,t/g,2*t/(p+g))]]
metrics=[]
for valid in [False,True]:
    r=[a for a in R.values() if not valid or a['passed']]
    metrics.append(measures('single-pass' if valid else 'single',360,sum(a['pred'] for a in r),sum(a['aligned'] for a in r)))
def count(mode,t,c=None):
    pool=[(a,i) for a,k,n,x,i in score(mode) if n>=t and (not c or a==c)]
    return len(pool),len(set((a,i) for a,i in pool if i))
for mode in ['exact','semantic','pass']:
    for t in range(1,4):metrics.append(measures(mode+str(t),120,*count(mode,t)))
for a in metrics:print(*a)
write('metrics.csv','方法 Gold 預測 命中 未配對預測 未命中Gold P R F1',metrics)
extras=[]
for j,(c,k,n,x,i) in enumerate(rows):
    if i:continue
    extras.append([j,c,brief(k),tags[j],n,len(x),len(set(r for r,b in x if R[r+'/'+c]['passed'])),str(x)])
write('extras.csv','編號 案例 限制 AI初判 票數 原始次數 合格票 來源',extras)
for tag in groups:
    a=[x for x in extras if x[3]==tag]
    print(tag,len(a),sum(x[5] for x in a),sum(x[4]>=2 for x in a),sum(x[6]>=2 for x in a))
missing=[];cases=[]
for c in m.cases:
    g=m.load(m.read(v.folder/c/'gold.json'))
    for k,ids in m.normalized(g).items():
        if not any(c==a and i in ids for a,_,_,_,i in rows):missing.append([c,ids[0],brief(k),k[0]])
    cases.append(measures(c,len(g['constraints']),*count('pass',2,c)))
    print(*cases[-1])
write('never.csv','案例 ID 限制 模板',missing)
write('cases.csv','案例 Gold 預測 命中 未配對預測 未命中Gold P R F1',cases)
print(Counter(x[-1] for x in missing))
