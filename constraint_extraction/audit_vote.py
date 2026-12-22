from vote import *
R=m.load(m.read(root/'matches.json'))
def score(mode):
    rows=[]
    for c,k,n,items in m.load(m.read(out/(mode+'.json'))):
        ids={a for r,i in items for a,b in R[r+'/'+c]['matches'] if b==i}
        assert len(ids)<=1
        rows.append((c,k,n,items,next(iter(ids),'')))
    return rows
def brief(k):
    t,a,_,g,s=k
    return t+'('+','.join(a)+')'+('' if g=='true' else '['+g+']')+('' if s=='case' else s)
if __name__=='__main__':
    for mode in ['exact','semantic','pass']:
        rows=score(mode)
        for threshold in [1,2,3]:
            pred=[(c,i) for c,k,n,x,i in rows if n>=threshold]
            tp=len(set((c,i) for c,i in pred if i))
            print(mode,threshold,len(pred),tp,*[round(100*a,1) for a in (tp/len(pred),tp/120,2*tp/(len(pred)+120))])
    for j,(c,k,n,items,i) in enumerate(score('semantic')):
        if not i:print(j,c,n,len(items),brief(k))
