"""Offline validation and export. Run from repository root."""
import itertools
import re
import sys
from pathlib import Path
from collections import Counter
from remote.multimodel_runner import MODELS, root, p, replay_json, digest, require
from remote.replay import rows

HEADER = """範圍依序為開發 P01–03、驗證 P04–07、歧義 P08。自然與控制分列，總計僅供核帳。各列以圖數為分母，評分依序是通過／違反／格式無效／待判。修好與改壞以準則為單位，分母分別是 G1 違反、已滿足且後測也可判的準則數。任一端待判或無法評估的準則排除。原 auto_summary 保留原程式分母。解析失敗含階段契約不符，依序為生成／修正／批評／匹配。截斷可與失敗重疊。呼叫依工作目錄歸屬，共用生成及原圖匹配只計 G1，G3 依賴原圖匹配。秒數加總 Ollama total_duration，非牆鐘時間。測通不計入，未含人工裁決。

|範圍|圖類|組|圖數|評分|修好|改壞|送修|批評|匹配|解析失敗|截斷|呼叫|輸入 token|輸出 token|秒|
|---|---|---|---:|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|"""


def values(folder):
    ev = p.read(folder/'evaluation.json')
    if ev['format_errors'] or ((folder/'critique/error.json').exists() and not p.read(folder/'decision.json')['trigger']):
        return {}
    return {x['id']:x['status'] for x in ev['requirements']}


def audit(model):
    base = root(model)
    engine = p.read(base/'engine.json')
    require(engine['digest']==MODELS[model] and engine['model']==model, model)
    detail = rows(base/'auto_detail.csv')
    keys = set(itertools.product(p.CASES,p.STARTS,p.ARMS))
    require(len(detail)==192 and {(x['case'],x['start'],x['arm']) for x in detail}==keys,'coverage')
    require(set(p.read(base/'blind_key.json').values())=={'/'.join(k) for k in keys},'blind')
    usage = rows(base/'usage.csv')
    jobs = p.read(base/'calls.json')
    require(len(usage)==len(jobs)==len({x['job'] for x in jobs}) and all(x['complete'] for x in jobs),'queue')
    require(sum(x['stage']=='generation' for x in usage)==24,'generation')
    stats = {}
    for case,start,arm in sorted(keys):
        folder = base/case/start/arm
        before,after = values(folder.parent/'G1'),values(folder)
        c = stats[case,start,arm] = Counter()
        for k in before.keys() & after.keys():
            good,bad = 'supported_on_tested_paths','violated'
            if before[k] in (good,bad) and after[k] in (good,bad):
                c[before[k]] += 1
                c['fixed' if before[k]==bad else 'lost'] += before[k]!=after[k]
    for x in detail:
        c = stats[x['case'],x['start'],x['arm']]
        c[x['state']] += 1
        c['repair_trigger'] += x['trigger']=='True'
    for j,x in zip(jobs,usage):
        job = x['job']
        stage = x['stage']
        folder = base/x['source']
        f = base/'exchange'/job
        r = p.read(f.with_suffix('.json'))
        req = p.read(f.with_suffix('.request.json'))
        raw = (folder/'raw.txt').read_text()
        require(j['job']==job==digest(x['source'])[:16] and p.sha(f)==x['input_sha256']
                and raw==r['message']['content']==f.with_suffix('.out').read_text()
                and req['model']==model==r['model']==x['model'] and r['done']
                and req.get('think')==engine['think']
                and req['options']==dict(engine['options'],seed=int(job[:7],16))
                and req['messages']==[dict(role='user',content=f.read_text())],job)
        parts = Path(x['source']).parts
        c = stats[parts[0],parts[1],'G1' if stage=='generation' else parts[2]]
        c['calls'] += 1
        c[stage] += 1
        c['length'] += x['done_reason']=='length'
        for k in ('prompt_eval_count','eval_count','total_duration'):
            c[k] += int(x[k])
        if stage in ('match','critique'):
            invalid = (folder/'error.json').exists()
        else:
            try:
                obj = replay_json.parse(raw)
                invalid = obj is None or (stage=='repair' and (not isinstance(obj,dict)
                    or not isinstance(obj.get('issues'),list) or obj.get('diagram') is None))
            except ValueError:
                invalid = True
        c['err_'+stage] += invalid
    return stats,usage


def table(stats):
    lines = [HEADER]
    for label,cases in [('開發',p.CASES[:3]),('驗證',p.CASES[3:7]),('歧義',['P08']),('全部',p.CASES)]:
        for kind,starts in [('自然',p.STARTS[3:]),('控制',p.STARTS[:3]),('合計',p.STARTS)]:
            if kind=='合計' and label!='全部':
                continue
            for arm in p.ARMS:
                c = sum((stats[i,s,arm] for i in cases for s in starts),Counter())
                def counts(names):
                    return '/'.join(str(c[k]) for k in names.split())
                vals = [label,kind,arm,len(cases)*len(starts),counts('pass failed invalid pending'),
                        counts('fixed violated'),counts('lost supported_on_tested_paths'),
                        c['repair_trigger'],c['critique'],c['match'],counts('err_generation err_repair err_critique err_match'),
                        c['length'],c['calls'],c['prompt_eval_count'],c['eval_count'],round(c['total_duration']/1e9,2)]
                lines.append('|'+'|'.join(map(str,vals))+'|')
    return '\n'.join(lines)

def grams(text):
    words = re.findall(r'\w+',text.casefold())
    return set(zip(*(words[i:] for i in range(10))))


def export(model):
    stats,usage = audit(model)
    base = root(model)
    dest = Path('results')/base.name
    engine = p.read(base/'engine.json')
    checks = p.read(base/'smoke/checks.json')
    total = sum(stats.values(),Counter())
    print(model,len(usage),total)
    source = set().union(*(grams(f.read_text()) for f in Path('private_sources').glob('P*/*.txt')))
    sensitive = re.compile(r'@|private_sources|blind_key|\b[a-z]:[\\/]|sk-[a-z0-9]{15}|password|api.key|begin .*private key|<script|javascript:|\bonload=|reviewed criteria|workflow description|\b\d{3}-\d{3}-\d{4}',re.I)
    excluded = []
    files = {base/name:Path(name) for name in ['auto_detail.csv','auto_summary.csv','usage.csv','engine.json','protocol.json']}
    for f in base.glob('P*/*/G*/*'):
        if f.name not in ('diagram.json','diagram.svg','decision.json','evaluation.json'):
            continue
        if f.name.startswith('diagram') and not f.parent.parent.name.startswith('natural') and not p.read(f.parent/'decision.json')['trigger']:
            continue
        files[f] = Path('review')/f.relative_to(base)
    for f,rel in files.items():
        text = f.read_text()
        reason = '敏感字串' if sensitive.search(text) else '原文連續十詞重合' if grams(text)&source else ''
        if reason:
            require(len(rel.parts)>1,rel)
            excluded.append('- '+rel.as_posix()+' '+reason)
            continue
        out = dest/rel
        out.parent.mkdir(parents=True,exist_ok=True)
        if out.exists():
            require(out.read_bytes()==f.read_bytes(),out)
        else:
            out.write_bytes(f.read_bytes())
    smoke = '、'.join(k+(' 通過' if v['valid'] else ' 未通過')+' '+str(v['tokens'])+' tokens' for k,v in checks.items())
    report = f"""# {model} 探索性預試

基準 b492142。Ollama {engine['version']}，{engine['quant']}，digest {engine['digest']}。think={engine['think']}，8192 context、3072 輸出上限、溫度 0.3，依工作 ID 固定 seed。僅解析 message.content，匹配亦使用單一 JSON 圍欄規則。

獨立測通（全 GPU，8192 context） {smoke}。測通有 thinking 內容 {sum(v['thinking'] for v in checks.values())}/4，圍欄 {sum(v['fence'] for v in checks.values())}/4。

正式批次 24 份自然生成原文及 48 份 G1 圖形紀錄已保留，192 個唯一組合，佇列清空。共 {len(usage)} 次呼叫，空答案 {sum(x['empty']=='True' for x in usage)}，含 thinking {sum(x['thinking']=='True' for x in usage)}，截斷 {total['length']}。失敗與待判留供人工覆核。各階段失敗可能重疊。

截斷中有思考且答案空白 {sum(x['done_reason']=='length' and x['thinking']=='True' and x['empty']=='True' for x in usage)} 次。輸出 token 採 API eval_count，未拆估思考與答案各自的 token。

{table(stats)}

## 公開範圍

review 僅供驗收，含組別。未修正控制圖、盲審資料、請求、回覆及日誌不公開。格式錯誤可能沒有 SVG。另行排除 {len(excluded)} 份檔案。

""" + '\n'.join(excluded)
    (dest/'report.md').write_text(report.rstrip()+'\n',encoding='utf8',newline='\n')
    print('excluded',len(excluded))


if __name__=='__main__':
    if sys.argv[1]=='compare':
        dest = Path('results/multimodel_comparison')
        dest.mkdir(exist_ok=True)
        sections = ["""# 跨模型探索性預試

三批均已完成。僅列同口徑自動評估。三批各自生成自然圖，跨模型不視為同一起始圖。每批各有 24 份初始生成、48 張起始圖、192 個組合。各組評分分母為 48，順序為通過／違反／格式無效／待判。準則分母為零時 0/0 表示無法估計。未能配對的無效圖不可解讀為沒有副作用。

|模型|G1|G2|G3|G4|正式呼叫|匹配失敗/呼叫|截斷|輸入 token|輸出 token|API 秒|
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|"""]
        for model in MODELS:
            stats, usage = audit(model)
            total = sum(stats.values(),Counter())
            scores = []
            for arm in p.ARMS:
                c = sum((v for k,v in stats.items() if k[2]==arm),Counter())
                scores.append('/'.join(str(c[k]) for k in ('pass','failed','invalid','pending')))
            sections[0] += '\n|'+'|'.join(map(str,[model,*scores,len(usage),
                f"{total['err_match']}/{total['match']}",total['length'],total['prompt_eval_count'],
                total['eval_count'],round(total['total_duration']/1e9,2)]))+'|'
        sections.append("""三批皆送出 think=false。DeepSeek-R1 的正式回應仍全部含獨立 thinking，只有 content 參與評估。7 份空答案與 8 次截斷重疊，不能相加。Qwen3 與 DeepSeek 測通的匹配結果多包一層物件，仍沿用原驗證規則。正式匹配失敗表示未通過解析或契約驗證，不能直接解讀為語意錯誤。人工覆核應涵蓋待判、匹配失敗、無效圖及截斷，另查 P06 終點與 P08 歧義。盲審請使用各批本機 human_review，公開 review 含組別。""")
        for model in MODELS:
            path = Path('results')/root(model).name/'report.md'
            sections.append(path.read_text().split('## 公開範圍')[0].strip())
        (dest/'report.md').write_text('\n\n'.join(sections)+'\n',encoding='utf8',newline='\n')
    else:
        export(sys.argv[1])
