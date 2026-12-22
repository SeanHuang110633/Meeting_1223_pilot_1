from remote.g3_001 import *
from collections import Counter
import csv as csv_module
import io
DEST=Path('results/g3_001')
def report():
    old=rows(D/'scores.csv')
    summary=[]
    usage=[]
    for r in RECORDS:
        f=OUT/r['model']/r['case']/r['start']
        find=lambda arm: next(x for x in old if x['model']==r['model'] and x['case']==r['case'] and x['start']==r['start'] and x['arm']==arm)
        ev=p.read(f/'evaluation.json') if (f/'evaluation.json').exists() else None
        before=find('G3')['integrated']
        after=ev['state'] if ev else 'INCOMPLETE'
        change=('unresolved' if after in ('INCOMPLETE','pending') or before=='pending'
                else 'unchanged' if before==after else 'fixed' if after=='pass'
                else 'regressed' if before=='pass' else 'changed_failure')
        summary.append(dict(model=r['model'],case=r['case'],start=r['start'],
                            g1=find('G1')['integrated'],before=before,after=after,change=change,
                            layer=ev['layer'] if ev else '',reason=r['reason']))
        for stage in ('repair','match'):
            if not (f/stage/'response.json').exists():continue
            response=p.read(f/stage/'response.json')
            req=p.read(f/stage/'request.json')
            usage.append(dict(model=r['model'],case=r['case'],start=r['start'],stage=stage,
                cached=(f/stage/'cache.json').exists(),seed=req['options']['seed'],
                input_sha256=digest(req['messages'][0]['content']),
                response_sha256=p.sha(f/stage/'response.json'),
                **{k:response.get(k,0) for k in ('prompt_eval_count','eval_count','total_duration','done_reason')}))
    DEST.mkdir(exist_ok=True)
    for path, data in ((DEST/'comparison.csv',summary),(DEST/'usage.csv',usage)):
        buf=io.StringIO()
        writer=csv_module.DictWriter(buf,list(data[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(data)
        path.write_text('\ufeff'+buf.getvalue(),encoding='utf8',newline='\n')
    from remote.multimodel_report import grams
    import re
    banned=re.compile(r'@|private_sources|blind_key|\b[a-z]:[\\/]|sk-[a-z0-9]{15}|<script|javascript:',re.I)
    source=set().union(*(grams(f.read_text()) for f in Path('private_sources').glob('P*/*.txt')))
    excluded=[]
    for f in OUT.glob('*/*/*/*'):
        if f.name not in ('diagram.json','diagram.svg','evaluation.json','evidence.json'):continue
        if banned.search(f.read_text()) or grams(f.read_text())&source:
            excluded.append(f.relative_to(OUT).as_posix())
            continue
        target=DEST/'review'/f.relative_to(OUT)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(f.read_bytes().replace(b'\r\n',b'\n'))
    lines=['# G3-001 結果','', '交接 d68f5ec，僅 33 筆白名單。原請求逐字重建相符後僅替換證據。使用原模型、seed、參數及隔離 user message。原 G3 對照為 scores.csv integrated，另列 G1。無效輸出保持原狀。未完成不計成功或失敗。', '',
    '|模型|案例|筆數|修好|改壞|未變|待判|失敗類別改變|',
    '|---|---|---:|---:|---:|---:|---:|---:|']
    for model in sorted({x['model'] for x in summary}):
        for cid in sorted({x['case'] for x in summary if x['model']==model}):
            selected=[x for x in summary if x['model']==model and x['case']==cid]
            c=Counter(x['change'] for x in selected)
            lines.append('|'+ '|'.join(map(str,[model,cid,len(selected),*[c[k] for k in ('fixed','regressed','unchanged','unresolved','changed_failure')]]))+'|')
    new=[x for x in usage if not x['cached']]
    attempts=list(OUT.rglob('attempt.json'))
    retry=OUT/'qwen3/P07/natural_3/repair/retry_1'
    first_missing=(retry/'attempt.json').exists() and (retry/'response.json').exists()
    pending_attempts=[x for x in attempts if not (x.parent/'response.json').exists()]
    lines+=['',f"完成 {sum(x['after']!='INCOMPLETE' for x in summary)}/33 筆評估。已記錄修圖呼叫嘗試 {sum(x.parent.name=='repair' for x in attempts)+int(first_missing)} 次、匹配呼叫嘗試 {sum(x.parent.name=='match' for x in attempts)} 次，合計 {len(attempts)} 次；收到 {len(new)} 份新回覆，首次請求無回覆 {int(first_missing)} 次（是否到達服務端無法證實），另沿用 {len(usage)-len(new)} 份完全相同請求的快取。",
    f"新增輸入 {sum(x['prompt_eval_count'] for x in new)}、輸出 {sum(x['eval_count'] for x in new)} tokens。截斷 {sum(x['done_reason']=='length' for x in usage)}。結果狀態 {dict(Counter(x['after'] for x in summary))}。",
    '','修好為原先非通過而新通過，改壞為原通過而新非通過。任一端 pending 列待判，invalid 與 failed 互換列失敗類別改變，不當作改善。未取得回覆的工作維持 INCOMPLETE，不計入通過或失敗。人工覆核仍需考慮樣本小、模型格式失敗及思考額度。圖形可能無 SVG，全部 JSON 保留於本機。','',
    '仍未完成請求：',
    *['- '+x.relative_to(OUT).as_posix() for x in pending_attempts], '',
    '公開排除以下來源重合或敏感字串檔案，其原始資料留在本機。',*['- '+x for x in excluded]]
    (DEST/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')
    print(Counter(x['after'] for x in summary),len(new))
if __name__=='__main__':report()
