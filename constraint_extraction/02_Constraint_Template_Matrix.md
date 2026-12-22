# 02　模板與判斷範例

D 為直接對應、A 為借用後改寫、P 為本研究操作定義。S 編號見 [文獻對照](03_Literature_Mapping.md)。序列依左至右執行，∅ 代表空序列。下列檢查的是單條要求，不能據此判整張圖正確。

|模板|適用語意|符合例|違反例|依據與既有支援|
|---|---|---|---|---|
|AtLeastOne(A)|至少一次|AA|∅|D S1，occurs|
|AtMostOne(A)|至多一次，允許零次|∅|AA|D S1，需新增上限判斷|
|Absence(A)|不得出現|B|BA|A 禁止出現，absent，亦可 count=0|
|Precedence(A,B)|每個 B 前有 A，允許沒有 B|ABB 或 C|BA|D S1，precedence|
|Response(A,B)|每個 A 後終將有 B，不要求緊接|AAB|ABA|D S1，尚無通用檢查|
|NotCoExistence(A,B)|同一實例不可兩者都有|AA 或 ∅|BA|D S1，尚無通用檢查|
|Init(A)|第一個觀察活動為 A|AB|BA|D S1，尚無通用檢查|
|End(A)|最後一個觀察活動為 A|BA|AB|D S1，尚無通用檢查|
|ExactCount(A,n)|恰 n 次，n 為正整數|n=2 時 ABA|n=2 時 A|A S1，count|
|Conditional(C,R)|C 成立才要求 R，不自動推反面|C 假且 R 假，該條不適用|C 真且 R 假|A S5，需依情境展開|
|ConcurrentEnable(A,B)|存在可達狀態，兩個不同活動可同時啟用|分叉後兩者都可開始|強制 A 後 B|P S6，concurrent_enable|
|Synchronization(A,B,C)|同一輪內 C 發生前 A、B 皆已完成|BAC|ACB|A S6，單輪可拆兩條 precedence，保留同一父 ID|
|PerCycle(A,S)|每輪從 A 開始至下個 A 前或流程末，投影至 S 的活動後等於 S，至少一輪|S=ABC 時 ABCABC|S=ABC 時 ABCAB|P，per_cycle，S 須以 A 起始且不重複含 A|

## 不能混用的語意

- 舊 conditional_occurs 檢查條件與活動存在性兩者等價。新 Conditional 只定一個方向，除非另有反向證據，不可直接套舊檢查。
- ConcurrentEnable 不要求實體時間重疊，也不能僅看 AB、BA 兩種順序推斷並行。Synchronization 不單獨要求 C 一定發生，也不代表 A、B 能並行。
- PerCycle 忽略不在 S 的活動，不能保證嚴格相鄰、退出條件或跨輪不重複付款。可完全跳過的迴圈不能無條件套用。若要求是「立即」而非「最終」，不可用 Response 降格替代。
- Conditional 是一層條件修飾，巢狀分支使用明確布林合取。未提供條件值時記未知。計算符合率時不適用與未知分開。這些是標註規格，尚未完成通用編譯器。

程式核對見 [check_rule 與 score_valid](../tools/activity.py#L217)。既有 P01～P15 實際測項共六類，count 126、precedence 112、occurs 25、concurrent_enable 5、conditional_occurs 3、per_cycle 3。
