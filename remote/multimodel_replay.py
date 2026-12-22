"""Offline only. No model responses are synthesized."""
import csv
import json
import socket
import sys
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from remote import pilot as p, replay, replay_json, match_compat
from remote.multimodel_runner import MODELS, root, mapping as old_mapping

MODELS = list(MODELS)[:2]
BASE = 'c2ffac78081e251cf5ec237fdc81f37c14955b8e'


def snapshots():
    return {f.as_posix():p.sha(f) for m in MODELS for d in (root(m),Path('results')/root(m).name)
            for f in sorted(d.rglob('*')) if f.is_file()}


def audit_event(event,args):
    if event.startswith('socket.') or event=='urllib.Request':
        raise RuntimeError('network forbidden')


def main():
    sys.addaudithook(audit_event)
    before = snapshots()
    specs = p.check()
    for model in MODELS:
        old = root(model)
        dest = old.with_name(old.name+'_match_replay')
        dest.mkdir(exist_ok=False)
        p.dump(dest/'before.json',before)
        public = Path('results')/dest.name
        public.mkdir()
        class Archive(replay.Archive):
            pass
        def run(where, mapping):
            with patch.object(replay,'OLD',old), patch.multiple(
                p,Queue=Archive,MODEL=model,api=replay.deny,execute=replay.deny,
                parse_response=replay_json.parse,mapping=mapping):
                return p.run(where).jobs
        jobs = run(dest/'control',old_mapping)
        baseline = replay.rows(old/'auto_detail.csv')
        replay.require(replay.rows(dest/'control/auto_detail.csv')==baseline,'control mismatch')
        for f in old.glob('P*/*/G*/evaluation.json'):
            replay.require(p.read(f)==p.read(dest/'control'/f.relative_to(old)),f)
        jobs = run(dest/'fixed',match_compat.mapping)
        p.dump(dest/'jobs.json',jobs)
        differences=[]
        for row in baseline:
            rel=Path(row['case'],row['start'],row['arm'])
            folder=dest/'fixed'/rel
            missing=[j for j in jobs if Path(j['source']).parent==rel and not j['complete']]
            new_state='NEEDS_RERUN' if missing else replay.state(folder)
            trigger=p.read(folder/'decision.json')['trigger']
            differences.append(dict(case_id=row['case'],start_id=row['start'],arm=row['arm'],
                old_state=row['state'],new_state=new_state,old_trigger=row['trigger'],
                new_trigger=trigger,stage=','.join(j['stage'] for j in missing),
                jobs=','.join(j['job'] for j in missing),minimum_calls=len(missing),
                reason='changed_or_missing_request' if missing else 'reused_or_keep_original'))
        p.csvfile(public/'differences.csv',differences)
        p.csvfile(dest/'differences.csv',differences)
        missing=[dict(j,seed=int(j['job'][:7],16),
                      old_input_sha256=p.read(old/j['source']/'request.json')['input_sha256']
                      if (old/j['source']/'request.json').exists() else '')
                 for j in jobs if not j['complete']]
        if missing:p.csvfile(public/'rerun_manifest.csv',missing)
        audit=[]
        for f in old.glob('P*/*/G*/match/raw.txt'):
            cid=f.relative_to(old).parts[0]
            keys,body=p.inputs(cid,specs[cid],[f.parent.parent/'diagram.json'])
            raw=f.read_text()
            entry=dict(source=f.parent.relative_to(old).as_posix(),raw_sha256=p.sha(f),
                       old_valid=not (f.parent/'error.json').exists())
            try:
                obj,kind=match_compat.normalize(raw,body)
                match_compat.mapping(keys,body,raw)
                entry.update(new_valid=True,kind=kind,reason='')
            except ValueError as e:
                entry.update(new_valid=False,kind='direct',reason=str(e))
            audit.append(entry)
        p.csvfile(public/'match_audit.csv',audit)
        sections=[f'# {model} 匹配包裝離線重評\n\n基準 {BASE}。新增呼叫與 token 均為 0。原始圖與原始評分唯讀，control 重現 192 筆。'
                  '\n\n僅接受單一 queries、mapping 或 matches 外層物件，或 actions 與 queries 同時存在且 actions 完全等於請求詞表。'
                  '保持查詢鍵、值域與重複鍵驗證。無前綴的數字鍵不補 Q，不選取多個可能答案。'
                  '\n\n沿用請求全文及雜湊、匹配圖、修正證據與起始圖皆一致才採用回覆。缺少回覆時列 NEEDS_RERUN。'
                  '公開清單的 input_sha256 以本機 exchange 檔案位元組計算，job 對應 fixed/exchange 下的請求。'
                  '\n\n修正後可能新增匹配工作，清單呼叫數是目前確定的下界，每個新修正另可能需一次匹配，禁止把它當實測值。']
        sections.append(f"\n原匹配成功 {sum(x['old_valid'] for x in audit)}/{len(audit)}，新解析成功 {sum(x['new_valid'] for x in audit)}/{len(audit)}。"
                        f"救回 {sum(x['new_valid'] and not x['old_valid'] for x in audit)}。類別 {dict(Counter(x['kind'] for x in audit))}。")
        sections.append('\n|圖類|組別|版本|N|通過|違反|格式無效|待判|待重跑|觸發|\n|---|---|---|---:|---:|---:|---:|---:|---:|---:|')
        for label,natural in [('自然',True),('控制',False),('合計',None)]:
            for arm in p.ARMS:
                selected=[x for x in differences if x['arm']==arm and
                          (natural is None or x['start_id'].startswith('natural')==natural)]
                paired=[x for x in selected if x['new_state']!='NEEDS_RERUN']
                for name,side,rs in [('v1','old',selected),('replay','new',selected),
                                     ('配對前','old',paired),('配對後','new',paired)]:
                    c=Counter(x[side+'_state'] for x in rs)
                    values=[label,arm,name,len(rs),*[c[k] for k in ('pass','failed','invalid','pending','NEEDS_RERUN')],
                            sum(str(x[side+'_trigger'])=='True' for x in rs)]
                    sections.append('|'+'|'.join(map(str,values))+'|')
        affected=[x for x in differences if x['new_state']=='NEEDS_RERUN']
        sections.append(f"\n待重跑 {len(affected)} 個組合、{len({(x['case_id'],x['start_id']) for x in affected})} 個起始圖 ID、"
                        f"{len(missing)} 個目前確定工作。新修正後衍生匹配尚未知。")
        sections.append('\n匹配恢復不保證語意正確，待判仍需人工覆核。DeepSeek 的思考截斷與多區塊等非外層包裝失敗保持原狀。'
                        '歷史 token 不算本次成本。全新規則只套本次 replay，既有三模型實驗及 Luna 不改。')
        (public/'report.md').write_text('\n'.join(sections)+'\n',encoding='utf8',newline='\n')
        replay.require(before==snapshots(),'original modified')
        p.dump(dest/'after.json',snapshots())
        print(model,Counter(x['kind'] for x in audit),len(affected),len(missing),
              Counter((x['arm'],x['new_state']) for x in differences))


if __name__=='__main__':
    main()
