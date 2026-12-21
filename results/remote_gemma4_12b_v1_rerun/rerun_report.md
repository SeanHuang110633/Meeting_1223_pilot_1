# Gemma 4 12B G3 必要補跑與整合結果

依據 commit 1af7f9f 的 rerun_manifest.csv，只執行 8 筆 NEEDS_RERUN G3 修正及其必要的 8 次語意匹配。模型為 gemma4:12b，digest 6114515d63c17436a7c0417d82820ac65ad643e2806c5a3c89cb62846436ed0b。Ollama 0.40.25，think=false、num_ctx=8192、num_predict=3072、temperature=0.3。各工作以原工作 ID 前七位十六進位決定 seed，請求只有單一 user message。
## 完整性

192/192 個唯一組合有最終自動評分，佇列 240 個現行工作均已完成。現行工作使用 224 份 v1 回覆及 16 份新回覆。v1 歷史共 226 次呼叫，其中 P07 natural_3 G3 的舊修正與舊匹配因因果依賴改變而排除。累計歷史實際呼叫 242 次，現行結果使用 240 次。原始 v1 及公開資料共 3006 份的 SHA-256 與重評前快照一致。原始 replay 目錄保持獨立，新的完整產物在 runs/remote_gemma4_12b_v1_rerun。
## 自動評分比較

每組分母為 48。自然圖與控制圖各 24，整體分母 192。「前」是原始 v1，「後」是 JSON 解析修正及 G3 補跑的整合結果。待判與格式無效均保留，這是自動評分，尚未經人工盲審。

|圖類|組別|版本|樣本|通過|違反|格式無效|待判|修正觸發|
|---|---|---|---:|---:|---:|---:|---:|---:|
|natural|G1|before|24|4|2|7|11|0|
|natural|G1|final|24|5|9|7|3|0|
|natural|G2|before|24|4|1|8|11|24|
|natural|G2|final|24|5|7|8|4|24|
|natural|G3|before|24|4|1|6|13|9|
|natural|G3|final|24|5|7|8|4|16|
|natural|G4|before|24|2|1|9|12|16|
|natural|G4|final|24|3|5|9|7|16|
|natural|all|before|96|14|5|30|47|49|
|natural|all|final|96|18|28|32|18|56|
|control|G1|before|24|16|8|0|0|0|
|control|G1|final|24|16|8|0|0|0|
|control|G2|before|24|14|2|5|3|24|
|control|G2|final|24|14|2|5|3|24|
|control|G3|before|24|20|0|2|2|8|
|control|G3|final|24|20|0|2|2|8|
|control|G4|before|24|11|0|5|8|15|
|control|G4|final|24|11|0|5|8|15|
|control|all|before|96|61|10|12|13|47|
|control|all|final|96|61|10|12|13|47|
|all|G1|before|48|20|10|7|11|0|
|all|G1|final|48|21|17|7|3|0|
|all|G2|before|48|18|3|13|14|48|
|all|G2|final|48|19|9|13|7|48|
|all|G3|before|48|24|1|8|15|17|
|all|G3|final|48|25|7|10|6|24|
|all|G4|before|48|13|1|14|20|31|
|all|G4|final|48|14|5|14|15|31|
|all|all|before|192|75|15|42|60|96|
|all|all|final|192|79|38|44|31|103|

## 8 張補跑圖

|案例|起始圖|原始狀態|最終狀態|
|---|---|---|---|
|P04|natural_1|pending|failed|
|P04|natural_2|pending|failed|
|P04|natural_3|pending|failed|
|P07|natural_1|pending|invalid|
|P07|natural_2|pending|pending|
|P07|natural_3|pending|failed|
|P08|natural_1|pending|invalid|
|P08|natural_3|pending|failed|

## 模型成本與異常

各組現行呼叫及 token 按實際工作歸屬，初始生成僅列 G1。原圖匹配可能共用，方法成本比較仍須遵循原 protocol。

|組別|現行呼叫|歷史沿用|本次新增|現行輸入 tokens|現行輸出 tokens|
|---|---:|---:|---:|---:|---:|
|G1|40|40|0|13538|14047|
|G2|68|68|0|96277|37745|
|G3|37|21|16|53650|18946|
|G4|95|95|0|163081|36478|
|合計|240|224|16|326546|107216|

本次實際新增 16 次呼叫，其中修正 8 次、語意匹配 8 次。新增輸入 17558 tokens、輸出 6687 tokens。API 回報總耗時 34.49 秒，生成速率按 eval_duration 加權為 248.15 tokens/s。全部 done_reason 為 stop，沒有截斷。8 次新匹配均完成且未留下匹配解析錯誤。舊版模型使用量保留在 v1 usage.csv，不重複歸入本次成本。
人工覆核清單列出 189 個有自動評估待判、評估器覆核旗標、解析異常、空圖或 G3 補跑標記的組合。此清單供後續檢查，不能視為已完成的人工評分。原始實驗中的 10 次無效 G4 批評及 2 次無效修正仍依既有規則保留。
## 產物與公開範圍

本機完整目錄包含所有封存請求、原始回應、評估、圖形、決策、盲審材料及執行紀錄。公開目錄僅含比較表、自動統計、新呼叫用量、模型與 protocol 元資料、人工覆核清單及本報告。完整 prompt、原始回應、盲測對照、原始來源與模型權重均留在本機。新工作逐筆核對模型名稱、輸入 SHA-256、原文與回應一致，且只限清單所列 G3 修正及其衍生匹配。
後續仍須人工盲審。跨模型比較時須考慮原始 v1 的 JSON 圍欄解析問題以及尚未在本次處理的 Luna 解析一致性。
