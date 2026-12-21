請先閱讀 remote/README.md。你負責 Windows SSH 遠端建置、監控與回傳，實驗輸出只能由本機 Ollama 生成。先檢查主機、GPU、可用顯存、磁碟、Python、Git、Ollama、GitHub 登入及 origin，確認 SeanHuang110633/Meeting_1223_pilot_1。用 git push --dry-run origin HEAD:refs/heads/codex/remote-gemma4-p01-p08 預檢權限。不要顯示金鑰或驗證碼。

先完成手冊第一階段，確認雜湊、離線測試、Gemma 4 12B JSON 測試及 GPU 使用。缺軟體或登入需要我介入時列明原因，勿自行換模型、改 Gold 或評分程式。回報結果，等我確認再正式啟動。正式執行照手冊使用 SSH 離線後仍能運作的排程、留存紀錄、斷點續跑，結束後檢查 192 筆並按手冊整理推送結果分支，回報 commit。不要自行代答、重抽錯誤樣本或上傳原始 runs。
