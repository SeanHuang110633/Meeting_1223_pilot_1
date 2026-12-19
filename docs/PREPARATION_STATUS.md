> 2026-12-19 更新。下文保留實驗前紀錄。兩輪已完成，詳見[結果](../results/README.md)及[驗證器回測](VALIDATOR_1219.md)。

# Pilot 1 前置作業狀態

更新：2026-12-17。

## 已備妥

- 三個案例來源、固定 commit、原文及來源圖的 SHA-256；原始材料只存在忽略追蹤的 private_sources/。
- 三張 Gold 草稿、三張等義控制圖、三張已知錯誤圖，共九張本機 SVG 及 JSON。
- 13 項人工業務需求草稿（P01 4 項、P02 4 項、P03 5 項），附原文位置供核對。
- 63 個「需求 × 情境」自動檢查項（19、8、36），不得當作 63 個不同 constraint。
- 固定共通格式、生成與修正 Prompt；三組資訊及修正預算已明訂。
- 本機批次程式、原始輸入輸出保存、模型資訊與檔案雜湊、失敗紀錄；預設只列計畫。
- 有限控制 token 檢查器，保留未知、待判及反例；非完整 UML／soundness 證明。
- 舊有改良版匹配器的適配工具，使用既有本機 embedding 環境，已完成等義圖診斷測通。
- 人工 Gold 審查表、盲化輸出與指控審查表、修復／改壞率統計工具。
- 16 項確定性檢查通過，包含正確圖、等義圖、已知錯誤、串行代替平行、未知名稱、界限、截斷輸出、禁止未審核執行、人工分母計算，以及下載成功／失敗時的狀態轉換。
- 使用者已核定三張 Gold、三張等義圖、三張錯誤圖與 13 項人工準則；逐條紀錄見 gold_review.csv。準備腳本已加上保護，避免覆寫核定版本。
- gemma3:4b 已下載並完成兩項本機測通；JSON 活動圖通過本輪格式檢查。實測紀錄位於 setup_check/summary.json。
- 本機 SVG 備援排版可直接運作，不需要額外 Python 套件。為保持設定簡單，已停止可選 Graphviz 安裝；保留其相容介面。

## 仍待完成

1. 啟動正式 Pilot 前，固定 Prompt、模型與核定材料的版本及雜湊。
2. 獲得開始指示後執行正式 Pilot，保存每次輸入、輸出及失敗紀錄。
3. 完成盲化人工審查後，再統計修復率與改壞率。

目前未執行正式 Pilot，未產生研究結果。自動檢查通過只表示工具在已設計測試上的行為符合預期，不等於已驗證研究方法有效。

## 下載服務處理紀錄

- 原本在工具執行回合中的 serve／pull 曾中斷，已接續並完成模型測通。
- 改用本次使用者登入期間的 launchd job；不設定開機或登入自動執行。
- macOS 阻擋 launchd 直接讀取 Desktop 專案，因此下載與非 Pilot 測試的執行副本放在使用者 Library/Application Support/ThesisPilotModelSetup/runtime/；不複製正式案例或原始資料。
- 工作區 tools/ 為來源版本；Library 只作執行副本。Luna 監控實際 download_state.json 與測通結果，完成後將結果帶回 setup_check/。
- Library 方案已完成下載及本機測通；repo 的 setup_check/ 保留測通結果。
- setup job 最多重試三次下載連線，遇到測通失敗會停止並保留紀錄。這不改變正式實驗不默默重試的規則。

## 主要入口

- [Gold 審核頁](../review.html)
- [實驗規格與流程](PILOT_PROTOCOL.md)
- [評分方式及界限](EVALUATION.md)
- [人工審核表](gold_review.csv)
- [前置工具檢查紀錄](preflight.json)
- [操作方式](../README.md)

## 檔案配置

```text
Meeting_1223_pilot_1/
├── README.md / CASE_SELECTION.md / source_manifest.json
├── review.html                 # 九張圖及人工需求
├── cases/P01–P03/              # Gold、控制圖、spec、human_gold、SVG
├── prompts/                    # 共通格式、生成、修正
├── tools/                      # 準備、檢查、生成、匹配、人工表與統計
├── tests/                      # 確定性工具檢查
├── docs/                       # 規格、評分、審核表與前置狀態
├── private_sources/            # 原始材料，Git 忽略
├── setup_check/                # 下載完成後的安裝測通紀錄
└── runs/                       # 正式批次輸出，Git 忽略
```
