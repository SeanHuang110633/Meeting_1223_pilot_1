# 2026-12-19 驗證器變更與回測

適用於後續批次。原始批次保留當時評分，舊批次工具雜湊與現版不同，請以 recheck.py 另行回測。實驗設計沿用一次送修上限，初次生成輸入未變。

- activity.py 的 evaluate 預設只用別名，供基本測試使用。run_pilot.py、luna_batch.py 和 recheck.py 都明確啟用 embedding。使用下列現有 Python 環境和本機模型快取。
- semantic.py 沿用 B-Match 的 GTE 模型，別名未命中時按活動類別取最高相似度。試用門檻 0.85、前兩名差距至少 0.08，未經獨立校準。有限否定詞、反向動作及複合詞攔截不保證判斷正確。保留分數與理由。未對應活動仍使情境待判。多活動合併與決策代替審核交人工處理。
- guard_value 只在 AST 名稱節點辨識大小寫不同的布林常值。無法解析的條件仍為待判。
- 格式錯誤限非並行圖、僅有進出度問題，才嘗試在副本為多入線活動補 merge。副本必須通過全部格式檢查才模擬。原圖格式仍列 invalid。format_recheck 保存修復副本和測試，G3 會收到合併處與反例，G2 沿用一般提示。兩組送修後都再驗證。沒有額外模型修正。這是本研究限制格式的診斷，不能當作完整 UML 修復。

在專案根目錄執行離線回測，另選新的輸出檔名保留舊結果。

```sh
../Meeting_1124/BPMN_BMatch_Pilot_AgentPack/.venv/bin/python tools/recheck.py runs/pilot_20261217 runs/pilot_20261217_luna > runs/recheck_new.json
```

Luna 新批次使用相同環境執行 tools/luna_batch.py --batch pilot_new，使用新名稱。它只準備 exchange 目錄中的編號輸入與收集對應的編號.out，另由獨立代理各處理一次。重跑同名未完成批次收集回覆。完成後使用 tools/report_batch.py runs/pilot_new 及 tools/export_human_review.py runs/pilot_new。

108 筆配對處理結果中，47 筆全過、33 筆格式無效、14 筆已有違反、11 筆待判均維持原分類。另 3 筆 P03 生成三由待判轉為違反。3 筆格式無效可取得額外副本證據。此次未生成新圖，未驗證新證據能否提升修復率。
