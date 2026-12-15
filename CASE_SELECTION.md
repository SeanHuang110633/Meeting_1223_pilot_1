# Pilot 案例候選與選取結果

日期：2026-12-15。狀態：候選已核對原文與來源圖；尚未建立本研究 Gold、尚未執行生成或修正實驗。

## 選取方式

- 優先使用公開論文的文字與參考圖，依需求可判讀性、格式可轉換性、控制關係種類篩選。
- 先確認案例與判斷規則，再觀察模型結果；不依模型是否失敗選案例。
- 這次是工具與方法可行性預試，選三個容易核對的案例，分別隔離條件、平行、迴圈問題。不把它們當作困難度分級，也不據此推論整個領域。
- 原先約 5–15 個活動只是篩選建議。這次三個首選原圖均只有 4 個活動，刻意保留為小型診斷案例；較複雜備選 #341 有 13 個活動。若首選全部容易通過，應如實報告，再決定是否擴大。
- 原始來源圖不是本研究已核定 Gold。自然語言歧義與來源圖缺陷必須先記錄、釐清。

## 取得與核對範圍

- 已取得 LADEX 與 LATO 公開倉庫，確認 LADEX–PAGED 有 200 份流程文字及 200 份參考圖。
- 對 LADEX 文字做關鍵字篩選，並重點閱讀候選及排除案例的完整文字與圖連線。不是對 200 個案例全部完成語意審查。
- 已閱讀 LATO 標註說明，抽查 BP、US、FSD 的文字與 PlantUML。沒有把所有 LATO 案例逐份審完。
- LATO 的 US 檔有 220 筆記錄；README 所稱 22 組 user stories 是資料集合層級，不能寫成只有 22 筆案例。

## 三個首選

### P01：高額採購發票核准（LADEX–PAGED #27）

- 內容：形式檢查發票 → 核對發票正確性 → 金額超過 5,000 美元時核准 → 觸發付款 → 結束；未超過門檻時略過核准。
- 原圖規模：4 個 entity 活動、1 個條件節點、起點及終點；共 7 個唯一節點、7 條連線。
- 適合觀察：條件是否套到正確活動；是否把選做的核准畫成每次必做。
- 正確變體候選：加入明確 merge，維持核准條件與付款行為；在同一欄位表達等義條件。
- 錯誤變體候選：把高額路徑導向略過核准，並維持低額路徑原狀。正式製作時只注入一項已確認的違反。
- 待確認：原文用 otherwise continue 表示略過核准，原圖旁路沒有標條件。Gold 草稿擬明寫低額（含等於 5,000）走旁路。沒有付款失敗、拒絕核准等要求，不能另加進評分。
- 文字：[27_PD.txt](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Process_Description/27_PD.txt)
- 來源圖：[27.txt](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Acitivty_Diagrams/27.txt)

### P02：經銷商出貨與收款（LADEX–PAGED #1049）

- 內容：收到訂單後，開發票與出貨可平行進行；開發票後收款，相關工作完成後流程結束。
- 原圖規模：4 個 entity 活動、起點及終點；共 6 個唯一節點、6 條連線。
- 適合觀察：平行是否被誤畫成二選一；是否允許在工作未完成時提前結束；收款是否仍在開票後。
- 正確變體候選：交換兩條平行分支的畫面位置，維持執行關係。
- 錯誤變體候選：保留兩項工作的可執行性，但讓其中一條路徑可提前抵達 activity final，另一條尚未完成。
- 待確認：將 Once these steps are completed 理解為出貨及收款完成後才結束，並以顯式 fork/join 建立 Gold 草稿。來源 CSV 用活動多出口及共同終點表示平行，沒有顯式 fork/join；不可直接當作標準 UML 的等價序列化。這不是要求兩個動作必須同時起跑，而是允許平行及等待完成。
- 文字：[1049_PD.txt](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Process_Description/1049_PD.txt)
- 來源圖：[1049.txt](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Acitivty_Diagrams/1049.txt)

### P03：費用申請退件重送（LADEX–PAGED #636）

- 內容：輸入費用 → 產生試算表 → 審核；不核准回到輸入費用並再次經過產表、審核，核准才支付並結束。
- 原圖規模：4 個 entity 活動、1 個條件節點、起點及終點；共 7 個唯一節點、7 條連線。
- 適合觀察：退件是否回到正確位置；重送是否略過重新審核；付款是否必須取得當輪核准。
- 正確變體候選：以 while 或 repeat 等不同寫法表達相同行為，須逐路徑核對，不只看渲染成功。
- 錯誤變體候選：退件後重新輸入及產表，卻直接付款而略過重新審核。
- 待確認：文字重複描述核准與退件，來源圖只有一個審核循環。Gold 草稿採一個可重複循環，不額外解讀成固定兩次審核；這項解讀需使用者確認。需求未保證最終核准，不應要求所有執行最終一定付款或結束。
- 文字：[636_PD.txt](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Process_Description/636_PD.txt)
- 來源圖：[636.txt](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Acitivty_Diagrams/636.txt)

## 備選

| 案例 | 結構與用途 | 未優先採用的原因 |
| --- | --- | --- |
| PAGED #551 圖片上傳重試 | 上傳失敗後選擇重試或錯誤結束；3 個 entity 活動。若不採費用案例，可作迴圈替代 | 文字重複且重試目標未說得很清楚；圖的回邊明確指向上傳。先確認只重傳、不必重填描述；error final 先限縮為一般失敗結束，不做 UML exception 語意 |
| PAGED #341 新客戶開發 | 平行準備簡報及市場分析，再報價、談判、成功簽約或失敗分析；13 個 entity 活動 | 適合後續組合結構，但多個活動粒度及客戶回覆順序需整理，會增加第一次人工審核負擔 |

- #551：[原文](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Process_Description/551_PD.txt)、[來源圖](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Acitivty_Diagrams/551.txt)
- #341：[原文](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Process_Description/341_PD.txt)、[來源圖](https://github.com/parham-box/EMSE-LADEX/blob/main/Dataset/PAGED_Dataset/Acitivty_Diagrams/341.txt)

## 來源品質發現與排除理由

- PAGED #886：原文在分支後表示寫回案件資料，但參考圖的拒絕分支直接結束；且 review application received 被放在 start。先排除，避免把來源不一致誤認為模型錯誤。
- PAGED #19：文字像四種發票處理指示，但參考圖將排序前、排序後拆成兩次判斷；Validate invoice 被編成 end。先排除。
- PAGED #901：原圖有庫存門檻及提前結束分支，文字沒有清楚交代門檻。先排除，避免用未提供的需求扣分。
- LATO US 第 16 筆：原文是取得保證金 and/or 使用許可，參考圖用 fork 表示兩者都做；無法直接當成無歧義平行案例。
- LATO FSD：抽看的案例含 RTOS、ISR、優先權及背景週期任務，會超出本輪控制流檢查範圍。
- 這些是對具體樣本的觀察，不是宣稱整個資料集品質不足。

## 資料使用與下一步

- LADEX 來源圖實際為帶註解的 CSV 文字，並非可直接開啟的 .bpmn 或 PlantUML；重複 ID 的資料列通常是在描述同節點的其他入邊，不能當成重複活動。
- 下一步將三個首選轉為清楚的 UML 表示、列逐條需求與原文證據，交由使用者審核後才凍結 Gold。
- 保留原英文需求供實驗，中文僅作審閱說明。任何需求澄清都需另存衍生版本，不覆寫原文或靜默補充要求。
- LADEX 倉庫根目錄未找到 LICENSE；公開可讀不等於可任意重新散布。暫不將原始資料、圖片或整套程式推到本 public repo。要公開散布前需進一步確認資料來源授權或取得許可；目前僅記錄連結、識別碼及本研究判讀。
- LATO 根目錄有 MIT LICENSE，但 BP、US 等原始來源是否有另外條件仍需核對，不直接假定所有上游材料均可依 MIT 再散布。
- 兩個倉庫已下載供本機檢查，目前位於 /tmp/pilot-ladex、/tmp/pilot-lato；暫存副本可能被系統清除。另存 source_manifest.json，含固定 commit、原始下載網址及 SHA-256，方便重新取得與核對。

## 固定來源版本

- LADEX：https://github.com/parham-box/EMSE-LADEX ，commit `b515ca1bf20efeb033a3ed9dd00678ade9c73dd8`。
- LATO：https://github.com/reg-repo/LATO ，commit `7583207fa63cedb1605a6592c92cbf93a7e96216`。
- 上列閱讀連結用 main 分支方便瀏覽；重現時以固定 commit 為準。
