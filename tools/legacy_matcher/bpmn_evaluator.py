"""用節點映射逐條檢查 Flow，並計算可追查的節點／連線分數。"""
# 這支程式假設兩張圖都已通過 Parser 的基本驗證。
from collections import defaultdict, deque


def _norm(value):
    """只統一大小寫與空白；不判斷兩段文字是否為同義詞。"""
    # None 也當作空字串；casefold 處理大小寫；split/join 壓成單一空白。
    return " ".join((value or "").casefold().split())


def _f1(matches, gt_total, candidate_total):
    """用配到數直接計算 F1：2×配到數／(GT 總數＋候選總數)。"""
    # 兩張圖都沒有項目時避免除以零；這版定義結果為 0。
    return 2 * matches / (gt_total + candidate_total) if gt_total + candidate_total else 0.0


def evaluate(gt, candidate, matching):
    """輸入兩張圖與節點配對結果，輸出 Flow 失配明細及分數。"""
    # 轉成「GT 節點 ID → 候選節點 ID」，方便查一條 GT 線的兩端對到哪裡。
    mapping = {m["gt_id"]: m["candidate_id"] for m in matching["matched_nodes"]}
    # buckets 是查找索引；同樣起終點／標籤可能有多條線，所以值用 deque 保存。
    buckets = defaultdict(deque)
    for f in candidate.flows:
        # 一條線以（起點、終點、線名、條件）四個欄位作為比較鍵；不靠 Flow ID 判斷相同。
        buckets[(f["source"], f["target"], _norm(f["name"]), _norm(f["condition"]))].append(f)
    # matched/missing 記 GT 線的結果；used 記已消耗的候選線，避免一線配多次。
    matched, missing, labels, used = [], [], [], set()
    # 逐條檢查 GT Flow；這裡是普通迴圈，不是 BFS。
    for flow in gt.flows:
        # 把 GT 起點／終點換成候選圖中的對應節點；沒配到時會得到 None。
        src, dst = mapping.get(flow["source"]), mapping.get(flow["target"])
        key = (src, dst, _norm(flow["name"]), _norm(flow["condition"]))
        # 兩端都有映射，且候選圖有相同方向、名稱與條件的線，才算配到。
        if src and dst and buckets[key]:
            # popleft 消耗一條候選線；這使重複線按數量配對，而非只看「有沒有」。
            other = buckets[key].popleft()
            used.add(other["id"])
            matched.append({"gt_id": flow["id"], "candidate_id": other["id"]})
        else:
            # 配不到就記為 GT 缺失線；例如 V2 的 T1→T2 因 T2 不存在而缺失。
            missing.append(flow)
            # 若兩端其實相同，但線名／條件不同，額外列為 label mismatch。
            near = [f for f in candidate.flows if f["id"] not in used and
                    f["source"] == src and f["target"] == dst]
            if near:
                labels.append({"gt_id": flow["id"], "candidate_ids": [f["id"] for f in near]})
    # 任何沒有被 GT 線使用的候選線，都是候選圖多出的線。
    extra = [f for f in candidate.flows if f["id"] not in used]
    # 平均語意相似度只統計已配對的 Task；Start/End/Gateway 的硬配分不混進來。
    task_scores = [m["score"] for m in matching["matched_nodes"] if m["type"] == "task"]
    # Node 和 Edge 各算 F1；總分使用兩者的等權重平均。
    node_f1 = _f1(len(matching["matched_nodes"]), len(gt.nodes), len(candidate.nodes))
    edge_f1 = _f1(len(matched), len(gt.flows), len(candidate.flows))
    # 除總分外，也保留 precision/recall、所有配對與失配明細，方便回查。
    # precision 的分母是候選圖總數；recall 的分母是 GT 總數。
    return {
        "status": "valid", "node_f1": node_f1, "edge_f1": edge_f1,
        "model_matching_score": (node_f1 + edge_f1) / 2,
        "node_precision": len(matching["matched_nodes"]) / len(candidate.nodes) if candidate.nodes else 0,
        "node_recall": len(matching["matched_nodes"]) / len(gt.nodes) if gt.nodes else 0,
        "edge_precision": len(matched) / len(candidate.flows) if candidate.flows else 0,
        "edge_recall": len(matched) / len(gt.flows) if gt.flows else 0,
        "avg_task_similarity": sum(task_scores) / len(task_scores) if task_scores else None,
        "matched_nodes": matching["matched_nodes"],
        "unmatched_gt_nodes": matching["unmatched_gt_nodes"],
        "unmatched_candidate_nodes": matching["unmatched_candidate_nodes"],
        "ambiguities": matching["ambiguities"],
        "matched_edges": matched, "missing_gt_edges": missing,
        "extra_candidate_edges": extra, "label_mismatches": labels,
    }
