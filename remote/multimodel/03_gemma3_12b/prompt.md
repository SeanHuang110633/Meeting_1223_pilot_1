# 03　gemma3:12b

遵循 [共通任務](../prompt.md) 的全部規格。只執行本模型，結束後交回共通清單。

- 核對本機模型標籤 `gemma3:12b` 與 digest。核對為 Gemma 3，勿沿用 Gemma 4 快取。完成後執行共通收尾。
- 任務 ID 為 `remote_gemma3_12b_v1`。私有目錄 `runs/remote_gemma3_12b_v1/`，公開目錄 `results/remote_gemma3_12b_v1/`。
- 先測通，再依共通規格跑 P01～P08。確認 192 筆及 24 張自然起始圖的留存狀態，報告失敗項。核對公開範圍後單獨提交並推送，記下 SHA。
