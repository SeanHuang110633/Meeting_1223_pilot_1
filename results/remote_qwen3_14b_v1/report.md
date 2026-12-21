# qwen3:14b 探索性預試

基準 b492142。Ollama 0.40.25，Q4_K_M，digest bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8。think=False，8192 context、3072 輸出上限、溫度 0.3，依工作 ID 固定 seed。僅解析 message.content，匹配亦使用單一 JSON 圍欄規則。

獨立測通（全 GPU，8192 context） generate 通過 157 tokens、match 未通過 36 tokens、critique 通過 8 tokens、repair 通過 170 tokens。測通有 thinking 內容 0/4，圍欄 0/4。

正式批次 24 份自然生成原文及 48 份 G1 圖形紀錄已保留，192 個唯一組合，佇列清空。共 232 次呼叫，空答案 0，含 thinking 0，截斷 0。失敗與待判留供人工覆核。各階段失敗可能重疊。

範圍依序為開發 P01–03、驗證 P04–07、歧義 P08。自然與控制分列，總計僅供核帳。各列以圖數為分母，評分依序是通過／違反／格式無效／待判。修好與改壞以準則為單位，分母分別是 G1 違反、已滿足且後測也可判的準則數。任一端待判或無法評估的準則排除。原 auto_summary 保留原程式分母。解析失敗含階段契約不符，依序為生成／修正／批評／匹配。截斷可與失敗重疊。呼叫依工作目錄歸屬，共用生成及原圖匹配只計 G1，G3 依賴原圖匹配。秒數加總 Ollama total_duration，非牆鐘時間。測通不計入，未含人工裁決。

|範圍|圖類|組|圖數|評分|修好|改壞|送修|批評|匹配|解析失敗|截斷|呼叫|輸入 token|輸出 token|秒|
|---|---|---|---:|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
|開發|自然|G1|9|3/0/6/0|0/0|0/24|0|0|4|0/0/0/0|0|13|4302|3879|45.17|
|開發|自然|G2|9|3/0/6/0|0/0|0/24|9|0|3|0/0/0/0|0|12|18507|4672|57.42|
|開發|自然|G3|9|3/0/5/1|0/0|0/24|6|0|4|0/0/0/0|0|10|15199|3321|39.92|
|開發|自然|G4|9|3/0/6/0|0/0|0/24|9|9|3|0/0/0/0|0|21|37810|7243|90.63|
|開發|控制|G1|9|6/3/0/0|0/13|0/176|0|0|0|0/0/0/0|0|0|0|0|0.0|
|開發|控制|G2|9|7/0/2/0|3/3|0/131|9|0|0|0/0/0/0|0|9|17373|4169|51.84|
|開發|控制|G3|9|7/1/1/0|6/10|0/171|3|0|0|0/0/0/0|0|3|6257|1670|20.04|
|開發|控制|G4|9|5/1/3/0|0/4|0/122|9|9|0|0/0/0/0|0|18|36187|6939|87.36|
|驗證|自然|G1|12|0/0/6/6|0/0|0/9|0|0|9|0/0/0/8|0|21|6768|6111|70.81|
|驗證|自然|G2|12|0/0/6/6|0/0|0/9|12|0|8|0/0/0/8|0|20|24317|6559|80.06|
|驗證|自然|G3|12|0/0/5/7|0/0|0/9|6|0|4|0/0/0/4|0|10|13955|3738|44.81|
|驗證|自然|G4|12|0/0/6/6|0/0|0/9|12|12|11|0/0/0/11|0|35|50427|12370|152.5|
|驗證|控制|G1|12|8/4/0/0|0/9|0/195|0|0|0|0/0/0/0|0|0|0|0|0.0|
|驗證|控制|G2|12|9/2/1/0|1/6|0/171|12|0|0|0/0/0/0|0|12|21965|5700|70.22|
|驗證|控制|G3|12|9/2/1/0|1/6|0/183|4|0|0|0/0/0/0|0|4|7730|2002|23.95|
|驗證|控制|G4|12|8/1/3/0|0/2|0/155|7|12|0|0/0/0/0|0|19|36570|5609|71.78|
|歧義|自然|G1|3|1/0/0/2|0/0|0/19|0|0|2|0/0/0/2|0|5|1696|1318|15.27|
|歧義|自然|G2|3|3/0/0/0|0/0|0/19|3|0|0|0/0/0/0|0|3|5120|1536|18.64|
|歧義|自然|G3|3|1/0/0/2|0/0|0/19|0|0|0|0/0/0/0|0|0|0|0|0.0|
|歧義|自然|G4|3|1/0/1/1|0/0|0/17|3|3|1|0/0/0/1|0|7|10752|2425|30.12|
|歧義|控制|G1|3|2/1/0/0|0/3|0/42|0|0|0|0/0/0/0|0|0|0|0|0.0|
|歧義|控制|G2|3|2/0/1/0|3/3|0/27|3|0|0|0/0/0/0|0|3|5069|1514|18.53|
|歧義|控制|G3|3|3/0/0/0|3/3|0/42|1|0|0|0/0/0/0|0|1|1839|538|6.4|
|歧義|控制|G4|3|2/0/1/0|3/3|0/27|3|3|0|0/0/0/0|0|6|10498|2248|28.15|
|全部|自然|G1|24|4/0/12/8|0/0|0/52|0|0|15|0/0/0/10|0|39|12766|11308|131.25|
|全部|自然|G2|24|6/0/12/6|0/0|0/52|24|0|11|0/0/0/8|0|35|47944|12767|156.12|
|全部|自然|G3|24|4/0/10/10|0/0|0/52|12|0|8|0/0/0/4|0|20|29154|7059|84.73|
|全部|自然|G4|24|4/0/13/7|0/0|0/50|24|24|15|0/0/0/12|0|63|98989|22038|273.25|
|全部|控制|G1|24|16/8/0/0|0/25|0/413|0|0|0|0/0/0/0|0|0|0|0|0.0|
|全部|控制|G2|24|18/2/4/0|7/12|0/329|24|0|0|0/0/0/0|0|24|44407|11383|140.59|
|全部|控制|G3|24|19/3/2/0|10/19|0/396|8|0|0|0/0/0/0|0|8|15826|4210|50.39|
|全部|控制|G4|24|15/2/7/0|3/9|0/304|19|24|0|0/0/0/0|0|43|83255|14796|187.28|
|全部|合計|G1|48|20/8/12/8|0/25|0/465|0|0|15|0/0/0/10|0|39|12766|11308|131.25|
|全部|合計|G2|48|24/2/16/6|7/12|0/381|48|0|11|0/0/0/8|0|59|92351|24150|296.71|
|全部|合計|G3|48|23/3/12/10|10/19|0/448|20|0|8|0/0/0/4|0|28|44980|11269|135.12|
|全部|合計|G4|48|19/2/20/7|3/9|0/354|43|48|15|0/0/0/12|0|106|182244|36834|460.53|

## 公開範圍

review 僅供驗收，含組別。未修正控制圖、盲審資料、請求、回覆及日誌不公開。格式錯誤可能沒有 SVG。另行排除 58 份檔案。

- review/P01/defect/G2/decision.json 敏感字串
- review/P01/equivalent/G2/decision.json 敏感字串
- review/P01/gold/G2/decision.json 敏感字串
- review/P01/natural_1/G2/decision.json 敏感字串
- review/P01/natural_2/G2/decision.json 敏感字串
- review/P01/natural_3/G2/decision.json 敏感字串
- review/P02/defect/G2/decision.json 敏感字串
- review/P02/equivalent/G2/decision.json 敏感字串
- review/P02/gold/G2/decision.json 敏感字串
- review/P02/natural_1/G2/decision.json 敏感字串
- review/P02/natural_2/G2/decision.json 敏感字串
- review/P02/natural_3/G2/decision.json 敏感字串
- review/P03/defect/G2/decision.json 敏感字串
- review/P03/defect/G4/decision.json 原文連續十詞重合
- review/P03/equivalent/G2/decision.json 敏感字串
- review/P03/equivalent/G4/decision.json 原文連續十詞重合
- review/P03/gold/G2/decision.json 敏感字串
- review/P03/gold/G4/decision.json 敏感字串
- review/P03/natural_1/G2/decision.json 敏感字串
- review/P03/natural_2/G2/decision.json 敏感字串
- review/P03/natural_3/G2/decision.json 敏感字串
- review/P03/natural_3/G4/decision.json 原文連續十詞重合
- review/P04/defect/G2/decision.json 敏感字串
- review/P04/equivalent/G2/decision.json 敏感字串
- review/P04/gold/G2/decision.json 敏感字串
- review/P04/natural_1/G2/decision.json 敏感字串
- review/P04/natural_1/G4/decision.json 敏感字串
- review/P04/natural_2/G2/decision.json 敏感字串
- review/P04/natural_3/G2/decision.json 敏感字串
- review/P05/defect/G2/decision.json 敏感字串
- review/P05/equivalent/G2/decision.json 敏感字串
- review/P05/gold/G2/decision.json 敏感字串
- review/P05/natural_1/G2/decision.json 敏感字串
- review/P05/natural_2/G2/decision.json 敏感字串
- review/P05/natural_3/G2/decision.json 敏感字串
- review/P06/defect/G2/decision.json 敏感字串
- review/P06/equivalent/G2/decision.json 敏感字串
- review/P06/equivalent/G4/decision.json 敏感字串
- review/P06/gold/G2/decision.json 敏感字串
- review/P06/natural_1/G2/decision.json 敏感字串
- review/P06/natural_2/G2/decision.json 敏感字串
- review/P06/natural_3/G2/decision.json 敏感字串
- review/P07/defect/G2/decision.json 敏感字串
- review/P07/defect/G4/decision.json 敏感字串
- review/P07/equivalent/G2/decision.json 敏感字串
- review/P07/gold/G2/decision.json 敏感字串
- review/P07/natural_1/G2/decision.json 敏感字串
- review/P07/natural_1/G4/decision.json 敏感字串
- review/P07/natural_2/G2/decision.json 敏感字串
- review/P07/natural_2/G4/decision.json 敏感字串
- review/P07/natural_3/G2/decision.json 敏感字串
- review/P07/natural_3/G4/decision.json 敏感字串
- review/P08/defect/G2/decision.json 敏感字串
- review/P08/equivalent/G2/decision.json 敏感字串
- review/P08/gold/G2/decision.json 敏感字串
- review/P08/natural_1/G2/decision.json 敏感字串
- review/P08/natural_2/G2/decision.json 敏感字串
- review/P08/natural_3/G2/decision.json 敏感字串
