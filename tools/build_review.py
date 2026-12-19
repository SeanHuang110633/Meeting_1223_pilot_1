"""Build human Gold criteria and a local review gallery; no LLM calls."""
import csv
import html
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if any(json.loads(p.read_text()).get('review_status') == 'approved_by_user'
       for p in (ROOT/'cases').glob('P*/spec.json')):
    raise SystemExit('Gold has been approved; build_review.py would overwrite approved review decisions.')
items={
 'P01':[
  ('R1','付款前完成發票形式檢查與正確性核對；允許合理活動分組。','formally review the purchase invoice and ensure its accuracy'),
  ('R2','金額超過 5,000 美元時，必須完成核准才能付款。','If the invoice amount is greater than $5000, approve the purchase invoice'),
  ('R3','金額不超過 5,000 美元時略過此條件核准，繼續付款；不把核准變成每次必做。','Otherwise, continue with the process'),
  ('R4','付款後流程結束，不新增未寫明的拒付或失敗處理要求。','Once the payment is triggered, the process comes to an end'),
 ],
 'P02':[
  ('R1','收到訂單後才進行開票與出貨。','process begins with receiving an order'),
  ('R2','開票與出貨可平行啟用，不能被畫成二選一或固定先後。','Simultaneously, they need to complete the following steps: sending an invoice and shipping the products'),
  ('R3','收款必須在開票之後。','After sending the invoice, they should then receive the payment'),
  ('R4','出貨與收款都完成，流程才結束；不得由單側提前終止另一側。','Once these steps are completed, the process comes to an end'),
 ],
 'P03':[
  ('R1','正常路徑先輸入費用、產表，再審核；允許合理活動分組。','After entering expenses, the next step is to generate a spreadsheet'),
  ('R2','未核准要回到輸入費用，不得直接付款或當作成功結束。','If the request is not approved, the process goes back to entering expenses'),
  ('R3','重送後仍須產表並重新審核，不得沿用上一輪核准或略過審核。','If the request is not approved, the process goes back to entering expenses'),
  ('R4','當輪核准後才支付費用，支付後結束。','if the request is approved, the expenses can be paid out'),
  ('R5','退件循環可重複；文字重複句不解讀為固定審核兩次，也不要求永遠退件的執行最終付款。','If it is not approved, the process goes back to entering expenses'),
 ]}

cards=[]
review=[]
for cid,requirements in items.items():
    folder=ROOT/'cases'/cid
    source=(ROOT/'private_sources'/cid/'description.txt').read_text()
    spec=json.loads((folder/'spec.json').read_text())
    criteria=[]
    for key,description,phrase in requirements:
        offset=source.find(phrase)
        if offset<0:raise ValueError('Evidence phrase not found: '+cid+' '+key)
        criteria.append({'id':cid+'-'+key,'description':description,
                         'source_span':{'start':offset,'end':offset+len(phrase),'unit':'Unicode character offset in ignored description.txt'},
                         'review_status':'draft'})
        review.append({'case':cid,'requirement_id':cid+'-'+key,'description':description,'gold_ok':'','equivalent_ok':'','defect_violates':'','notes':''})
    (folder/'human_gold.json').write_text(json.dumps({'status':'draft_requires_user_review','criteria':criteria},ensure_ascii=False,indent=2)+'\n')
    bullets=''.join('<li>'+html.escape(r['id']+'：'+r['description'])+'</li>' for r in criteria)
    diagrams=''.join('<div><h3>'+label+'</h3><a href="cases/'+cid+'/'+name+'.graph.json">JSON</a><img src="cases/'+cid+'/'+name+'.svg" alt="'+cid+' '+name+'"></div>' for name,label in [('gold','Gold 草稿'),('equivalent','語意不變草稿'),('defect','已知錯誤草稿')])
    cards.append('<section><h2>'+cid+' — '+html.escape(spec['title'])+'</h2><p><a href="private_sources/'+cid+'/description.txt">本機原始英文描述</a> · <a href="cases/'+cid+'/spec.json">演算法測試規格</a></p><ul>'+bullets+'</ul><div class="diagrams">'+diagrams+'</div></section>')
(ROOT/'review.html').write_text('''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>Pilot Gold review</title><style>body{font-family:system-ui,sans-serif;max-width:1500px;margin:32px auto;padding:0 24px;color:#222;background:#fafafa}section{background:white;border:1px solid #ddd;margin:24px 0;padding:24px}li{margin:10px 0}.diagrams{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}.diagrams>div{border:1px solid #ddd;padding:12px}img{width:100%;max-height:1100px;object-fit:contain}a{color:#333}@media(max-width:900px){.diagrams{grid-template-columns:1fr}}</style><h1>Pilot 1：Gold 與控制變體審核</h1><p>全部是待人工核定草稿；本頁尚非實驗結果。每列比較同一需求下的三張圖。JSON 為本輪受限活動圖表示，SVG 由 Graphviz 繪製。</p>'''+''.join(cards)+'</html>')
with (ROOT/'docs/gold_review.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=list(review[0]),lineterminator='\n');writer.writeheader();writer.writerows(review)
print('Prepared review.html, human_gold.json, and docs/gold_review.csv')
