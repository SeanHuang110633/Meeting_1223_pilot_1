# Windows GPU 預試

沿用 validation_v1 佇列，改用 Ollama 本機 API。使用 Python 3.10+、獨立 Git 副本、短路徑與 UTF-8。clone 時設定 -c core.autocrlf=false 避免凍結檔案變更。

第一階段在倉庫根目錄依序執行，任一步失敗就先查原因。

    python -X utf8 remote/pilot.py fetch
    python -X utf8 remote/pilot.py check
    python -X utf8 remote/pilot.py offline
    python -X utf8 -m unittest discover -s tests
    ollama pull gemma4:12b
    python -X utf8 remote/pilot.py smoke
    ollama ps

fetch 從固定版本還原 P01–P08 原文與參考圖，逐檔驗 SHA-256。offline 使用測試替身。smoke 只測 JSON。若模型不支援參數或無法使用 GPU，回報後處理。Ollama 只用 127.0.0.1:11434。

## 正式批次

收到啟動指示後，用相同 Windows 帳號建立工作排程，工作目錄為倉庫根目錄，指定實際 Python 完整路徑。確認 SSH 離線後仍可執行並存取 Ollama。只開一個實例，記錄輸出與錯誤至 runs。監控 exchange/*.out 數量、usage.csv 與結束代碼。

    python -X utf8 -u remote/pilot.py run

用相同指令從 runs/remote_gemma4_12b_v1 續跑。每次獨立請求。think=false、8192 context、3072 輸出上限、溫度 0.3、依工作編號固定 seed。所有階段含語意匹配均用 Gemma。P01–P03 使用修訂版驗證器，這是跨模型重現。

24 次初始生成僅含原文、變數及格式。每案 3 張自然圖加 3 張控制圖，各跑 G1～G4。G3 用原圖匹配和演算法證據，G4 用語意批評及格式檢查。P01–P03 開發、P04–P07 驗證、P08 歧義分開報告。檢查 192 個唯一組合、全部工作完成、截斷與解析失敗，保留失敗樣本。Token 以 usage.csv 為準。

## 回傳

從 runs/remote_gemma4_12b_v1 複製 auto_detail.csv、auto_summary.csv、usage.csv、engine.json、protocol.json 到 results/remote_gemma4_12b_v1。另交付經檢查的模型輸出圖及評估資料供驗收。盲測圖與組別對照表分開保管。禁止上傳原文、完整提示、日誌、憑證、blind_key.json。檢查私人資料及逐字來源後只加入指定檔案，推送 codex/remote-gemma4-p01-p08 分支，勿覆寫 main。
