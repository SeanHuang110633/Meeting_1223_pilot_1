# 英文活動名稱匹配校準

這次只評估單一候選活動能否安全對應到同流程的一個標準活動。10 個 PAGED 流程取自 [LADEX 固定版本](https://github.com/parham-box/EMSE-LADEX/tree/b515ca1bf20efeb033a3ed9dd00678ade9c73dd8)。每案採用圖中去重的 entity 名稱，每類一個別名。120 句英文候選是助理編寫的受控改寫與干擾項，包含近義、反向、數字差異、部分、合併與無關活動。未使用前三個 pilot 案例。資料偏小且有合成文字，僅適合選初步門檻。

## 人工標註

開啟本機 review.html，逐項選完整同義活動、無對應或需人工判斷。若只有部分語意、一次包含兩個活動或缺乏資訊，選需人工判斷。未確定的標註請寫備註。可匯入部分進度。下載後以 labels.json 放在shared 目錄。頁面不顯示分數與分組。請先完成標註再看分數。原始活動清單與衍生審核頁僅保留本機。

## 既定分析方式

固定亂數種子 1219，整案分成 7 案 84 筆校準、3 案 36 筆保留。標準活動代碼 A0 起算，對照 data.json 各案 actions 陣列。scores.json 暫存全精度排名與既有語意保護規則。完全相同名稱不進入本測試。門檻 0.65 至 0.95 每次加 0.01，分差 0 至 0.20 每次加 0.02，共 341 組。優先選 Precision 至少 95% 且至少接受 20 筆的組合，依序最大化接受數、精確率、門檻與分差。20 筆是避免少量命中造成虛高的試行下限。無符合組合則停止。未經驗證不得宣稱普遍達 95%。

正確指接受且標準活動 ID 相同。Precision 分母為自動接受數，Recall 分母為人工有唯一對應的總數，Coverage 分母為所有候選。誤配數 wrong 包含錯配及將 none 或 review 強行配對。零分母記 null。保留集只在選定後評估一次。分數或標註檔改動會使凍結結果失效。這裡未測試多別名、多對一或整張圖的正確率。

## 重建與執行

於 repo 根目錄執行。前兩步已在本機完成。若另機重建，指定包含固定 commit 的 LADEX 倉庫並準備相同的 B-Match 虛擬環境和模型快取。輸出採新檔建立，避免覆蓋已有結果。

```sh
python3 calibration/shared/prepare.py /tmp/pilot-ladex
../Meeting_1124/BPMN_BMatch_Pilot_AgentPack/.venv/bin/python calibration/calibrate.py cache
# 完成人工標註後
python3 calibration/calibrate.py tune
python3 calibration/calibrate.py test
```

selection.json 保存完整參數表及選擇，heldout.json 保存保留集評估。兩個步驟都不修改正式驗證器。
