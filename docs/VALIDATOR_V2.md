# 驗證器 v2 回放

以 tools/recheck_policy.py 讀取 runs/semantic_luna_v1/comparison.json 及兩批原圖，將 tools/replay_policy.json 放入 spec 的 policy 欄位後呼叫 evaluate。輸出 runs/semantic_policy_v2/comparison.json（本機，禁止覆蓋）。未傳 policy 仍採舊判法，歷史生成及修正程序未改。原圖無效時不把診斷副本當有效結果。

| Luna 案例 | 有待判的圖 | 待判測項 | 新版通過／違規／格式無效 |
|---|---|---|---|
| P01 | 10 → 0 | 190 → 0 | 17／1／0 |
| P02 | 0 → 0 | 0 → 0 | 17／1／0 |
| P03 | 7 → 0 | 168 → 0 | 11／5／2 |

Gemma 的 54 份各類圖數不變，31 份格式無效。每組含重用的圖與人工對照，不能當獨立樣本。

- P01 僅開局部判定仍有 126 項待判。人工指定三種背景活動不計入目標後剩 90 項。再依已接受的解讀，把合併標籤依序投影為 formal、accuracy 才降至 0。這個順序由人指定，圖本身未證明內部順序。未知活動仍保留在路徑，若可能改變規則結論就待判。
- P03 每次 enter 才換 approved 的值，序列不足仍待判。緊接 sheet 且使用 approved 的 Request approved? 可代表 review。simulations 中 interpretations 記錄映射，repeated_decisions 記錄同輪重讀。natural_1、natural_3、equivalent 的 G2 重讀但通過，與人工觀感有落差。若第二次判斷代表獨立審核，需另訂規則。
- 測試用 python3 -m unittest discover -s tests -q。這是看過樣本後的校準。正式實驗應固定規則並另取新案例盲審，再估計誤判率。未重跑 G3，無法推論新策略的修正效果。
