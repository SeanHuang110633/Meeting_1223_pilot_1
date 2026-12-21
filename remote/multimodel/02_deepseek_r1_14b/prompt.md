# 02　deepseek-r1:14b

遵循 [共通任務](../prompt.md) 的全部規格。只執行本模型，結束後交回共通清單。

- 核對本機模型標籤 `deepseek-r1:14b` 與 digest。特別檢查推理輸出是否占用上限。分開記錄思考與答案，不從推理文字挑選答案。
- 任務 ID 為 `remote_deepseek_r1_14b_v1`。私有目錄 `runs/remote_deepseek_r1_14b_v1/`，公開目錄 `results/remote_deepseek_r1_14b_v1/`。
- 先測通，再依共通規格跑 P01～P08。確認 192 筆及 24 張自然起始圖的留存狀態，報告失敗項。核對公開範圍後單獨提交並推送，記下 SHA。
