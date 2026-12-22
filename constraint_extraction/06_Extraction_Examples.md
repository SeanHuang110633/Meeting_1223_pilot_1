# 06　用既有案例練習標註

以下是規格示例，非新 Gold。舊測項只提供行為對照，未必同等強度。

## P12　200 歐元整應先評估嗎？

[來源 543](https://github.com/parham-box/EMSE-LADEX/blob/b515ca1bf20efeb033a3ed9dd00678ade9c73dd8/Dataset/PAGED_Dataset/Process_Description/543_PD.txt) · [R 準則](../validation_v2/cases/P12/human_gold.json) · [T 測項](../validation_v2/cases/P12/spec.json)

令 a 為確認金額、b 為評估、c 為核准。下表節錄 R3、R4 的候選拆解。

|C|條件|模板|合格／違反|相關測項|
|---|---|---|---|---|
|C01|金額 ≥ 200|AtLeastOne(b)|ab／a|10、16、20、26 檢查恰一次，比本條強|
|C02|金額 ≥ 200|Precedence(b,c)|abc／acb|14、24 測評估通過分支|
|C03|金額 ≥ 200 且通過|AtLeastOne(c)|abc／ab|11、21 檢查恰一次|
|C04|金額 ≥ 200 且未通過|Absence(c)|ab／abc|17、27|

C01 範例填法見 [example_P12.csv](example_P12.csv)。C02 涉及兩句，不能只引用金額句。C04 另須確認是否依「不通過就結束」推出不得核准。終止本身另列，單靠禁止 c 不足。舊 R4 僅指向拒絕句，正式標註還要補通過句。

整數測試值 199、200、201 來自邊界分析。若精度為分，應另選 199.99 等測值。199 時評估結果無關。既有錯圖在 200 時直接核准，四個測項失敗，根因只是一處邊界錯置。

## P13　登入失敗後重試

[Gold](../validation_v2/cases/P13/human_gold.json) · [規格](../validation_v2/cases/P13/spec.json)

失敗且選重試時，在該次重試範圍內必須再次提供資料。成功或放棄要退出。僅說輸入兩次不能排除把兩次輸入都排在第一次判斷前的錯圖。需另看控制路徑是否回到登入判斷。若只有決策節點，不能擅自要求額外的登入任務。當前先將重試轉向及終止行為列為人工補查，不硬套 PerCycle。與先前 A、B 皆合格的裁決相容。

## P14、P15　平行與同步

[P14 測項](../validation_v2/cases/P14/spec.json) · [P15 測項](../validation_v2/cases/P15/spec.json)

P14 的備貨與請款須能同時開始。兩條替代路徑分別先備貨或先請款，若從未同時啟用，就不符合 ConcurrentEnable。P15 則另有出貨、寄發票都完成後才收款的要求。Synchronization(出貨,寄發票,收款) 的「都要等」依據包含來源圖，文字不夠明確時先列 GRAPH。收到貨款是否必須發生要另外判斷。

## P01、P03、P08　不要任意補強

- P01 超過 5,000 要核准，低額免核准需另引 otherwise 與相關上下文。「不必」不等於「禁止」。
- P03 每輪填報、產生表單、審查可用 PerCycle(填報,[填報,表單,審查])。付款上限不由這個模板保證。避免重複付款的既有人工決議保留，對新文字抽取須另註依據。
- P08 重複查會員的文字與圖不一致。舊預試依圖只查一次，新文字測試若無法消歧就標 AMBIGUOUS，記錄兩種解讀後另評。
