# 32　正式實驗方法定稿與本機驗收

方法定稿，實驗版本尚未凍結。[研究協議](27_Method_Baseline.md)與本文件共同適用。P01～P15 及本次合成資料只作開發驗收，不進正式測試集。

## 研究設計

- RQ1 檢查演算法辨識需求違規的能力。原圖只計一次，盲審為獨立依據。看 G1 的混淆矩陣、覆蓋率、漏報和未送修，另核對反例是否指出真實錯誤。其他策略欄若重列原圖判定，不能重複加總。
- RQ2 比較一般修正、證據觸發和模型批評能否修好錯圖並保留對圖。模型、案例、生成序號配對，同一個 G1 分給三組，不串接修圖。自然生成與人工控制分表，重複生成不視為新增獨立案例。
- 原文每案抽取一次，依 [26](26_Semi_Automatic_Extraction.md) 逐條核定、反向查漏。母準則與活動映射在生圖前固定。variables 僅含變數定義，criteria 只含核定業務文字，這兩欄需人工查核。正式規格不接受參考圖、測項或答案作為可見文字。
- 採 [24](24_Confirmed_Scope.md) 的 11 種模板。發生與次數採 AtLeastOne、Absence、AtMostOne、ExactCount。順序採 Init、End、Precedence、Response。平行與輪次採 ConcurrentEnable、Synchronization、PerCycle。條件、範圍為參數。僅驗有限情境，未涵蓋與不適用需分開記錄。
- [正式驗證入口](formal.py) 先檢查可讀性、結構、阻塞，再核對限制。[活動匹配](25_Activity_Matching_Review.md) 先使用核定對應。未知名稱僅向指定匹配模型提供詞表及候選，若模型解讀才導致違規則保留待判。未設定匹配模型時不自動呼叫或換模型。
- G1 僅取得文字、變數與格式。G2 可讀即修一次。G3 只附當次反例，有可靠證據才修。G4 先獨立批評，具體問題才送修。硬性結構錯誤三組一律修一次，G4 此時免批評。G1 不可讀則各組保留資料失敗。新圖不再觸發第二次修圖。
- 執行器每次傳一則 user 訊息，無工具、歷史或其他組結果。每輪固定 seed、溫度 0、上下文 8192、輸出上限 2048。此為本機驗收參數，跨模型正式設定另行登記。模型未回覆或截斷保留成本與缺件，不自動重試。G1 缺件中止該輪，批次母清單需另列。批評解析失敗保留原圖並標示；修圖回覆缺少可讀 diagram 計資料無效。
- 盲審按原文判定，隱藏模型、組別與自動分數。資料不可讀由程式另列 invalid。能顯示的圖按 pass、failed、invalid、pending 判定。先逐圖再核對等義性，兩張都正確不直接視為等義。相同內容共用判定。changed 為去除節點 ID 後的表示差異，不代表語意改變。
- 整體通過率計入無效及待判，純語意只計明確通過和違規，無回覆另列。修好率分母為原失敗與無效，改壞和不必要送修分母為原通過。零分母為 null。分組保留樣本數和缺件數。成本按階段計算，G1 共用一次。匹配包含事後評分的呼叫，不直接算作修圖次數。

## 執行方式

在 constraint_extraction 執行。各輪新建不同輸出目錄。以下為合成範例，使用服務端已安裝的模型，前兩行會呼叫本機 Ollama。

```sh
python3 -B formal_runner.py example/formal_reviewed.json ../runs/demo1 --model gemma3:4b --matcher-model gemma3:4b --seed 42
python3 -B formal_runner.py example/formal_reviewed.json ../runs/demo2 --model gemma3:4b --matcher-model gemma3:4b --seed 42 --control example/formal_candidate.json
python3 -B audit_requests.py ../runs/demo1 ../runs/demo2
python3 -B formal_review.py export ../runs/blind_demo ../runs/demo1 ../runs/demo2
python3 -B formal_review.py report ../runs/blind_demo ../runs/blind_demo/blind/ratings.csv
```

僅交付 blind 子目錄，勿交付上層 private.json 或原始 runs。先填 ratings.csv 的 verdict 與 minutes，完成後再給 pairs.csv 供填 yes、no 或 pending 和分鐘數。最後一行於評分完成後執行。額外抽取與人工核定成本用 --costs 傳入 JSON 陣列，每筆含唯一 id、stage、calls、tokens、minutes，共用成本沿用同一 ID。未填的外部成本不代表零成本。輸出 report.json，保留原始評估不回填。

## 本機驗收

- Gemma 3 4B 的合成資料兩輪均已核對完整請求、種子、觸發、雜湊與單訊息隔離。生成輪 G3 保留，G2 修一次，G4 批評後修一次。控制輪原圖缺登記收件，5001 觸發 G3，未附 5000 的未違規情境。三個修正回覆均缺失邊所指節點，正確列資料無效。
- 8 次呼叫共 5670 tokens。第一輪 3148、第二輪 2522。沒有新抽取或匹配成本。單獨的匹配驗收見 [31](31_Matching_and_G3_Audit.md)。本次使用 Gemma 測本機傳輸，未實測 Luna 即時批次。
- 8 份組別輸出扣除 3 份資料無效及 1 份重複圖，共 4 張匿名 SVG 及 JSON。已查無組別、模型、評分及證據欄位。測試用待判表僅驗證報表可讀，非人員評分。另以已知答案的小表測分母及成本。59 項限制與流程測試、37 項專案測試全部通過。
- 本機原始結果保存在 runs/formal_local_smoke_01、runs/formal_local_smoke_02、runs/formal_local_blind。均不提交公開倉庫。
- 版本凍結前須核帳遠端缺件及人工覆核，另確認正式資料切分、樣本、模型與參數、核定表及版本雜湊。未以本次測通結果推論方法優劣。
