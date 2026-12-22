# 整合重評與 G3 補跑清單

基準 c2ffac7，解析相容層來自 [1473477](https://github.com/SeanHuang110633/Meeting_1223_pilot_1/commit/1473477b94ee1a3553129002d65a2cb09b161e99)。僅離線作業。舊檔與模型輸出保留不變，無新生成、修圖、批評或模型匹配。

## 範圍與核對

- 576 筆逐一對齊。遠端公開的是兩模型的 384 筆差異、匹配稽核及請求摘要，未含完整原始回覆。沿用遠端解析重評狀態，Gemma 3 沿用原評分。針對 234 筆舊無效及 P04 自然圖，以可用的圖與既有匹配快取重新檢查。未用雜湊猜測私有匹配值。不能以此斷言所有原始 JSON 已在本機逐筆重播。
- 新增 P04 判準。僅直接連續、無條件、排程單出與執行單入的 Schedule Interview → Conduct Interview 計一次。合併標籤 Schedule and Conduct Interview 亦計一次。Send Negative Email 和 Invite Candidate 作為通知，不計為面試。這是本預試的局部判準，不代表任意拆分皆等義。DeepSeek 生成二、三只有安排，保留待判。P02 及 P04 結束方式沿用先前裁決。
- 24 張控制圖符合預期，另有 5 組測試涵蓋相容包裝、非法鍵值、倒序、缺步、重複。執行 python3 -B tests/test_integrated_v2.py 與 python3 -B tools/offline_integrated.py。後者需本機 runs 快取。
- [逐圖結果](scores.csv) 的 integrated 為既有圖評分，policy_outcome 僅推算新版 G3 策略。固定 G1、G2、G4，不改 G4 提示，不主張重現修改其他策略後的結果。

## 補跑

|模型|行為證據改變|結構錯誤移除警告|共需補跑|沿用原修圖|保留通過原圖|待判不送修|
|---|---:|---:|---:|---:|---:|---:|
|Qwen3|4|5|9|8|23|8|
|DeepSeek|9|0|9|13|19|7|
|Gemma 3|12|3|15|13|20|0|
|總計|25|8|33|34|62|15|

從 GitHub 取回 71 份 G3 既有觸發決策。固定其餘輸入，按實際證據欄位差異決定補跑。仍無效的 14 筆保留原有錯誤字串順序，僅保留硬錯誤，8 筆改變、6 筆不變。未重建私有完整提示。DeepSeek P06 生成一的匹配鍵無法復原，但首次執行時 action1 等待 decision2 回流，無須活動匹配即可確定阻塞。這筆已在 33 筆內。

未來執行時僅從 [rerun.csv](rerun.csv) 讀取 G1，使用 [evidence.json](evidence.json) 對應的 updated 欄位、原模型與相同設定，另存 G3。勿把 original 或 Gold 傳入。先在遠端核對完整請求，修圖後視需要另做匹配。未送修的 15 筆待判仍須區分於通過。詳見 [144 筆決策](decisions.csv)。
