# 2026-12-17 實驗與 12-19 驗證器回測

|生成方式|報告|逐圖數據|模型呼叫|
|---|---|---|---|
|Gemma 3 4B|[報告](pilot_20261217/REPORT.md)|[54 筆](pilot_20261217/metrics.csv)|[39 次](pilot_20261217/calls.csv)|
|GPT-5.6 Luna low|[報告](pilot_20261217_luna/REPORT.md)|[54 筆](pilot_20261217_luna/metrics.csv)|[32 次](pilot_20261217_luna/calls.csv)|

[回測結果](recheck_1219.json)重評相同的 108 筆，詳見[方法與限制](../docs/VALIDATOR_1219.md)。每輪 18 張起始圖各受三種處理。兩輪共用控制圖。自動結果與[後續 P03 討論](pilot_20261217_luna/P03/review_notes_1219.md)分開保存。P01 使用者已接受採購階段、合併審查、低額繼續流程及正確性核對的同義寫法。未完成獨立盲審。

本機 runs/ 保留原件。此快照包含圖、原始回覆、請求、判定、匹配結果、匿名審核材料與環境紀錄。排除盲審金鑰和可重建的 DOT 檔。公開圖與匿名材料可交叉比對，正式盲審前應重新編號並另行分發。

用 python3 tools/fetch_sources.py 取得固定來源。還原時將 {{SOURCE_P01}} 等代號替換成 private_sources/P01/description.txt 等對應檔案的完整位元組，{{LOCAL_HOME}} 代表執行時的使用者家目錄。若換機，含家目錄的檔案雜湊會不同。tools/archive_runs.py 建立快照時已逐份反向替換並比對原始位元組。original_sha256.json 保存原件 SHA-256。舊批次記錄的程式雜湊對應當時版本，與更新後的工具不同。

## Luna 擴大預試

- repair_compare_v1 是 P01–P03 的歷史比較，後續 P03 修訂見 docs/P03_REDUNDANCY.md。
- validation_v1_luna 涵蓋 P04–P08。detail.csv 是 AI 複核，P08 歧義案例單列。
- validation_v2_luna 涵蓋 P09–P15。human_detail.csv 與 human_summary.csv 為 AI 複核加研究者對兩幅代表圖的裁決。見 decision.md 與 comparison.md。
- calls.json 只記工作索引、雜湊與長度等中繼資料。原始請求及工作階段日誌留在本機。
