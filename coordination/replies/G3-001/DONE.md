# G3-001 完成回報

使用者已明確授權補跑唯一缺件 Qwen3 14B／P07／natural_3／G3。結果 commit `92ad893352a1b4dcfc67b915b228dd9425d7c161` 已推送至 `codex/remote-multimodel-pilot`。

- 原修圖回覆仍缺失；保留第一次 `attempt.json`，在獨立 `retry_1/` 紀錄第二次嘗試與回覆。只對該筆重試一次，原請求、模型 digest、seed、參數及更新證據均核對相符。
- 第二次回覆已保存。衍生圖的結構評估為 `invalid`，因此沒有追加語意匹配呼叫。33／33 筆評估已有狀態：`failed` 18、`invalid` 14、`pending` 1；無新通過。
- 全任務累計修圖呼叫嘗試 34 次、匹配 4 次；其中第一次缺件的請求沒有回覆，是否到達服務端無法證實。收到 37 份新回覆，沿用 13 份相同請求快取。已收到回覆的輸入 78,694、輸出 32,991 tokens。
- 公開結果：`results/g3_001/comparison.csv`、`usage.csv`、`report.md` 與 `review/`。完整請求、回覆及首次嘗試紀錄保留於本機 `runs/g3_001/`。
- 23,285 個原始實驗檔案 SHA-256 未變；`tests/test_integrated_v2.py` 5／5 通過，`tools/check_g3_handoff.py` 通過。未擴大樣本或啟動其他實驗。
