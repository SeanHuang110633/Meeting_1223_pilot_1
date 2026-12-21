# deepseek-r1:14b 探索性預試

基準 b492142。Ollama 0.40.25，Q4_K_M，digest c333b7232bdb521236694ffbb5f5a6b11cc45d98e9142c73123b670fca400b09。think=False，8192 context、3072 輸出上限、溫度 0.3，依工作 ID 固定 seed。僅解析 message.content，匹配亦使用單一 JSON 圍欄規則。

獨立測通（全 GPU，8192 context） generate 通過 625 tokens、match 未通過 456 tokens、critique 通過 231 tokens、repair 通過 537 tokens。測通有 thinking 內容 4/4，圍欄 4/4。

正式批次 24 份自然生成原文及 48 份 G1 圖形紀錄已保留，192 個唯一組合，佇列清空。共 201 次呼叫，空答案 7，含 thinking 201，截斷 8。失敗與待判留供人工覆核。各階段失敗可能重疊。

截斷中有思考且答案空白 7 次。輸出 token 採 API eval_count，未拆估思考與答案各自的 token。

範圍依序為開發 P01–03、驗證 P04–07、歧義 P08。自然與控制分列，總計僅供核帳。各列以圖數為分母，評分依序是通過／違反／格式無效／待判。修好與改壞以準則為單位，分母分別是 G1 違反、已滿足且後測也可判的準則數。任一端待判或無法評估的準則排除。原 auto_summary 保留原程式分母。解析失敗含階段契約不符，依序為生成／修正／批評／匹配。截斷可與失敗重疊。呼叫依工作目錄歸屬，共用生成及原圖匹配只計 G1，G3 依賴原圖匹配。秒數加總 Ollama total_duration，非牆鐘時間。測通不計入，未含人工裁決。

|範圍|圖類|組|圖數|評分|修好|改壞|送修|批評|匹配|解析失敗|截斷|呼叫|輸入 token|輸出 token|秒|
|---|---|---|---:|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
|開發|自然|G1|9|2/1/6/0|0/3|0/21|0|0|5|0/0/0/5|0|14|4310|12570|145.32|
|開發|自然|G2|9|1/0/8/0|0/0|0/8|9|0|2|0/5/0/2|0|11|17300|13767|165.76|
|開發|自然|G3|9|2/0/7/0|0/0|0/16|7|0|1|0/5/0/0|1|8|15587|11883|143.89|
|開發|自然|G4|9|2/0/7/0|0/0|0/16|7|9|2|0/4/0/2|2|18|31943|22010|268.43|
|開發|控制|G1|9|6/3/0/0|0/13|0/176|0|0|0|0/0/0/0|0|0|0|0|0.0|
|開發|控制|G2|9|3/1/5/0|4/7|0/64|9|0|0|0/4/0/0|0|9|17256|12871|156.25|
|開發|控制|G3|9|6/0/3/0|0/0|0/126|3|0|0|0/3/0/0|0|3|6218|3729|44.69|
|開發|控制|G4|9|6/0/3/0|0/0|0/126|4|9|0|0/3/0/0|0|13|25714|11971|146.98|
|驗證|自然|G1|12|0/1/7/4|0/4|0/21|0|0|9|1/0/0/7|1|21|6488|18598|215.91|
|驗證|自然|G2|12|0/1/9/2|0/4|0/20|12|0|5|0/5/0/5|1|17|22317|19533|235.07|
|驗證|自然|G3|12|0/0/8/4|0/0|0/4|8|0|2|0/5/0/2|3|10|15608|16870|202.81|
|驗證|自然|G4|12|0/1/7/4|0/4|0/21|7|12|1|0/5/0/1|0|20|34443|18325|223.75|
|驗證|控制|G1|12|8/4/0/0|0/9|0/195|0|0|0|0/0/0/0|0|0|0|0|0.0|
|驗證|控制|G2|12|7/1/4/0|3/6|0/152|12|0|0|0/3/0/0|0|12|21809|16428|199.2|
|驗證|控制|G3|12|8/0/4/0|0/0|0/136|4|0|0|0/4/0/0|0|4|7678|4596|55.07|
|驗證|控制|G4|12|7/0/5/0|0/0|0/109|5|12|0|0/5/0/0|0|17|31795|17491|214.33|
|歧義|自然|G1|3|0/0/0/3|0/0|0/6|0|0|3|0/0/0/3|0|6|1830|8927|104.31|
|歧義|自然|G2|3|1/0/1/1|0/0|0/4|3|0|1|0/1/0/1|0|4|5255|4606|55.19|
|歧義|自然|G3|3|0/0/0/3|0/0|0/6|0|0|0|0/0/0/0|0|0|0|0|0.0|
|歧義|自然|G4|3|0/0/1/2|0/0|0/4|1|3|0|0/1/0/0|0|4|6850|2880|35.21|
|歧義|控制|G1|3|2/1/0/0|0/3|0/42|0|0|0|0/0/0/0|0|0|0|0|0.0|
|歧義|控制|G2|3|1/0/2/0|0/0|0/15|3|0|0|0/2/0/0|0|3|5030|2866|34.63|
|歧義|控制|G3|3|2/0/1/0|0/0|0/30|1|0|0|0/1/0/0|0|1|1826|1095|13.01|
|歧義|控制|G4|3|0/0/3/0|0/0|0/0|3|3|0|0/3/0/0|0|6|10183|6068|73.63|
|全部|自然|G1|24|2/2/13/7|0/7|0/48|0|0|17|1/0/0/15|1|41|12628|40095|465.55|
|全部|自然|G2|24|2/1/18/3|0/4|0/32|24|0|8|0/11/0/8|1|32|44872|37906|456.02|
|全部|自然|G3|24|2/0/15/7|0/0|0/26|15|0|3|0/10/0/2|4|18|31195|28753|346.7|
|全部|自然|G4|24|2/1/15/6|0/4|0/41|15|24|3|0/10/0/3|2|42|73236|43215|527.4|
|全部|控制|G1|24|16/8/0/0|0/25|0/413|0|0|0|0/0/0/0|0|0|0|0|0.0|
|全部|控制|G2|24|11/2/11/0|7/13|0/231|24|0|0|0/9/0/0|0|24|44095|32165|390.08|
|全部|控制|G3|24|16/0/8/0|0/0|0/292|8|0|0|0/8/0/0|0|8|15722|9420|112.77|
|全部|控制|G4|24|13/0/11/0|0/0|0/235|12|24|0|0/11/0/0|0|36|67692|35530|434.94|
|全部|合計|G1|48|18/10/13/7|0/32|0/461|0|0|17|1/0/0/15|1|41|12628|40095|465.55|
|全部|合計|G2|48|13/3/29/3|7/17|0/263|48|0|8|0/20/0/8|1|56|88967|70071|846.1|
|全部|合計|G3|48|18/0/23/7|0/0|0/318|23|0|3|0/18/0/2|4|26|46917|38173|459.46|
|全部|合計|G4|48|15/1/26/6|0/4|0/276|27|48|3|0/21/0/3|2|78|140928|78745|962.34|

## 公開範圍

review 僅供驗收，含組別。未修正控制圖、盲審資料、請求、回覆及日誌不公開。格式錯誤可能沒有 SVG。另行排除 50 份檔案。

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
- review/P03/equivalent/G2/decision.json 敏感字串
- review/P03/gold/G2/decision.json 敏感字串
- review/P03/natural_1/G2/decision.json 敏感字串
- review/P03/natural_2/G2/decision.json 敏感字串
- review/P03/natural_3/G2/decision.json 敏感字串
- review/P04/defect/G2/decision.json 敏感字串
- review/P04/equivalent/G2/decision.json 敏感字串
- review/P04/gold/G2/decision.json 敏感字串
- review/P04/natural_1/G2/decision.json 敏感字串
- review/P04/natural_2/G2/decision.json 敏感字串
- review/P04/natural_3/G2/decision.json 敏感字串
- review/P05/defect/G2/decision.json 敏感字串
- review/P05/equivalent/G2/decision.json 敏感字串
- review/P05/gold/G2/decision.json 敏感字串
- review/P05/natural_1/G2/decision.json 敏感字串
- review/P05/natural_2/G2/decision.json 敏感字串
- review/P05/natural_3/G2/decision.json 敏感字串
- review/P06/defect/G2/decision.json 敏感字串
- review/P06/defect/G4/decision.json 敏感字串
- review/P06/equivalent/G2/decision.json 敏感字串
- review/P06/gold/G2/decision.json 敏感字串
- review/P06/natural_1/G2/decision.json 敏感字串
- review/P06/natural_2/G2/decision.json 敏感字串
- review/P06/natural_3/G2/decision.json 敏感字串
- review/P06/natural_3/G4/decision.json 敏感字串
- review/P07/defect/G2/decision.json 敏感字串
- review/P07/equivalent/G2/decision.json 敏感字串
- review/P07/gold/G2/decision.json 敏感字串
- review/P07/natural_1/G2/decision.json 敏感字串
- review/P07/natural_2/G2/decision.json 敏感字串
- review/P07/natural_3/G2/decision.json 敏感字串
- review/P08/defect/G2/decision.json 敏感字串
- review/P08/equivalent/G2/decision.json 敏感字串
- review/P08/gold/G2/decision.json 敏感字串
- review/P08/natural_1/G2/decision.json 敏感字串
- review/P08/natural_2/G2/decision.json 敏感字串
- review/P08/natural_3/G2/decision.json 敏感字串
