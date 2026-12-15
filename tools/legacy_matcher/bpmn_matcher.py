"""為兩張 BPMN 圖建立一對一節點映射：結構節點看類型與連線，Task 看名稱語意。"""
# 「一對一」代表一個 GT 節點和一個候選節點都只能用在一組配對中。
from collections import deque

# 固定模型版本，避免日後模型更新使同一筆資料算出不同相似度。
MODEL_ID = "Alibaba-NLP/gte-base-en-v1.5"
MODEL_REVISION = "a829fd0e060bb84554da0dfd354d0de0f7712b7f"
CODE_REVISION = "40ced75c3017eb27626c9d4ea981bde21a2662f4"


class Embedder:
    """把英文 Task 名稱轉成向量，並計算兩個名稱的餘弦相似度。"""
    def __init__(self):
        # 延後匯入：只有真的要載入模型執行 Pilot 時，才需要這個套件。
        from sentence_transformers import SentenceTransformer
        # trust_remote_code 代表允許執行模型庫的程式碼；因此也固定程式碼 revision。
        self.model = SentenceTransformer(
            MODEL_ID, revision=MODEL_REVISION, trust_remote_code=True,
            model_kwargs={"code_revision": CODE_REVISION},
            config_kwargs={"code_revision": CODE_REVISION},
        )
        # 同一段文字只編碼一次；後續可直接重用向量。
        self.cache = {}

    def similarity(self, a, b):
        """回傳名稱 a 與 b 的相似度；數值越高代表模型認為越接近。"""
        import numpy as np
        # 收集 a、b 中尚未存進快取的文字；已編碼過的名稱不用重算。
        missing = [x for x in (a, b) if x not in self.cache]
        if missing:
            # normalize_embeddings=True 把向量長度歸一；之後點積即餘弦相似度。
            vectors = self.model.encode(missing, normalize_embeddings=True)
            self.cache.update(zip(missing, vectors))
        # np.dot 計算兩個已歸一向量的點積，float 轉成一般 Python 數字。
        return float(np.dot(self.cache[a], self.cache[b]))


def _topology(model):
    """由一張圖的 flows 計算進出線數，以及各節點離 Start 幾條箭頭。"""
    # 先讓每個節點都從 0 開始，沒有進／出線的節點也會出現在結果中。
    incoming = {n: 0 for n in model.nodes}
    outgoing = {n: 0 for n in model.nodes}
    # adj 是暫時使用的鄰接表：某節點能直接走到哪些下一站。
    adj = {n: [] for n in model.nodes}
    for f in model.flows:
        # 每條箭頭都讓終點進線 +1、起點出線 +1。
        incoming[f["target"]] += 1
        outgoing[f["source"]] += 1
        adj[f["source"]].append(f["target"])
    # 基本驗證已確保恰有一個 Start，這裡取出它的 ID。
    start = next(n for n in model.nodes if model.nodes[n]["type"] == "startEvent")
    # Start 距離為 0；queue 供 BFS 依層走訪。
    distance = {start: 0}
    queue = deque([start])
    while queue:
        n = queue.popleft()
        for child in adj[n]:
            # 第一次到達 child，就是從 Start 出發的最短箭頭數。
            if child not in distance:
                distance[child] = distance[n] + 1
                queue.append(child)
    # 三份字典只供下面的結構節點配對使用；Task 語意排序不看 distance。
    return incoming, outgoing, distance


def match_nodes(gt, candidate, embedder, threshold=0.75):
    """先配 Start/End/Gateway，再將所有 Task 候選按相似度排序配對。"""
    # GT 和候選圖各自計算進線數、出線數、Start 距離。
    gi, go, gd = _topology(gt)
    ci, co, cd = _topology(candidate)
    # matches 記錄成功配對；used_g/used_c 阻止同一節點被重複使用。
    matches, used_g, used_c, ambiguities = [], set(), set(), []

    def add(g, c, score):
        """登記一組配對，並標記這兩個節點都已被使用。"""
        used_g.add(g)
        used_c.add(c)
        matches.append({"gt_id": g, "candidate_id": c, "type": gt.nodes[g]["type"], "score": score})

    # 第一階段：Start/End/Gateway 看結構，不把名稱交給語意模型。
    for kind in ("startEvent", "endEvent", "exclusiveGateway", "parallelGateway"):
        # 只在同一 type 裡找，例如 XOR 不會拿去配 AND。
        gt_ids = [n for n in gt.nodes if gt.nodes[n]["type"] == kind]
        c_ids = [n for n in candidate.nodes if candidate.nodes[n]["type"] == kind]
        # GT 節點以距離、進出線數、ID 固定處理順序，讓重跑結果一致。
        for g in sorted(gt_ids, key=lambda n: (gd[n], gi[n], go[n], n)):
            # Gateway 的角色由「是否有多條進線／出線」表示；非 Gateway 不比角色。
            role = (gi[g] > 1, go[g] > 1) if "Gateway" in kind else None
            # 候選必須尚未使用，且 Gateway 的分流／匯流角色要相同。
            eligible = [c for c in c_ids if c not in used_c and
                        (role is None or (ci[c] > 1, co[c] > 1) == role)]
            # 若有多個相容候選，優先挑 Start 距離接近、進出線數接近者。
            eligible.sort(key=lambda c: (abs(gd[g] - cd[c]), abs(gi[g] - ci[c]) + abs(go[g] - co[c]), c))
            if eligible:
                # 記錄曾有多個候選，方便研究者事後檢查可能的歧義。
                if len(eligible) > 1:
                    ambiguities.append({"gt_id": g, "candidates": eligible})
                # 結構配對的 1.0 只是「已配到」標記，不是語意模型算出的分數。
                add(g, eligible[0], 1.0)

    # 第二階段：列出「每個 GT Task × 每個候選 Task」的所有可能組合。
    task_pairs = []
    for g in gt.nodes:
        if gt.nodes[g]["type"] != "task":
            continue
        for c in candidate.nodes:
            if candidate.nodes[c]["type"] != "task":
                continue
            a, b = gt.nodes[g]["name"], candidate.nodes[c]["name"]
            # 名稱字串完全相同給 1；不同才請模型算餘弦相似度。
            score = 1.0 if a == b else round(embedder.similarity(a, b), 6)
            # 放負分數是為了讓 Python 預設的「小到大排序」變成「高分優先」。
            # 分數相同時再用 GT ID、候選 ID 排序，確保結果可重現。
            task_pairs.append((-score, g, c))
    # 所有分數先算好、先排序；配到後不會再被後來的候選替換。
    # 這是容易重現的「貪婪法」，不保證找到整張圖的全域最佳組合。
    for negative, g, c in sorted(task_pairs):
        score = -negative
        # 只有過門檻，且兩邊都還沒被使用，才建立一對一映射。
        if score >= threshold and g not in used_g and c not in used_c:
            add(g, c, score)
    # 回傳已配對與未配對節點；下一支程式會用 matched_nodes 比較 Flow。
    return {
        "matched_nodes": matches,
        "unmatched_gt_nodes": [gt.nodes[n] for n in gt.nodes if n not in used_g],
        "unmatched_candidate_nodes": [candidate.nodes[n] for n in candidate.nodes if n not in used_c],
        "ambiguities": ambiguities,
    }
