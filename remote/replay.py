"""Run from repository root with python -X utf8 -m remote.replay."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from remote import pilot as p, replay_json

BASE = 'cadcd563c023ed6749fc483284ba51fdec06e5e7'
OLD = Path('runs/remote_gemma4_12b_v1')
OUT = OLD.with_name(OLD.name + '_replay')
PUBLIC = Path('results') / OUT.name


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def snapshot():
    return {f.as_posix(): p.sha(f) for root in (OLD, Path('results') / OLD.name)
            for f in sorted(root.rglob('*')) if f.is_file()}


def deny(*args):
    raise RuntimeError('Offline replay only')


def guard(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo', 'socket.sendto', 'urllib.Request'):
        deny()


def rows(file):
    with file.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def compatible(old, new, text):
    return old is not None and old == text and digest(old) == new


class Archive(p.Queue):
    def ask(self, folder, stage, text):
        rel = folder.relative_to(self.path)
        key = (rel / stage).as_posix()
        job = digest(key)[:16]
        original = OLD / rel / stage
        request = original / 'request.json'
        prior = p.read(request)['prompt'] if request.exists() else None
        allowed = compatible(prior, digest(text), text)
        if stage == 'match':
            allowed &= p.read(folder/'diagram.json') == p.read(original.parent/'diagram.json')
        if stage == 'repair':
            allowed &= p.read(folder.parent/'G1/diagram.json') == p.read(original.parent.parent/'G1/diagram.json')
            allowed &= p.read(folder/'decision.json') == p.read(original.parent/'decision.json')
        if allowed:
            p.save(self.path/'exchange'/(job+'.out'), (original/'raw.txt').read_text())
        return super().ask(folder, stage, text)


def offline(path, fixed):
    def mapping(keys, body, raw):
        return original(keys, body, replay_json.payload(raw))

    original = p.mapping
    with patch.multiple(p, api=deny, execute=deny, Queue=Archive,
                        mapping=mapping if fixed else original,
                        parse_response=replay_json.parse if fixed else p.parse_response):
        return p.run(path).jobs


def state(folder):
    # Mirror pilot.report for partial batches, where no blind key can be issued.
    ev = p.read(folder/'evaluation.json')
    if (folder/'critique/error.json').exists() and not p.read(folder/'decision.json')['trigger']:
        return 'pending'
    if ev['format_errors']:
        return 'invalid'
    vals = {x['id']: x['status'] for x in ev['requirements']}
    if 'violated' in vals.values() or ev.get('decision_violations'):
        return 'failed'
    return 'pass' if vals and set(vals.values()) <= {'met','supported_on_tested_paths'} else 'pending'


def main():
    require(sys.flags.utf8_mode and not sys.flags.optimize, 'use -X utf8')
    sys.addaudithook(guard)
    before = snapshot()
    OUT.mkdir(exist_ok=False)
    p.dump(OUT/'before.json', before)
    usage = rows(OLD/'usage.csv')
    require(len(usage) == len({x['job'] for x in usage}) == 226, 'usage')
    for x in usage:
        f = OLD/'exchange'/x['job']
        b = OLD/x['source']
        require(p.sha(f) == x['input_sha256'] and f.read_text() == p.read(b/'request.json')['prompt']
                and f.with_suffix('.out').read_text() == (b/'raw.txt').read_text()
                == p.read(f.with_suffix('.json'))['message']['content'], x['job'])
    control = OUT/'control'
    baseline = offline(control, False)
    require(len(baseline) == 226 and all(x['complete'] for x in baseline), 'baseline jobs')
    detail = rows(OLD/'auto_detail.csv')
    require(rows(control/'auto_detail.csv') == detail and len(detail)==192, 'control')
    for f in OLD.glob('P*/*/G*/evaluation.json'):
        for item in [f, f.parent/'decision.json', f.parent/'diagram.json']:
            require(p.read(item)==p.read(control/item.relative_to(OLD)), item)
        require(state(f.parent)==next(x['state'] for x in detail if f.parent==OLD/x['case']/x['start']/x['arm']), f)
    jobs = offline(OUT/'fixed', True)
    p.dump(OUT/'jobs.json',jobs)
    after = snapshot()
    p.dump(OUT/'after.json',after)
    require(before==after, 'v1 changed')
    print(len(before), len(jobs), [x['source'] for x in jobs if not x['complete']])
    print(Counter(f.parent.name for f in (OUT/'fixed').rglob('error.json')))


def summarize():
    fixed = OUT/'fixed'
    jobs = {x['source']:x for x in p.read(OUT/'jobs.json')}
    usage = {x['source']:x for x in rows(OLD/'usage.csv')}
    specs = p.check()
    trace = []
    for key in sorted(usage.keys() | jobs.keys()):
        old, new = usage.get(key), jobs.get(key)
        stage = Path(key).name
        raw = OLD/key/'raw.txt'
        prior = current = 'missing'
        if old:
            text = raw.read_text()
            prior = 'invalid' if (raw.parent/'error.json').exists() else 'ok'
            if stage == 'match':
                cid = Path(key).parts[0]
                keys, body = p.inputs(cid, specs[cid], [raw.parent.parent/'diagram.json'])
                p.mapping(keys, body, replay_json.payload(text))
                current = 'ok'
            else:
                try:
                    obj = replay_json.parse(text)
                    require(obj == p.parse_response(text), key)
                    current = 'invalid' if (fixed/key/'error.json').exists() else 'ok'
                except json.JSONDecodeError:
                    require(text.count(chr(96)*3) >= 4, key)
                    prior = current = 'invalid'
        trace.append(dict(source=key,job=digest(key)[:16],old_parse=prior,new_parse=current,
                          old_input_sha256=old['input_sha256'] if old else '',
                          new_input_sha256=new['input_sha256'] if new else '',
                          raw_sha256=p.sha(raw) if old else '',reused=bool(new and new['complete'])))
    require(len(trace)==233 and sum(x['reused'] for x in trace)==224, 'trace')
    manifest = []
    for row in rows(OLD/'auto_detail.csv'):
        cid,start,arm = (row[k] for k in ('case','start','arm'))
        rel = Path(cid,start,arm)
        folder = fixed/rel
        trigger = p.read(folder/'decision.json')['trigger']
        old_trigger = row['trigger']=='True'
        items = [x for x in trace if Path(x['source']).parent==rel]
        missing = [x for x in items if x['new_input_sha256'] and not x['reused']]
        errors = [Path(x['source']).name for x in items if x['new_parse']=='invalid' and x['reused']]
        result = 'NEEDS_RERUN' if missing else state(folder)
        require(not missing or (len(missing)==1 and missing[0]['source']==(rel/'repair').as_posix()
                                and not (folder/'evaluation.json').exists()),rel)
        category = ('D' if old_trigger else 'B') if missing else (
            'C' if old_trigger and not trigger else 'E' if errors else 'A')
        reason = {'A':'offline','B':'new_violation','C':'keep_original',
                  'D':'changed_evidence','E':'multiple_blocks'}[category]
        request = missing[0] if missing else {}
        manifest.append(dict(case_id=cid,start_id=start,arm=arm,old_state=row['state'],
            new_state=result,old_trigger=old_trigger,new_trigger=trigger,category=category,
            rerun_stage='repair' if missing else '',reason=reason,invalid_stage=','.join(errors),
            can_reuse=not missing and category!='C',estimated_calls=len(missing),
            job=request.get('job',''),seed=int(request['job'][:7],16) if missing else '',
            old_input_sha256=request.get('old_input_sha256',''),
            new_input_sha256=request.get('new_input_sha256',''),
            upstream_match=jobs.get((rel.parent/'G1/match').as_posix(),{}).get('job',''),
            evaluation_changed='unknown' if missing else p.read(folder/'evaluation.json')!=p.read(OLD/rel/'evaluation.json')))
    require(len({(r['case_id'],r['start_id'],r['arm']) for r in manifest})==192,'coverage')
    pending = [x for x in manifest if x['estimated_calls']]
    require(len(pending)==len({x['job'] for x in pending})==8,'reruns')
    require(snapshot()==p.read(OUT/'before.json'),'changed v1')
    PUBLIC.mkdir(exist_ok=True)
    for root in (OUT,PUBLIC):
        p.csvfile(root/'rerun_manifest.csv',manifest)
        p.csvfile(root/'response_audit.csv',trace)
    print(Counter(x['category'] for x in manifest))
    print(Counter((x['arm'],x['new_state']) for x in manifest))
    print(Counter((x['case_id'],x['arm']) for x in manifest if x['new_state']!=x['old_state']))
    print([sum(int(x[k]) for key,x in usage.items() if jobs.get(key,{}).get('complete')) for k in ['prompt_eval_count','eval_count']])
    return manifest

def report(data):
    lines = ["""# Gemma 4 12B 離線解析重評

基準 cadcd563c023ed6749fc483284ba51fdec06e5e7。192 筆中 184 筆完成離線評分，8 筆等待新回覆。本表不是完成重跑後的正式結果。

## 解析與驗證

v1 的匹配器將 Markdown 直接交給 json.loads。共用解析層只接受完整 JSON 或單一無標記、json 圍欄，忽略外層空白及單一 BOM。保留內文，匹配仍拒絕重複鍵、錯誤查詢與非法值。拒絕解說、其他語言及多區塊，因無法唯一決定答案。未補欄位或更動評分。

|階段|v1 可解析|重評可解析|說明|
|---|---:|---:|---|
|生成|24/24|24/24|解析不代表圖合法|
|匹配|0/58 (0%)|58/58 (100%)|原回覆逐筆驗證，57 筆實際沿用|
|批評|38/48 (79.17%)|38/48 (79.17%)|10 筆均有兩個圍欄區塊|
|修正|94/96|94/96|2 筆均有三個圍欄區塊|

舊批評與修正解析器本已處理單一圍欄。12 筆多區塊仍依原規則記錄錯誤，保留批評失敗時的既有觸發與待判邏輯，不因失敗要求重抽。response_audit.csv 的 new_parse 針對原始回覆，reused 才表示新版是否使用。新工作尚無回覆。圖形合法性另見清單狀態。

## 統計

各列分母 N 為相應樣本數，已評包含違反、格式無效及待判。等待重跑不進入四種評分，觸發數包含已決定但待執行的工作。配對只保留兩版皆有評分的相同鍵。自然圖每組 24 筆，控制圖每組 24 筆。合計僅作核對，P01–03 開發、P04–07 驗證、P08 歧義應分開解讀。

|類別|組別|版本|N|已評|通過|違反|格式無效|待判|待重跑|觸發|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"""]
    for label, natural in [('自然',True),('控制',False),('全體',None)]:
        for arm in p.ARMS + ['合計']:
            group = [x for x in data if (arm=='合計' or x['arm']==arm) and
                     (natural is None or x['start_id'].startswith('natural')==natural)]
            paired = [x for x in group if not x['estimated_calls']]
            for name, side, subset in [('v1','old',group),('重評','new',group),
                                       ('配對前','old',paired),('配對後','new',paired)]:
                count = Counter(x[side+'_state'] for x in subset)
                values = [label,arm,name,len(subset),len(subset)-count['NEEDS_RERUN'],
                          *[count[k] for k in ('pass','failed','invalid','pending','NEEDS_RERUN')],
                          sum(x[side+'_trigger'] for x in subset)]
                lines.append('|'+ '|'.join(map(str,values))+'|')
    lines.append("""
## 案例變化與因果關係

匹配恢復後，184 筆配對中 18 筆待判轉違反，4 筆待判轉通過，其餘 162 筆狀態不變。另 8 筆原待判，現在缺少適用修正。P01、P06 有評估細節變動但分類不變，P02、P03 評估不變。下列變動全由原待判轉出。

|案例|轉通過|轉違反|轉待重跑|
|---|---:|---:|---:|""")
    for cid in p.CASES:
        changes = Counter(r['new_state'] for r in data if r['case_id']==cid and r['old_state']!=r['new_state'])
        lines.append(f"|{cid}|{changes['pass']}|{changes['failed']}|{changes['NEEDS_RERUN']}|")
    lines.append("""
## 待辦與成本

rerun_manifest.csv 每列對應一個案例、起始圖、組別。A 離線完成 172、B 新觸發 7、C 撤銷 0、D 證據改變 1、E 保留無效回覆 12、F 其他人工確認 0。E 仍按原規則評分，can_reuse 表示可沿用該回覆或其失敗紀錄。待判仍需人工覆核。

- P04 natural_1、2、3，P07 natural_1、2，P08 natural_1、3 的 G3 新增違反證據，須修正。
- P07 natural_3 的 G3 違反證據從 1 項增至 4 項，舊修正與下游匹配均排除。G2 和 G4 未取得 G3 匹配證據，請求及其依賴一致才沿用。
- 8 個不同起始圖 ID（按 G1 diagram.json 檔案 SHA-256 有 5 種內容），8 個組合，8 個獨立 repair 工作。各有固定 seed，不合併樣本。預估至少 8 次，修正後按原流程每張可能另需 0 或 1 次匹配，合計 8–16 次。後續 token 未知。新請求在本機 fixed/exchange 下按 job 查找，雜湊按磁碟位元組計算。
- 原始 226 次輸入／輸出為 311969／101654 tokens，其中沿用 224 次對應歷史 308988／100529。離線新增 0 次、0 tokens。

## 可追溯性與限制

以 python -X utf8 -m remote.replay 在具備私有封存與來源的乾淨副本執行。工具要求本機 replay 目錄尚不存在。control 重現 192 筆原評分、圖及決策。fixed 使用既有佇列與原評估器，比對原請求全文、修正決策與起始圖、匹配圖。原始 API、raw、輸入雜湊逐筆核對。缺件留空，未完成組合沒有最終評估。jobs.json 只有封存工作與缺件。封鎖 API、正式執行器及 Python 網路連線，無推論入口。before.json、after.json 涵蓋 v1 原始及公開檔案 3006 份，SHA-256 一致。

新增測試 6/6 通過，全套 37/38，僅舊 test_whole_offline_batch 的 Windows 路徑問題。共用解析器僅注入本次 replay，凍結程式及 Luna 未變。若要跨模型比較，應另審 Luna 的圍欄與多區塊處理是否一致。自動分數不能代替盲審。
""")
    for root in (OUT,PUBLIC):
        (root/'replay_report.md').write_text('\n'.join(lines), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
    report(summarize())
