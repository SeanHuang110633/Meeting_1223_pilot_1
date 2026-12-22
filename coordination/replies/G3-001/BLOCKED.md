# G3-001 部分完成與阻塞回報

- 結果 commit：`e370db4a92d3ba0cbdbd2402de1073b3cd582be9`（已推送至 `codex/remote-multimodel-pilot`）。
- 公開結果：`results/g3_001/comparison.csv`、`results/g3_001/usage.csv`、`results/g3_001/report.md`、`results/g3_001/review/`。
- 完成評估：32/33 筆。DeepSeek 9/9、Gemma 3 15/15、Qwen3 8/9。未完成者為 Qwen3 P07 `natural_3` 的 G3 修圖。
- 未完成原因：本機有該請求的 `attempt.json` 和 `request.json`，但沒有 `response.json`，執行程序已停止；無法證明服務端有無處理該請求。依任務「逾時不自動重試」規則未再呼叫。完整本機產物位於 `runs/g3_001/`，原始實驗產物保留。
- 呼叫記錄：33 次修圖及 4 次匹配嘗試；其中 36 份新回覆確認保存，1 次嘗試無回覆；另沿用 13 份完全相同請求的既有快取。已確認新回覆的輸入 76,149 tokens、輸出 32,358 tokens。未收到回覆的一次無法計算 tokens。
- 對照結果：已完成的 32 筆中無新通過；7 筆在 `failed` 與 `invalid` 間改變分類，2 筆涉及 `pending` 狀態變化，餘 23 筆狀態未變。未完成者單列 `INCOMPLETE`，不計入模型成功或失敗。
- 驗收：33 筆唯一 G3 白名單、無 P04；`tests/test_integrated_v2.py` 5/5 通過，`tools/check_g3_handoff.py` 通過；23,285 個原始實驗檔案 SHA-256 全部相符。公開結果排除完整請求、回覆及私人來源。
- 待處理：若要補足最後一筆，請另行明確授權 Qwen3 P07 `natural_3` 的第二次修圖請求；本次未自行重試。
