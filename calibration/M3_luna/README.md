# GPT-5.6 Luna

執行 luna 指令只建立 10 個任務。由 Codex 依 config.json 每案開一個全新代理，fork_turns 設 none、推理強度 low。只准讀指定 job 的 prompt.txt，直接把一次作答原樣存於同目錄 raw.txt。禁止查看其他檔案、歷史結果、分數或標註，禁止自行跑驗證。每個任務使用相同的派發指令，僅替換檔案路徑。這是指令隔離，共用檔案系統無法提供強制隔離。無法控制 seed、temperature 或取得等價推理耗時。
