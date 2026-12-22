# G3-001 ｜ Validator V2 證據更新，僅補跑 33 筆

使用者已核准本次範圍。請閱讀 coordination/README.md。本次以使用者首次直接指定的交接 commit 為信任起點。先確認該版任務與檔案，檢查是否已有進度、完成或阻塞回覆，勿重複呼叫。沿用分支 codex/remote-multimodel-pilot。舊實驗 c2ffac7，匹配重評 1473477。

1. 保留原本工作區、runs、結果與離線快取。先以 python -X utf8 -B tests/test_integrated_v2.py 及 python -X utf8 -B tools/check_g3_handoff.py 檢查。若本機缺輸入或版本不同，先回報。不要啟動原有全批次 Runner。
2. 以 results/validator_v2_pilot/rerun.csv 為唯一白名單。Qwen3 14B 九筆、DeepSeek R1 14B 九筆、Gemma 3 12B 十五筆，全部只修 G3。以 results/ 加上 source 定位 G1。用 evidence_key 讀同目錄 evidence.json 的 updated。25 筆是阻塞，8 筆是移除警告。P04 零筆。不要使用舊 28 筆候選或 P04 的舊重跑清單。
3. 先離線對照私有 runs 的 G1、原 G3 請求與舊 evidence，核對模型 digest、seed、推論設定與提示。建立獨立可續跑的精簡工具，僅替換原請求的 evidence 欄位，保留原本准許的 criteria，禁止傳入 Gold 圖、舊答案、其他實驗、整份證據檔與本對話。每筆新會話。若任何請求除證據外不同，標記 BLOCKED，不自行改用替代模型。DeepSeek P06 生成一有匹配鍵不符，首次阻塞可單憑圖確認，不猜補匹配。
4. 依序用本地 Ollama 執行。每筆最多一次新修圖，僅在新圖有必要時另一次活動匹配。先重用完全相同的快取，記錄輸入雜湊與完成狀態，逾時不自動重試。G1、G2、G4 不呼叫。用 tools/integrated_validator.py 的 review_graph 評估，新匹配回覆用 raw 參數或以 tools/match_compat_v2.py 解析後提供節點匹配。無效或缺失保留原因，禁止猜補。除本任務外不增加呼叫。
5. 在 results/g3_001/ 另存逐筆前後評分、衍生圖、阻塞證據、差異摘要、實際修圖及匹配次數和 token。原 G3 對照取 scores.csv 的 integrated，另列 G1 基準，按模型與案例列修好、改壞、未變、待判。未完成不可列失敗或通過。檢查隱私後只提交本次工具及可公開結果，push 並依 README 回報。不要自行擴大樣本或派下一輪。
