# gemma3:12b 探索性預試

基準 b492142。Ollama 0.40.25，Q4_K_M，digest b92b218582c521ba287f38f1d6057dcd3c6cbff036f13cac97b5d861f5e58ec3。think=False，8192 context、3072 輸出上限、溫度 0.3，依工作 ID 固定 seed。僅解析 message.content，匹配亦使用單一 JSON 圍欄規則。

獨立測通（全 GPU，8192 context） generate 通過 179 tokens、match 通過 19 tokens、critique 通過 11 tokens、repair 通過 194 tokens。測通有 thinking 內容 0/4，圍欄 4/4。

正式批次 24 份自然生成原文及 48 份 G1 圖形紀錄已保留，192 個唯一組合，佇列清空。共 232 次呼叫，空答案 0，含 thinking 0，截斷 0。失敗與待判留供人工覆核。各階段失敗可能重疊。

截斷中有思考且答案空白 0 次。輸出 token 採 API eval_count，未拆估思考與答案各自的 token。

範圍依序為開發 P01–03、驗證 P04–07、歧義 P08。自然與控制分列，總計僅供核帳。各列以圖數為分母，評分依序是通過／違反／格式無效／待判。修好與改壞以準則為單位，分母分別是 G1 違反、已滿足且後測也可判的準則數。任一端待判或無法評估的準則排除。原 auto_summary 保留原程式分母。解析失敗含階段契約不符，依序為生成／修正／批評／匹配。截斷可與失敗重疊。呼叫依工作目錄歸屬，共用生成及原圖匹配只計 G1，G3 依賴原圖匹配。秒數加總 Ollama total_duration，非牆鐘時間。測通不計入，未含人工裁決。

|範圍|圖類|組|圖數|評分|修好|改壞|送修|批評|匹配|解析失敗|截斷|呼叫|輸入 token|輸出 token|秒|
|---|---|---|---:|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
|開發|自然|G1|9|0/0/9/0|0/0|0/0|0|0|6|0/0/0/0|0|15|4782|3252|34.99|
|開發|自然|G2|9|0/0/9/0|0/0|0/0|9|0|6|0/0/0/0|0|15|18612|5124|60.06|
|開發|自然|G3|9|0/0/9/0|0/0|0/0|9|0|6|0/0/0/0|0|15|18858|5140|57.92|
|開發|自然|G4|9|0/0/9/0|0/0|0/0|9|9|6|0/0/0/0|0|24|35964|5235|62.55|
|開發|控制|G1|9|6/3/0/0|0/13|0/176|0|0|0|0/0/0/0|0|0|0|0|0.0|
|開發|控制|G2|9|4/2/3/0|0/7|0/91|9|0|0|0/0/0/0|0|9|17673|5377|62.92|
|開發|控制|G3|9|7/1/1/0|4/7|0/146|3|0|0|0/0/0/0|0|3|6362|2025|22.77|
|開發|控制|G4|9|6/3/0/0|0/13|0/176|0|9|0|0/0/0/0|0|9|17556|99|5.64|
|驗證|自然|G1|12|0/0/9/3|0/0|0/3|0|0|9|0/0/0/0|0|21|6992|5027|54.22|
|驗證|自然|G2|12|0/0/9/3|0/0|0/3|12|0|9|0/0/0/0|0|21|24163|7908|92.06|
|驗證|自然|G3|12|0/0/9/3|0/0|0/3|9|0|7|0/0/0/0|0|16|20771|6516|73.52|
|驗證|自然|G4|12|0/0/9/3|0/0|0/3|9|12|7|0/0/0/0|0|28|42766|6577|80.62|
|驗證|控制|G1|12|8/4/0/0|0/9|0/195|0|0|0|0/0/0/0|0|0|0|0|0.0|
|驗證|控制|G2|12|7/2/3/0|3/6|0/141|12|0|0|0/0/0/0|0|12|22274|7688|88.86|
|驗證|控制|G3|12|8/2/2/0|0/3|0/159|4|0|0|0/0/0/0|0|4|7838|2854|32.21|
|驗證|控制|G4|12|7/3/2/0|0/6|0/168|2|12|0|0/0/0/0|0|14|25829|1633|27.81|
|歧義|自然|G1|3|1/2/0/0|0/6|0/39|0|0|3|0/0/0/0|0|6|1977|1329|14.45|
|歧義|自然|G2|3|1/2/0/0|0/6|0/39|3|0|3|0/0/0/0|0|6|5863|1896|22.31|
|歧義|自然|G3|3|1/2/0/0|0/6|0/39|2|0|2|0/0/0/0|0|4|4106|1322|14.88|
|歧義|自然|G4|3|1/2/0/0|0/6|0/39|0|3|0|0/0/0/0|0|3|5167|33|1.8|
|歧義|控制|G1|3|2/1/0/0|0/3|0/42|0|0|0|0/0/0/0|0|0|0|0|0.0|
|歧義|控制|G2|3|2/1/0/0|0/3|0/42|3|0|0|0/0/0/0|0|3|5180|1784|20.79|
|歧義|控制|G3|3|3/0/0/0|3/3|0/42|1|0|0|0/0/0/0|0|1|1880|756|8.35|
|歧義|控制|G4|3|2/1/0/0|0/3|0/42|0|3|0|0/0/0/0|0|3|5141|33|1.74|
|全部|自然|G1|24|1/2/18/3|0/6|0/42|0|0|18|0/0/0/0|0|42|13751|9608|103.65|
|全部|自然|G2|24|1/2/18/3|0/6|0/42|24|0|18|0/0/0/0|0|42|48638|14928|174.43|
|全部|自然|G3|24|1/2/18/3|0/6|0/42|20|0|15|0/0/0/0|0|35|43735|12978|146.32|
|全部|自然|G4|24|1/2/18/3|0/6|0/42|18|24|13|0/0/0/0|0|55|83897|11845|144.97|
|全部|控制|G1|24|16/8/0/0|0/25|0/413|0|0|0|0/0/0/0|0|0|0|0|0.0|
|全部|控制|G2|24|13/5/6/0|3/16|0/274|24|0|0|0/0/0/0|0|24|45127|14849|172.57|
|全部|控制|G3|24|18/3/3/0|7/13|0/347|8|0|0|0/0/0/0|0|8|16080|5635|63.33|
|全部|控制|G4|24|15/7/2/0|0/22|0/386|2|24|0|0/0/0/0|0|26|48526|1765|35.19|
|全部|合計|G1|48|17/10/18/3|0/31|0/455|0|0|18|0/0/0/0|0|42|13751|9608|103.65|
|全部|合計|G2|48|14/7/24/3|3/22|0/316|48|0|18|0/0/0/0|0|66|93765|29777|347.01|
|全部|合計|G3|48|19/5/21/3|7/19|0/389|28|0|15|0/0/0/0|0|43|59815|18613|209.65|
|全部|合計|G4|48|16/9/20/3|0/28|0/428|20|48|13|0/0/0/0|0|81|132423|13610|180.16|

## 公開範圍

review 僅供驗收，含組別。未修正控制圖、盲審資料、請求、回覆及日誌不公開。格式錯誤可能沒有 SVG。另行排除 49 份檔案。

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
