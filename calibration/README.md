# 活動語意匹配方法比較

[共用候選](shared/queries.txt) · [提示詞](shared/prompt.txt) · [M1 歷史校準](M1_embedding/REPORT_1219.md) · [Gemma](M2_gemma/README.md) · [Luna](M3_luna/README.md) · [比較規則](comparison/README.md)

目前僅完成準備。以既有 120 筆受控英文候選和同一份核定標註，探索哪種方法能減少錯配且涵蓋更多同義活動。每個流程 12 筆一次送出，可重用同一答案。這個設定允許同批候選互相影響。新模型沿用舊切分，已檢視過的 36 筆只能用於探索比較，正式驗證需另選流程。

從 calibration 目錄執行。資料已在本機。另機可用 python3 shared/prepare.py /tmp/pilot-ladex 由固定來源重建。共用答案取自 M1_embedding/evaluation_rows.json，原始審核檔留在 shared。根目錄相容連結供舊版 calibrate.py 使用，不需重跑 M1。

1. python3 experiment.py prepare 產生兩套完全一致的編號輸入。內容僅為英文指令、單案活動清單及候選文字。
2. python3 experiment.py gemma --batch trial01 呼叫已啟動的 Ollama。
3. python3 experiment.py luna --batch trial01 準備交給獨立子代理的任務。完成 M3 說明中的派發後再評分。
4. python3 experiment.py compare --batch trial01 比較兩組與 M1。不得以參考標註補回缺少的回覆。

批次名稱不可重複。原始輸入、執行結果預設僅留本機。若需重跑，使用新名稱並保留失敗批次。此次不變更 UML 驗證器。
