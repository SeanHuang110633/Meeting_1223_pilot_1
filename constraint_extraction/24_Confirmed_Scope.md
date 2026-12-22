# 24　已確認的正式範圍

依研究者本次裁決，以 [22 模板字典](22_Constraint_Catalog.md) 和 [23 規則轉換](23_Constraint_Compilation.md) 為基礎。

1. 正式採用 11 種。Declare 對應 8 種為 AtLeastOne、Absence、Precedence、Response、Init、End、ExactCount、AtMostOne。另有工作流程模式改寫 Synchronization 及自訂 ConcurrentEnable、PerCycle。條件和範圍是參數。
2. ReturnOn 保留為探索項目，暫不納入實作或主評。NotCoExistence 只保留在舊資料格式。
3. 限單層平行及能明確切段的輪次。跨輪不借用前輪活動。共同啟用目前只觀察整個情境，無逐輪狀態證據時不評該輪並行。

本次變更限文字限制轉換管線。G3-001 仍使用凍結的案例測項及既有修圖證據。舊評分、舊清單與舊模型輸入均不回寫。

## 轉換實作

[compile_rule](constraint_rules.py) 接收標準化的模板、參數、n、條件、範圍。[trigger.rules](trigger.py) 轉換活動名稱與輪次錨點。[examine](run_trigger.py) 依情境和區段判斷。舊四欄資料仍可讀取。新輸出依序是模板、活動清單、條件、範圍，僅 ExactCount 追加第 5 欄 n。舊記錄若遺失 n，必須由來源重建，不猜為一次。

|例子|判定|
|---|---|
|`["ExactCount",["review"],"true","case",2]`|整案恰好審核兩次|
|`["AtMostOne",["review"],"true","cycle:enter"]`|每次填寫開始新一輪，該輪可零次或一次審核|
|`["ExactCount",["pay"],"approved","cycle:enter",1]`|只對核准的輪次要求付款一次。拒絕時禁止付款須另有明文|

- 次數違規附預期、實際、輪次與原路徑位置，輪次與位置從 1 起算。AtMostOne 不表示必做。ExactCount 的 n 必須是正整數。若明文禁止發生，使用 Absence。
- 限定已知語句、布林變數、not / and / or、amount 數值比較及已有事件條件。依情境讀取 values 或當輪 sequences，整案成功與否採最後一次 success。已知幣別不一致時待判，未提供幣別時沿用案例單位，不換算。非任意自然語言或算式解析器。
- 輪次從錨點切到下個錨點之前，首輪前的活動不參與該輪計數。條件為假列不適用，沒有錨點、資料不足、序列耗盡或不支援的條件列待判。沒有逐輪啟用狀態時，輪內 ConcurrentEnable 維持待判。已有可信反例時保留反例。
- P06 歷史上傳重試特例只套在原 Response 候選，不能據此改寫其他含 retry 的限制。P07 既有兩個英文出貨條件仍使用 ship 當錨點。

## 離線核對

在本機 constraint_extraction 目錄執行 `python3 -B -m unittest discover`。30 項通過，其中 [新增測試](test_constraint_rules.py) 涵蓋次數邊界、方向、條件不適用、跨輪污染、遺失資料與歷史規則比對。P05 排除三項背景收件限制後，與 117 條已確認 A 組規則一致。15 張標準圖的 292 個限制與情境組合中 221 個符合、71 個不適用。這些 Gold 未使用新次數模板，次數功能另由合成測試驗證。此檢查不估計對未知錯圖的準確率。

遠端使用 tools/ 的案例檢查管線，未引用本次新增的 constraint_rules.py。G3-001 的本機交接輸入雜湊與 33 筆白名單核對通過。執行狀態以遠端實際回覆為準。
