# 03　文獻如何支撐本方法

D 直接沿用已定義的行為語意，A 調整既有方法，P 為自行制定的操作規則。此分類來自先前 Step 1。文獻支持某種行為概念，不等於認證本專案程式或計數政策。

|代號與來源|可採用的做法|借用界線|
|---|---|---|
|S1 [Di Ciccio & Montali，2022，Process Mining Handbook，§2、Table 1](https://www.diciccio.net/claudio/preprints/DiCiccio-Montali-PMH2022-DeclarativeProcessMining.pdf)|D 以允許和禁止的序列定義存在性及先後關係|無法據此唯一決定長文的切分或次數假設|
|S2 [van der Aa 等，CAiSE 2019，Algorithm 1](https://research-portal.uu.nl/ws/portalfiles/portal/245384617/978-3-030-21290-2_23.pdf)|A 先識別活動，依語序、否定、必要性判斷關係方向|借用決策線索，未重製其 NLP 管線|
|S3 [Park 等，Decision Support Systems 203，2026，114627](https://www.sciencedirect.com/science/article/pii/S0167923626000163) 與 [作者稿 §4.1、§5、§6.1](https://www.gyunam.com/publication/2026-dss-declarativenl/paper.pdf)|A 分開檢查模板與有方向的活動參數，處理活動同義及歧義。969 組、11 模板|期刊所述元件假設一句一條。本案另處理跨句及複合要求。候選 13 種表示並非 Park 的清單|
|S4 [Bellan 等，PET 2022，§3](https://arxiv.org/pdf/2203.04860)|A 分開標活動、條件及流程關係|借用標註思路，案例來自 LADEX 收錄的 PAGED|
|S5 [Burattin 等，Expert Systems with Applications 2016](https://andrea.burattin.net/public-files/publications/2016-eswa.pdf)|A 以資料條件界定適用範圍|本案只使用有限情境，不聲稱完整 MP-Declare|
|S6 [van der Aalst 等，Workflow Patterns，Patterns 2、3](https://www.vdaalst.com/publications/p159.pdf)|A/P 區分平行分流與同步|同時可啟用是本研究操作測試，無法證明完整並行語意|
|S7 [ISTQB CTFL 4.0.1，§4.2.2、4.2.3](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf)|A 用邊界值及決策表選擇測試資料|只用於測試設計，不作為抽取正確性的證據|

P 類另包含原文和參考圖分層、歧義處理、重述去重、跨輪投影及主評納入條件。上述規定已由研究者審定。1027 的 16 案校準結果僅說明早期工作可操作，不代表本版已通過獨立評估。
