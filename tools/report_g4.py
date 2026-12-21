from repair_compare import batch,source,root,read,save
import csv,io

def status(ev):
    if ev['format_errors']:return '無效'
    keys={r['status'] for r in ev['requirements']}
    if 'violated' in keys:return '違規'
    if 'pending' in keys:return '待判'
    return '通過'

def report():
    rows=read(root/'runs/semantic_policy_v2/comparison.json')['rows']
    results=read(batch/'G4.json')
    table=[]
    for row in results:
        cid,name=row['case'],row['start']
        folder=batch/cid/name
        base=source/cid/name
        scores=[status(rows[str((base/arm/'evaluation.json').relative_to(root))]) for arm in ['G1_keep','G2_generic','G3_evidence']]
        if (folder/'G3/evaluation.json').exists():scores[2]=status(read(folder/'G3/evaluation.json'))
        ev=read(folder/'G4/evaluation.json')
        trigger=read(folder/'G4/decision.json')['trigger']
        changed=read(folder/'G4/diagram.json')!=read(base/'G1_keep/diagram.json')
        repeats=any(s['repeated_decisions'] for s in ev.get('simulations',{}).values())
        table.append([cid,name,*scores,status(ev),int(trigger),int(changed),int(repeats)])
    assert len(table)==18
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator="\n")
    w.writerow(['case','start','G1','G2','G3','G4','G4_trigger','G4_json_changed','G4_repeated_guard'])
    w.writerows(table)
    save(batch/'comparison.csv',buf.getvalue())
    for r in table:print(*r)

if __name__=='__main__':report()
