# 22　流程限制模板與文獻依據

本版整合 [20 的範圍決策](20_Method_Phase1.md) 與 [19 的實作盤點](19_Constraint_Verification_Matrix.md)。配套文件為 [23　驗證規則](23_Constraint_Compilation.md)。用途為 UML 活動圖選擇性修正。已確認的需求是判定依據，參考圖只提供一種實現。

## 一、研究範圍與來源

限制是一個能在指定情境和範圍內，以業務活動、決策結果或可達狀態檢查的行為要求。以「行為定義是否已有直接對應」分類，名稱統一、欄位改寫、判定程式和情境取樣另列為研究設計。

|類別|數量|論文中可以主張的內容|
|---|---:|---|
|D　Declare 有對應語意|8|引用既有行為定義，說明記號及範圍轉換|
|A　工作流程模式改寫|1|以同步概念設計有限的先後檢查|
|P　本研究操作定義|3|說明需求、正反例與限制，不宣稱首次發明或 Declare 官方模板|

[20](20_Method_Phase1.md) 將 Absence、ExactCount 列作改寫。本版補核 D2、D3 後，兩者的**語意**皆有直接依據，專案記號仍屬改寫。這只更新來源分類，沒有重標 Gold、改分或擴增模板。

## 二、12 種模板

p 是同一範圍內的完整業務活動序列。A、B、C 代表不同活動，X 是決策點，g 是決策結果，S 是以 A 開頭的有序清單。例中的字母依先後排列，∅ 是完整空序列，未能走完的路徑不能當成 ∅。末欄為歷史 A 組限制數。

|模板|最小要求|通過例|反例|來源|A 組|
|---|---|---|---|---|---:|
|AtLeastOne(A)|A 至少一次|AA|B|D1|39|
|Absence(A)|A 零次|B|BA|D2、D3|2|
|Precedence(A,B)|每次 B 前已有 A|ABB|BA|D1|40|
|Response(A,B)|每次 A 後終有 B，不要求緊接|AAB|ABA|D1|3|
|Init(A)|首個業務活動是 A|AB|BA|D1|11|
|End(A)|末個業務活動是 A|BA|AB|D1|16|
|ExactCount(A,n)|A 恰 n 次，正整數 n|n=2 時 ABA|n=2 時 A|D2|0|
|AtMostOne(A)|A 至多一次|∅|AA|D1、D2|0|
|Synchronization(A,B,C)|同輪每次 C 前都已完成 A 及 B|BAC|ACB|A，W1 模式 3|1|
|ConcurrentEnable(A,B)|適用情境至少有一個可達狀態同時允許 A、B 開始|分叉後兩者均可開始|只允許 A 結束後做 B|P，參考 W1 模式 2|4|
|PerCycle(A,S)|至少一輪，每段投影至 S 所含活動後恰等於 S|S=ABC 時 ABCABC|ABCAB|P，研究自訂|1|
|ReturnOn(X,g,B)|命中 g 後同支線下一個業務活動為 B，控制節點可略過|拒絕→重填|拒絕→付款→重填|P，研究自訂，待接入|0|

**總計**為 117 條，出現 9 種模板，其中 53 條帶條件。可核對 [A 組原始規則](work/stability_v2/repair_abd/rules.json)。P05 已依先前裁決移除背景收件所衍生的三條。ExactCount、AtMostOne、ReturnOn 是方法設計保留項。現有 [schema](constraint_schema.json) 的 12 種仍包含暫緩的 NotCoExistence，未包含 ReturnOn。兩份清單不可互換。

## 三、標註邊界

- 一條限制只保留一項可獨立反駁的義務。只有「付款前需核准」時使用 Precedence，沒有付款不構成這條的反例。若付款必須發生，另以原文支持的 AtLeastOne 檢查。Response 的方向相反，無 A 時沒有觸發機會。
- 次數要求須有文字或經確認的補充依據。ExactCount(A,1) 不重複計為必做及上限。零次一律記 Absence(A)。D2 的 absence(1,A) 即零次，避免不同文獻參數慣例混用。
- condition、scope 是修飾欄位。條件「若高額」不自動衍生低額禁止核准。某輪預期次數可由情境推導，獨立標記測項及推導來源，不新增限制。
- 只在文字要求緊接回跳時使用 ReturnOn。允許中間業務活動、不同支線或巢狀迴圈時暫列待判或未支援。End 不區分成功與失敗終點。同步前置活動的順序無法單獨證明實際同步、並行執行或 C 必發生。
- 以 AI 提候選，人工確認引句、活動方向、條件、範圍與例外。對照 [van der Aa 等，Algorithm 1](https://research-portal.uu.nl/ws/files/245384617/978-3-030-21290-2_23.pdf) 及 [Park 等，§5](https://www.gyunam.com/publication/2026-dss-declarativenl/paper.pdf) 的活動辨識與模板、參數評估。這兩篇支持抽取與核對的思路，未替本研究決定 12 種模板或確認流程。

## 四、定義原文

- D1　Di Ciccio 與 Montali，[Declarative Process Mining](https://www.diciccio.net/claudio/preprints/DiCiccio-Montali-PMH2022-DeclarativeProcessMining.pdf#page=11)，§2 及有限軌跡公式表。用於存在、上限、首尾及有方向的時間關係。
- D2　Kala 等，[EDOC 2016，Declare 模板表](https://www.diciccio.net/claudio/preprints/Kala-etal-EDOC2016-AprioriandSequenceDeclare.pdf#page=3)。對應 exactly(n,A)、absence(1,A)、absence(2,A)。
- D3　Burattin 等，[Conformance Checking Based on Multi-Perspective Declarative Process Models](https://andrea.burattin.net/public-files/publications/2016-eswa.pdf#page=12)。採用禁止出現的語意及條件適用概念，僅對測試情境檢查。
- W1　van der Aalst 等，[Workflow Patterns](https://www.vdaalst.com/publications/p159.pdf#page=7)，Patterns 2、3。平行分流與同步的概念來源。共同啟用狀態及同輪前置測試是本研究的操作選擇。
