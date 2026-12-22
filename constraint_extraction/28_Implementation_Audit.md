# 28　方法與程式一致性核對

核對本機工作區原始碼及設定，未執行批次、模型或測試。下列「已有」指可找到相應邏輯，不代表端到端驗收通過。本次未讀取遠端電腦私有執行檔。

## 三條路徑

- [文字候選](extract.py#L9) → [規則轉換](trigger.py#L60) → [逐條檢查](run_trigger.py#L15)。依舊案例活動字典、既有情境及封存圖模擬。可表達 11 種，但未串成正式生成與修圖入口。
- [V2 評估](../tools/activity_v2.py#L131) → [整合層](../tools/integrated_validator.py#L7) → [離線決策](../tools/offline_integrated.py#L50)。依 spec.json 的既有測項，部分沿用舊分，僅舊無效或 P04 自然圖走本次重判。不能視為把 576 筆全由新模板重算一次。
- [歷史批次](../remote/pilot.py#L135) 與 [G3-001 任務](../coordination/tasks/G3-001/prompt.md) 用途不同。前者保留原有組別實驗，後者依凍結證據更新 33 筆。不能從交接清單通過推論正式入口已完成。

## 逐項差異

|優先度|方法要求|靜態核對與影響|驗收|
|---|---|---|---|
|必修|整批保留每筆證據|[run_trigger.run](run_trigger.py#L62) 外層 details 存整批結果，內層又設 details={}，覆蓋累積資料，正常批次將無法滿足末尾 270 筆斷言。先前 [單條測試](test_constraint_rules.py) 未涵蓋 run。此處不追溯否定過往封存數據|B1|
|必修|正式抽取使用 11 模板|[extract.prompt](extract.py#L9) 仍讀舊 extract_prompt.txt。[validate](validate_constraints.py#L39) 預設載入 [12 種舊 schema](schema_build.py#L10)。新版提示與 schema 已存在但尚未由統一入口強制套用|B2|
|必修|核定限制進入正式驗證|[trigger.replay](trigger.py#L26) 呼叫舊版檢查，依固定案例字典。[V2](../tools/activity_v2.py#L131) 直接以 spec.rules 分派，沒有載入 11 模板的通用轉換。舊 G3-A 及 G3 不能互相替代|B3|
|必修|來源追蹤及固定版本|[normalized](extract.py#L11) 能保留來源 ID 清單，但 [rules](trigger.py#L60) 只取鍵，後續按序重編測項。無逐條父 ID 的穩定對照，難以還原證據來源|B3|
|部分|次數、條件、範圍|[compile_rule](constraint_rules.py) 已保留 n 與輪次，[examine](run_trigger.py#L15) 可查次數及輪內切段。限已知詞句，活動 ID 字典仍靠案例。共同啟用不能逐輪驗證。正式範圍需入口檢查，不能默認巢狀可用|B4|
|必修|待判不得誤送修|[V2](../tools/activity_v2.py#L186) 採用可辨識的模型匹配，未普遍檢查替代解讀；[normalize](../tools/activity.py#L105) 可能把 > 和 < 省略成同名。[P04](../tools/integrated_validator.py#L21) 有局部規則，不能推廣為全案保護|B5|
|必修|格式與行為分開|[V2](../tools/activity_v2.py#L161) 分層並記阻塞，但舊 [run_trigger](run_trigger.py#L62) 仍用任何格式錯誤觸發。舊批次與 V2 對同圖可能作不同決策|B6|
|部分|情境及狀態不失真|[V2 探索](../tools/activity_v2.py#L8) 上限 20,000 狀態、100 步、單邊 token 超過 2 即標記。無條件可走時可能在仍有其他並行動作時即記死鎖。須區分局部受阻與整體停滯。V2 未完整區分不適用、未支援和待判|B6|
|待定|各組資訊公平|[生成](../remote/pilot.py#L42) 包含變數定義。G2～G4 的 [criteria](../remote/pilot.py#L147) 含別名、情境與規則，G4 也可因格式問題觸發。故舊 G2 不能描述為只給原文，舊 G4 也非純模型批評|B7|
|部分|盲審及成本|[原批次](../remote/pilot.py#L194) 有盲審表與呼叫統計。尚需驗明正式圖級指標、失敗及待判分母、實際等義修改、人工審核工時與共用成本。程式生成匿名表不等於已獨立覆核|B8|

## 對補跑的影響

本次只改方法文件。上述批次變數問題在文字限制路徑，未被 G3-001 凍結清單引用。保留原始試驗條件即可，不為了正式版重做這 33 筆。若遠端另行更動了規則或提示，驗收時必須分開標示。修好率不升本身不是改規則的理由。
