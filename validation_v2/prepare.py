from pathlib import Path
import json,hashlib,sys,html,base64,csv,io
from xml.etree import ElementTree
D=Path(__file__).resolve().parent
R=D.parent
sys.path.insert(0,str(R/'tools'))
from activity import evaluate
from prepare_cases import graph
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
sources=read(D/'sources.json')
for item in sources:
 assert hashlib.sha256((R/item['file']).read_bytes()).hexdigest()==item['sha256']
draft='pending_user_review'
from activity import portable_svg
titles='申請文件處理 零件供應 SLA查詢 費用核准 登入重試 備貨與請款 供應商履約'.split()
info=[
('每項作業執行一次，歸檔與處置分開。','以同義活動名稱表達。','歸檔前就處置。'),
('缺貨時登記一次，原文重述依來源圖合併。','兩條路共用結束點。','缺貨時略過客戶登記。'),
('已知 SLA 時直接填日期。','反向提問並交換分支。','連已知者也查閱。'),
('200 歐元整須評估。來源圖的核准終點用核准活動表示。','改問是否達到門檻。','200 整直接核准。'),
('每次重試重新輸入，原文重述依來源圖解讀為可循環。','成功與放棄共用終點。','選重試卻直接結束。'),
('兩項可同時開始，皆完成才結束。','交換兩條並行支線。','強制先備貨再請款。'),
('依來源圖，收到配送資訊後出貨和寄發票並行，兩者完成再收款。','交換兩條並行支線。','改為收款後才寄發票。')]
criteria=[
[('收到後核驗','receiving applications'),('核驗後製作文件包','produce application'),('製作後歸檔','archives'),('歸檔後處置並結束','disposing')],
[('蒐集零件資訊後查庫存','gather information'),('有貨只領料','retrieved from the inventory'),('缺貨登記一次後向 Disuki 訂貨','orders the part')],
[('先確認 SLA','check the SLA'),('不熟悉才查閱細節','not known'),('兩路最後都填處理日期','required processing date')],
[('先確認金額','verifying the amount'),('低於 200 直接核准','less than 200'),('達 200 必須先評估','200 € or more'),('評估通過才核准，不通過結束','not satisfactory')],
[('先輸入登入資料','provide the userdata'),('成功即結束','login is successful'),('失敗重試須重填並重新判定','want to try again'),('放棄即結束','choose to abort')],
[('備貨和請款可同時啟動','simultaneously'),('兩件工作各完成一次才結束','process ends')],
[('接單後要求查庫存再檢查','pick up the order'),('拒絕即結束','stock is rejected'),('通過才索取並收到配送資訊','receive the shipping'),('出貨及寄發票可並行','same time'),('兩者完成後收款一次','payment is received')]]
variables=['none','local: locally available','known: SLA details known','amount: EUR, acceptable: report accepted','success: per login, retry: per failure','none','rejected: stock rejected']
names=['Receive applications|Verify applications|Produce application packs|Archive applications|Dispose applications','Gather part information|Check local inventory|Retrieve local part|Record customer details|Order part from Disuki','Check SLA|Look up SLA details|Enter required processing date','Check amount|Evaluate expense report|Approve expense report','Provide Flickr credentials','Prepare shipment|Bill customer','Pick up order|Request stock check|Check inventory|Request shipping details|Receive shipping details|Send goods|Send invoice|Receive payment']
labels=[dict(zip('abcdefgh',x.split('|'))) for x in names]
def build(i,v):
 eq=v=='equivalent';bad=v=='defect'
 lines=[
 's a b c e d z' if bad else 's a b c d e z',
 's a b X;X c z;X '+('' if bad else 'd ')+'e '+('z' if eq else 'y'),
 's a b c z' if bad else ('s a X;X M;X b M;M c z' if not eq else 's a X;X b M;X M;M c z'),
 's a X;'+('X b Y;X M' if eq else 'X M;X b Y')+';Y M;Y z;M c z',
 's M a X;X z;X Y;Y '+('z' if bad else 'M')+';Y '+('z' if eq else 'y'),
 's a b z' if bad else 's F;F a J;F b J;J z',
 's a b c X;X y;X d e '+('f h g z' if bad else 'F;F f J;F g J;J h z')][i]
 guards=[[],['local','not local'],['not known','known'] if eq else ['known','not known'],['amount >= 200','amount < 200'] if eq else (['amount <= 200','amount > 200'] if bad else ['amount < 200','amount >= 200']),['success','not success'],[],['rejected','not rejected']][i]
 qs={'X':guards,'Y':['retry','not retry'] if i==4 else ['acceptable','not acceptable']}
 kinds=dict(s='start',z='end',y='end',X='decision',Y='decision',M='merge',F='fork',J='join')
 ns={};es=[]
 for line in lines.split(';'):
  keys=line.split()
  for k in keys:
   if k in ns:continue
   label=labels[i].get(k,'')
   if k in qs and k not in ns:label=qs[k][0]+'?'
   if eq and i==0 and k=='b':label='Validate applications'
   ns[k]=(k,kinds.get(k,'action'),label)
  for a,b in zip(keys,keys[1:]):es.append((a,b,qs[a].pop(0) if a in qs else ''))
 if eq and i>=5:
  ns=dict(sorted(ns.items(),key=lambda x: -1 if x[0] in ('b','g') else 0))
  es.reverse()
 return graph(list(ns.values()),es),None
def spec_for(i):
 scenarios=[];rules=[]
 def test(name,order,seq=None,**values):
  sc=dict(id=name,values=values)
  if seq:sc['sequences']=seq
  scenarios.append(sc)
  def add(kind,a,description,**kw):
   rules.append(dict(id=f'{cid}-T{len(rules)+1:02}',scenario=name,kind=kind,a=a,description=description,**kw))
  for a in labels[i]:add('count',a,f'{labels[i][a]} x {order.count(a)}',n=order.count(a))
  pair={5:'ab',6:'fg'}.get(i)
  for j,a in enumerate(order):
   for b in order[j+1:]:
    if a==b:continue
    if a+b==pair:add('concurrent_enable',a,'Enable both branches together',b=b)
    else:add('precedence',a,labels[i][a]+' before '+labels[i][b],b=b)
 if i==0:test('normal','abcde')
 if i==1:test('available','abc',local=True);test('missing','abde',local=False)
 if i==2:test('memory','ac',known=True);test('lookup','abc',known=False)
 if i==3:
  for amount in [199,200,201]:
   for flag in [True,False]:test(f'eur_{amount}_{flag}','ac' if amount<200 else 'ab'+'c'*flag,amount=amount,acceptable=flag)
 if i==4:
  for n in range(3):
   for ok in [True,False]:test(f'try_{n}_{ok}','a'*(n+1),dict(success=[False]*n+[ok],retry=[True]*n+([] if ok else [False])))
 if i==5:test('both','ab')
 if i==6:test('rejected','abc',rejected=True);test('accepted','abcdefgh',rejected=False)
 aliases={k:[v] for k,v in labels[i].items()}
 if not i:aliases['b'].append('Validate applications')
 return dict(id=cid,source_id=src['id'],title=titles[i],review_status=draft,variables=variables[i],aliases=aliases,scenarios=scenarios,rules=rules)
page=['''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>P09–P15 ｜ Gold 審查</title>
<style>body{background:#f3f4f6;color:#202329;font:17px/1.65 system-ui;margin:auto;max-width:1480px;padding:0 3vw 4em}nav{position:sticky;top:0;background:#202329;padding:12px;z-index:1}nav a{color:white;margin:0 1.5vw}h2{margin-bottom:6px}section{scroll-margin-top:60px;margin:38px 0 70px}summary,a{cursor:pointer;color:#2a506d}details{margin:12px 0}main{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}article{border-radius:10px;background:white;padding:12px;text-align:center}article p{font-size:16px;margin:5px 0;min-height:50px}img{width:100%;cursor:zoom-in}aside{background:#dee6ee;padding:12px 18px;border-left:4px solid #345673}dialog{border:none;max-height:95vh;padding:5px}dialog img{height:90vh;width:85vw;object-fit:contain;cursor:zoom-out}dialog::backdrop{background:#0009}small{color:#52606d} @media(max-width:800px){main{grid-template-columns:1fr}}@media print{section{break-before:page}nav{display:none}}</style>
<h1>UML 活動圖｜Gold 人工審查</h1><p>研究者待審 · 先看藍框的判定邊界，再核對三張圖及下方逐條準則。點圖放大，再點關閉。原始英文與參考圖連結可展開。</p><nav>'''+''.join(f'<a href="#P{i:02}">P{i:02}</a>' for i in range(9,16))+'</nav>']
rows=[]
for i,title in enumerate(titles):
 cid=f'P{i+9:02}';src,ref=[a for a in sources if a['case']==cid]
 desc=(R/src['file']).read_text()
 folder=D/'cases'/cid;folder.mkdir(exist_ok=True,parents=True)
 if (folder/'human_gold.json').exists():assert read(folder/'human_gold.json')['status']==draft
 spec=spec_for(i);save(folder/'spec.json',spec)
 human=[]
 for j,(rule,anchor) in enumerate(criteria[i],1):
  t=desc.index(anchor);start=desc.rfind('. ',0,t)+2 if '. ' in desc[:t] else 0
  stop=desc.find('. ',t+len(anchor));stop=len(desc) if stop<0 else stop+1

  key=f'{cid}-R{j}'
  human.append(dict(id=key,description=rule,source_span=dict(start=start,end=stop,unit='Unicode code points, end excluded'),review_status=draft))
  rows.append([cid,key,rule,start,stop,draft])
 save(folder/'human_gold.json',dict(status=draft,criteria=human,boundary=info[i][0]))
 page.append(f'''<section id="{cid}"><h2>{cid}　{title}　<small>PAGED #{src["id"]} · {len(human)} 條人工準則 · {len(spec['scenarios'])} 個測試情境</small></h2><aside>{info[i][0]}</aside><details><summary>英文原文與來源</summary>{html.escape(desc)}<p><a href="{src['url']}">原始文字</a>　<a href="{ref['url']}">來源圖資料</a></p></details><main>''')
 report={}
 for v,head,note in zip(['gold','equivalent','defect'],['標準圖','等義圖','錯誤圖'],['待審的需求基準',*info[i][1:]]):
  g,pos=build(i,v);ev=evaluate(g,spec);bad=[r['id'] for r in ev['requirements'] if r['status']=='violated']
  assert not ev['format_errors'] and not any(r['status']=='pending' for r in ev['requirements']),(cid,v,ev)
  assert bool(bad)==(v=='defect'),(cid,v,bad)
  paths={k:sorted(s['complete_paths']) for k,s in ev['simulations'].items()}
  if v=='gold':gold=paths
  if v=='equivalent':assert paths==gold
  report[v]=dict(failed=bad,paths=paths)
  save(folder/(v+'.graph.json'),g)
  portable_svg(g,folder/(v+'.svg'));draw=(folder/(v+'.svg')).read_text()
  # Route long bypasses outside the other branch in the review copy only.
  if i==3:
   draw=draw.replace('M355.0,580 H590 V970 H322.0','M265.0,580 H30 V970 H298.0').replace('x="445" y="775.0"','x="42" y="775.0"')
  if i==4 and v=='gold':
   draw=draw.replace('M475.0,580 H60 V190 H345.0','M565.0,580 H740 V190 H435.0').replace('x="68" y="385.0"','x="690" y="385.0"')
  if i==4 and v=='defect':
   draw=draw.replace('M435.0,450 H735 V710 H272.0','M345.0,450 H50 V710 H248.0').replace('x="590" y="580.0"','x="62" y="580.0"')
  if i==1 and v=='equivalent':
   draw=draw.replace('M370.0,580 H750 V840 H402.0','M150.0,580 H50 V840 H378.0')
  draw=draw.replace('font-size="12"','font-size="16" stroke="white" stroke-width="4" paint-order="stroke"').replace('font-size="13"','font-size="15"')
  ElementTree.fromstring(draw);(folder/(v+'.svg')).write_text(draw)
  page.append(f'<article><strong>{head}</strong><p>{note}</p><img alt="{cid} {head}" src="data:image/svg+xml;base64,{base64.b64encode(draw.encode()).decode()}" onclick="large.src=this.src;document.querySelector(\'dialog\').showModal()"></article>')
 save(folder/'checks.json',report)
 page.append('</main><h3>人工判分準則</h3>'+''.join(f'<div><b>{r["id"]}</b>　{r["description"]}</div>' for r in human)+f'<p><small>自動檢查共 {len(spec["rules"])} 項，含跨情境重複測試。標準圖與等義圖通過，錯誤圖觸發 {len(bad)} 項。分支意義、終點與合理合併仍以人工審查為準。</small></p></section>')
 print(cid,len(human),len(spec['rules']),bad)
with (D/'gold_review.csv').open('w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['case','id','description','start','end','status']);w.writerows(rows)
page.append('<dialog onclick="this.close()"><img id="large" alt="放大圖"></dialog></html>')
(D/'review.html').write_text(''.join(page))
