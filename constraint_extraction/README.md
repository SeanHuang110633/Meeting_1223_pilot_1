# UML 活動圖的流程限制抽取｜正式方法與預試紀錄

**目前方法見 [32 正式協議](32_Formal_Protocol.md)，最新遠端驗收見 [33 筆覆核](../results/g3_001/local_review.md)**。歷史決策見 [研究者決策單](00_Review.md)。Phase 1、2 的四項決議已核准。此目錄不依賴遠端推論，也不覆寫任何已審定資料。原有 P01～P15 僅供開發校準。

|階段|文件|用途|
|---|---|---|
|1|[01 限制定義](01_Constraint_Definition.md)|決定抽什麼、怎麼計數|
|1|[02 模板表](02_Constraint_Template_Matrix.md)|用正反例判斷模板，查既有程式支援度|
|1|[03 文獻對照](03_Literature_Mapping.md)|區分引用、改寫和自訂|
|2|[04 抽取規範](04_Extraction_Guidelines.md)|模型與人工共用的判讀順序|
|2|[05 標註規範](05_Annotation_Guidelines.md)|建立獨立參考答案與裁決紀錄|
|2|[06 案例](06_Extraction_Examples.md)|從原文到判定，含一份可填寫的範例|
|2|[空白標註表](annotation_template.csv)|一列一個候選要求，多段證據可共用一列|


[Phase 3 操作手冊](07_Tools.md) · [獨立標註介面](annotate.html) · [固定提示](extract_prompt.txt) · [JSON Schema](constraint_schema.json)

[Phase 4 裁決](08_Phase4_Review.md) · [抽取校準結果](09_Phase4_Results.md)

[Phase 4 第二輪比較](10_Phase4_Calibration.md)

[第三輪判準](11_Scoring.md) · [三輪比較](12_Phase4_Round3.md)

[第二輪提示重複抽取與穩定性](13_Stability.md)

[多數決與漏抽分析](14_Voting.md)

[三組限制觸發實驗](15_Trigger.md)

[可信度篩選三組比較](16_Filter_ABD.md)

[七組實際修圖比較](17_Repair.md)

## 方法收斂

- [22　流程限制模板與文獻依據](22_Constraint_Catalog.md)
- [23　從限制到驗證規則](23_Constraint_Compilation.md)

- [24　已確認的正式範圍與轉換規則](24_Confirmed_Scope.md)

- [25　活動語意匹配與人工覆核規則](25_Activity_Matching_Review.md) · [覆核表](25_Review_Log.csv)

- [26　半自動限制抽取方法](26_Semi_Automatic_Extraction.md) · [審核紀錄表](26_Extraction_Log.csv)

## 正式實驗凍結準備

- [27　研究方法與範圍](27_Method_Baseline.md)
- [28　方法與程式差異](28_Implementation_Audit.md)
- [29　凍結驗收清單](29_Freeze_Checklist.md)

正式方法與本機驗收請先看 [30](30_Local_Acceptance.md)，核定決議見 [27](27_Method_Baseline.md)。

[31　匹配與遠端 G3-001 核帳](31_Matching_and_G3_Audit.md)

[32　正式實驗方法及本機執行方式](32_Formal_Protocol.md)

公開版可在專案根目錄執行 `python3 -B tools/audit_g3_001.py` 和 `python3 -B tools/check_g3_handoff.py`。在本目錄執行 `python3 -B -m unittest test_runner test_phase3` 可測試合成流程。完整測試另需本機 work、runs、private_sources 及 Luna 校準檔，未公開原始語料及完整模型對話。
