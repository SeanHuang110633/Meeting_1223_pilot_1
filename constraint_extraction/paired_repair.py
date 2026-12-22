from compare_repair import *
def run():
    with (F/'seven_groups.csv').open(encoding='utf-8-sig') as f: data=list(csv.DictReader(f))
    assert len(data)==630
    records={(r['case'],r['start'],r['arm']):r for r in data}
    assert len(records)==630
    diffs=[]
    for a in arms:
        for b in arms:
            if a==b:continue
            counts=Counter()
            for c in m.cases:
                for n in starts:
                    x,y=records[c,n,a],records[c,n,b]
                    counts[x['after'],y['after']]+=1
            diffs.append(dict(first=a,second=b,both_correct=counts['True','True'],first_only=counts['True','False'],second_only=counts['False','True'],both_wrong=counts['False','False']))
    savecsv('paired.csv',diffs)
    for d in diffs:
        if d['first']=='G3-D':print(d)
    for row in data:
        if row['after']=='False' and row['before']=='True':print('lost',row['case'],row['start'],row['arm'])
    both=[(c,n) for c in m.cases for n in starts if all(records[c,n,'G3-'+a]['call']=='True' for a in 'ABD')]
    print('shared calls',len(both),{a:sum(records[c,n,a]['after']=='True' for c,n in both) for a in arms})
if __name__=='__main__':run()
