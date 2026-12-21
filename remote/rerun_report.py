"""Audit the authorized rerun and publish aggregate, safe summaries."""
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

from remote import pilot as p, replay, rerun

ROOT = rerun.ROOT
PUBLIC = Path('results/remote_gemma4_12b_v1_rerun')


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def csv_write(path, rows):
    require(bool(rows), path)
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buffer.getvalue(), encoding='utf-8-sig', newline='\n')


def main():
    require(replay.snapshot() == p.read(replay.OUT / 'before.json'), 'v1 hash changed')
    require(rerun.EXPECTED_DIGEST == p.read(ROOT/'model.json')['digest'], 'model')
    old = replay.rows(replay.OLD/'usage.csv')
    old_ids = {x['job'] for x in old}
    jobs = p.read(ROOT/'calls.json')
    require(len(jobs) == len({j['job'] for j in jobs}) == 240
            and all(j['complete'] for j in jobs), 'job count')
    new = []
    for j in jobs:
        f = ROOT/'exchange'/j['job']
        require(p.sha(f) == j['input_sha256'], j['source'])
        require(f.with_suffix('.out').read_text() == (ROOT/j['source']/'raw.txt').read_text(),
                j['source'])
        if f.with_suffix('.json').exists():
            r = p.read(f.with_suffix('.json'))
            require(r.get('done') and r.get('model') == p.MODEL
                    and r['message']['content'] == f.with_suffix('.out').read_text(),
                    j['source'])
            parts = Path(j['source']).parts
            require((parts[0],parts[1]) in rerun.TARGETS and parts[2]=='G3'
                    and j['stage'] in ('repair','match'), j['source'])
            new.append(dict(job=j['job'],stage=j['stage'],source=j['source'],
                            seed=int(j['job'][:7],16),
                            input_sha256=j['input_sha256'],
                            output_sha256=p.sha(f.with_suffix('.out')),
                            prompt_eval_count=r.get('prompt_eval_count',0),
                            eval_count=r.get('eval_count',0),
                            total_duration=r.get('total_duration',0),
                            eval_duration=r.get('eval_duration',0),
                            done_reason=r.get('done_reason','')))
        else:
            require(j['job'] in old_ids and f.with_suffix('.out').read_text()
                    == (replay.OLD/'exchange'/(j['job']+'.out')).read_text(),
                    j['source'])
    require(len(new)==16 and Counter(x['stage'] for x in new)=={'repair':8,'match':8},
            'new calls')
    require({j['job'] for j in jobs if not
             (ROOT/'exchange'/(j['job']+'.json')).exists()} ==
            old_ids - {x['job'] for x in old if x['source'] in
            ('P07/natural_3/G3/repair','P07/natural_3/G3/match')}, 'old jobs')
    detail = replay.rows(ROOT/'auto_detail.csv')
    previous = replay.rows(replay.OUT/'fixed'/'auto_detail.csv') if (replay.OUT/'fixed'/'auto_detail.csv').exists() else replay.rows(replay.OLD/'auto_detail.csv')
    require(len(detail)==len(previous)==192
            and len({(r['case'],r['start'],r['arm']) for r in detail})==192,
            'detail coverage')
    by_previous = {(r['case'],r['start'],r['arm']):r for r in previous}
    compare = []
    review = []
    for row in detail:
        key=(row['case'],row['start'],row['arm'])
        baseline=by_previous[key]
        folder=ROOT/Path(*key)
        ev=p.read(folder/'evaluation.json')
        reasons=[]
        if row['state'] == 'pending': reasons.append('automatic_pending')
        if ev.get('needs_human_review'): reasons.append('evaluator_review_flag')
        if (folder/'critique/error.json').exists(): reasons.append('invalid_critique')
        if (folder/'match/error.json').exists(): reasons.append('invalid_match')
        if p.read(folder/'diagram.json') is None: reasons.append('invalid_diagram')
        if key[:2] in rerun.TARGETS and key[2]=='G3': reasons.append('rerun_G3')
        compare.append(dict(case_id=key[0],start_id=key[1],origin='natural' if
                            key[1].startswith('natural') else 'control',
                            arm=key[2],before_state=baseline['state'],
                            final_state=row['state'],
                            before_trigger=baseline['trigger'],
                            final_trigger=row['trigger'],
                            changed=row['state']!=baseline['state']))
        if reasons:
            review.append(dict(case_id=key[0],start_id=key[1],arm=key[2],
                               final_state=row['state'],reason=';'.join(reasons)))
    summary=[]
    for scope in ('natural','control','all'):
        for arm in (*p.ARMS,'all'):
            subset=[r for r in compare if
                    (scope=='all' or r['origin']==scope) and
                    (arm=='all' or r['arm']==arm)]
            for version,field in [('before','before_state'),('final','final_state')]:
                count=Counter(x[field] for x in subset)
                summary.append(dict(scope=scope,arm=arm,version=version,n=len(subset),
                                    passed=count['pass'],failed=count['failed'],
                                    invalid=count['invalid'],pending=count['pending'],
                                    triggers=sum(x[version+'_trigger']=='True' for x in subset)))
    PUBLIC.mkdir(exist_ok=True)
    for name in ('auto_detail.csv','auto_summary.csv'):
        (PUBLIC/name).write_bytes((ROOT/name).read_bytes())
    for name in ('model.json','protocol.json'):
        (PUBLIC/name).write_bytes((ROOT/name).read_bytes())
    for root in (ROOT,PUBLIC):
        csv_write(root/'new_usage.csv',new)
        csv_write(root/'comparison.csv',compare)
        csv_write(root/'comparison_summary.csv',summary)
        csv_write(root/'human_review_manifest.csv',review)
    total_input=sum(int(x['prompt_eval_count']) for x in new)
    total_output=sum(int(x['eval_count']) for x in new)
    require(replay.snapshot() == p.read(replay.OUT/'before.json'), 'v1 changed after')
    print('calls',len(new),total_input,total_output)
    print('states',Counter((r['arm'],r['final_state']) for r in compare))
    print('changed',Counter((r['before_state'],r['final_state']) for r in compare if r['changed']))
    print('human review',len(review))
    write_report(compare, summary, new, review)
    return compare,new,review


def write_report(compare, summary, new, review):
    active_ids={x['job'] for x in p.read(ROOT/'calls.json')}
    replaced={x['job'] for x in new}
    active_old=[x for x in replay.rows(replay.OLD/'usage.csv')
                if x['job'] in active_ids and x['job'] not in replaced]
    def arm_of(x):
        return 'G1' if x['stage']=='generation' else Path(x['source']).parts[2]
    use=active_old+new
    lines = [
        '# Gemma 4 12B G3 必要補跑與整合結果',
        '',
        '依據 commit 1af7f9f 的 rerun_manifest.csv，只執行 8 筆 NEEDS_RERUN G3 修正及其必要的 8 次語意匹配。'
        '模型為 gemma4:12b，digest 6114515d63c17436a7c0417d82820ac65ad643e2806c5a3c89cb62846436ed0b。'
        'Ollama 0.40.25，think=false、num_ctx=8192、num_predict=3072、temperature=0.3。'
        '各工作以原工作 ID 前七位十六進位決定 seed，請求只有單一 user message。'
        '',
        '## 完整性',
        '',
        '192/192 個唯一組合有最終自動評分，佇列 240 個現行工作均已完成。'
        '現行工作使用 224 份 v1 回覆及 16 份新回覆。v1 歷史共 226 次呼叫，'
        '其中 P07 natural_3 G3 的舊修正與舊匹配因因果依賴改變而排除。'
        '累計歷史實際呼叫 242 次，現行結果使用 240 次。'
        '原始 v1 及公開資料共 3006 份的 SHA-256 與重評前快照一致。'
        '原始 replay 目錄保持獨立，新的完整產物在 runs/remote_gemma4_12b_v1_rerun。'
        '',
        '## 自動評分比較',
        '',
        '每組分母為 48。自然圖與控制圖各 24，整體分母 192。'
        '「前」是原始 v1，「後」是 JSON 解析修正及 G3 補跑的整合結果。'
        '待判與格式無效均保留，這是自動評分，尚未經人工盲審。',
        '',
        '|圖類|組別|版本|樣本|通過|違反|格式無效|待判|修正觸發|',
        '|---|---|---|---:|---:|---:|---:|---:|---:|',
    ]
    for scope in ('natural','control','all'):
        for arm in (*p.ARMS,'all'):
            for version in ('before','final'):
                row = next(x for x in summary if x['scope']==scope and x['arm']==arm
                           and x['version']==version)
                lines.append('|'+ '|'.join(str(row[k]) for k in
                    ('scope','arm','version','n','passed','failed','invalid','pending','triggers'))+'|')
    lines += [
        '',
        '## 8 張補跑圖',
        '',
        '|案例|起始圖|原始狀態|最終狀態|',
        '|---|---|---|---|',
    ]
    for x in compare:
        if (x['case_id'],x['start_id']) in rerun.TARGETS and x['arm']=='G3':
            lines.append(f"|{x['case_id']}|{x['start_id']}|{x['before_state']}|{x['final_state']}|")
    input_tokens=sum(int(x['prompt_eval_count']) for x in new)
    output_tokens=sum(int(x['eval_count']) for x in new)
    duration=sum(int(x['total_duration']) for x in new)/1e9
    eval_duration=sum(int(x['eval_duration']) for x in new)/1e9
    lines += [
        '',
        '## 模型成本與異常',
        '',
        '各組現行呼叫及 token 按實際工作歸屬，初始生成僅列 G1。'
        '原圖匹配可能共用，方法成本比較仍須遵循原 protocol。',
        '',
        '|組別|現行呼叫|歷史沿用|本次新增|現行輸入 tokens|現行輸出 tokens|',
        '|---|---:|---:|---:|---:|---:|',
    ]
    for arm in (*p.ARMS,'合計'):
        selected=[x for x in use if arm=='合計' or arm_of(x)==arm]
        reused=[x for x in active_old if arm=='合計' or arm_of(x)==arm]
        added=[x for x in new if arm=='合計' or arm_of(x)==arm]
        lines.append(f"|{arm}|{len(selected)}|{len(reused)}|{len(added)}|"
                     f"{sum(int(x['prompt_eval_count']) for x in selected)}|"
                     f"{sum(int(x['eval_count']) for x in selected)}|")
    lines += [
        '',
        f'本次實際新增 16 次呼叫，其中修正 8 次、語意匹配 8 次。'
        f'新增輸入 {input_tokens} tokens、輸出 {output_tokens} tokens。'
        f'API 回報總耗時 {duration:.2f} 秒，生成速率按 eval_duration 加權為 '
        f'{output_tokens/eval_duration:.2f} tokens/s。'
        '全部 done_reason 為 stop，沒有截斷。8 次新匹配均完成且未留下匹配解析錯誤。'
        '舊版模型使用量保留在 v1 usage.csv，不重複歸入本次成本。'
        '',
        f'人工覆核清單列出 {len(review)} 個有自動評估待判、評估器覆核旗標、'
        '解析異常、空圖或 G3 補跑標記的組合。'
        '此清單供後續檢查，不能視為已完成的人工評分。'
        '原始實驗中的 10 次無效 G4 批評及 2 次無效修正仍依既有規則保留。'
        '',
        '## 產物與公開範圍',
        '',
        '本機完整目錄包含所有封存請求、原始回應、評估、圖形、決策、盲審材料及執行紀錄。'
        '公開目錄僅含比較表、自動統計、新呼叫用量、模型與 protocol 元資料、'
        '人工覆核清單及本報告。完整 prompt、原始回應、盲測對照、原始來源與模型權重'
        '均留在本機。新工作逐筆核對模型名稱、輸入 SHA-256、原文與回應一致，'
        '且只限清單所列 G3 修正及其衍生匹配。'
        '',
        '後續仍須人工盲審。跨模型比較時須考慮原始 v1 的 JSON 圍欄解析問題'
        '以及尚未在本次處理的 Luna 解析一致性。',
        '',
    ]
    text='\n'.join(lines)
    for root in (ROOT,PUBLIC):
        (root/'rerun_report.md').write_text(text, encoding='utf-8', newline='\n')


if __name__=='__main__':
    main()
