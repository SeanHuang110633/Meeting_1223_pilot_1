# Phase 3 工具使用

在 constraint_extraction 下用 Python 3.10+ 標準庫執行。work/ 已排除 Git，原文、含引文的答案和輸出一律放在本機。範例為自編資料。舊 UML 批次與本工具獨立。

    python -X utf8 -m unittest test_phase3 -v
    python -X utf8 extract.py prepare example/source.txt
    python -X utf8 extract.py validate example/source.txt example/gold.json
    python -X utf8 extract.py compare example/source.txt example/reversed.json example/gold.json

- prepare 只建立提示。Luna 可用獨立無歷史工作階段，只傳此提示，將原始 JSON 存入 work/ 再 validate。不要在含答案的對話生成。
- run 經 127.0.0.1:11434 的 Ollama 單次請求，僅送提示及原文。指定新目錄，保存請求、回覆、候選與檢查報告。截斷、輸出無法解析或檢查失敗時保留已取得的資料，不自動重抽。只在已運行 Ollama 且模型已下載時執行下例。

    python -X utf8 extract.py run example/source.txt work/smoke01 --model gemma4:12b --seed 1

- validate 檢查此專案 Schema 所用的關鍵字、ID、參數、原文逐字證據與位置。找不到證據為錯，重複出現列出可能位置。檢查同作用域、同條件的直接次數矛盾及重複項。不證明語意或完整性。schema_build.py 是 Schema 單一來源。
- 正規化採名稱大小寫、空白及對稱參數排序，保留條件大小寫。比對一對一去重後的限制，列 TP、FP、FN、P、R、F1，分母為零輸出 null。可加 --aliases work/aliases.json 指定預先核准的英文同義名稱到 Gold 名稱的 JSON 字典，同時輸出嚴格及對齊結果。條件為文字，等價表示可能不匹配，交人工裁決。例題把先後順序顛倒，應得一對一錯一漏，F1 為 0.5。
- annotate.html 離線開啟，一案一頁。匯入來源文字、填活動 ID、反白原文、選模板並加入清單，最後下載 reference.json。只把文字主評要求放 constraints，例外放 exceptions。審核者、依據、圖解讀與測試對照另存 annotation_template.csv。頁面不自動存檔。下載後要 validate。Gold 有重複引文警示時以足以定位的更長原文重標。
- 比對不自動裁決歧義、不計算未經人工對齊的模板準確率。例外清單和未支援項須另審。模板準確率需先獨立配對原文及活動，再以模板正確數除以已對齊數。獨立測試前凍結提示、同義表、參數及裁決版本。
