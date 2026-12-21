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
titles=['履歷初審','貸款申請','圖片上傳','補貨與付款','會員申請']
info=[
('拒信以分支標籤表達即可，安排及進行面試合併為一個活動。','兩條分支共用終點。','拒絕後仍面試。'),
('收到申請視為起點。原文兩次提到準備文件，依來源圖只做一次。','交換風險與信用檢查的左右位置，兩者仍並行。','拒絕後仍準備並寄出文件。'),
('重試僅重新上傳。是否重試用決策表達，失敗放棄以錯誤終點表示，終點語意由人工核對。','成功與放棄各自經過一個單一輸入的合併節點。','重試時又要求重新填寫圖片說明。'),
('原文連續兩次寫 Create P.R.，來源圖只有一次。暫採一次，異常時通知後重送，不重開請購單。若兩次都必要，須更新次數。','付款前增加一個單一輸入的合併節點。','通報異常後未重新出貨就付款。'),
('原文明寫再次確認會員，圖只判斷一次。暫依圖視為重述，若確有兩次獨立查驗就須另設狀態。此案單列，不併主分數。','兩條分支共用終點。','非會員也取得第二封信並繳費領卡。')]
criteria=[
[('先審查履歷，再決定結果。','reviewing the incoming CV'),('拒絕時結束，不進入面試。','send a negative email'),('受邀才安排並完成面試，之後結束。','invite the candidate')],
[('收到申請後同時啟用風險與信用檢查。','Simultaneously'),('兩項都完成後才評估資格。','After that'),('合格者先準備再寄出一份文件。','The prepared acceptance pack'),('不合格者拒絕後結束，不得寄件。','not eligible')],
[('先填一次說明，再上傳。','adding the image description'),('成功即結束，不再詢問重試。','Image upload successful'),('上傳失敗才詢問是否重試，選擇重試時只回到上傳。','unsuccessful upload'),('放棄時以錯誤結束。','not selected')],
[('低庫存時建立一次請購單，再送出採購單。','Low Inventory'),('送出採購單後出貨。','Once the P.O.'),('異常時先溝通，再重新出貨並檢查，未確認前不得付款。','before proceeding to Ship Material'),('合格後只付款一次並結束。','once the payment is sent')],
[('先寫信、取得第一封信，再查會員。','write a letter'),('非會員結束，不得繳費領卡。','if the answer is no'),('會員只取得一次第二封信，重複查驗的文字待確認。','check again'),('先取得第二封信，後繳費，再領卡。','Once the second letter')]]
labels=[
dict(cv='Review CV',interview='Arrange and conduct interview'),
dict(risk='Assess loan risk',credit='Check credit history',assess='Assess eligibility',reject='Reject application',pack='Prepare acceptance pack',send='Send acceptance pack'),
dict(desc='Add image description',upload='Upload image'),
dict(pr='Create purchase requisition',po='Submit purchase order',ship='Ship material',notify='Communicate shipment problems',pay='Send payment'),
dict(write='Write letter',get='Obtain first letter',second='Obtain second letter',fee='Pay fee',card='Receive card')]
zh='審查履歷 安排並進行面試 評估貸款風險 查核信用紀錄 評估申請資格 拒絕申請 準備核准文件 寄出核准文件 填寫圖片說明 上傳圖片 建立請購單 送出採購單 出貨 通報出貨異常 付款 撰寫信件 取得第一封信 取得第二封信 繳費 領卡'.split()
cn=dict(zip([k for a in labels for k in a],zh))
cn.update(d='',retry='重試？',err='錯誤',ok='成功')
variables=['invite: candidate invited','eligible: applicant eligible','success: outcome per upload; retry: choice per failed upload','accepted: shipment acceptable per shipment','member: membership status']
def build(i,v):
 eq=v=='equivalent';bad=v=='defect'
 ns=[];es=[];pos={}
 def n(k,y,x=140,t='action',label=''):
  ns.append((k,t,labels[i].get(k,label)));pos[k]=(x,40+94*y)
 def link(*keys):
  es.extend(zip(keys,keys[1:]))
 def cond(k,y,var,yes,no,x=140):
  n(k,y,x,'decision',var+'?');es.extend([(k,yes,var),(k,no,'not '+var)])
 def merge(k,y,x=140):n(k,y,x,'merge')
 def end(k,y,x=140,label=''):n(k,y,x,'end',label)
 n('s',0,250 if i==1 else 140,'start')
 if i in (0,4):
  a,b,var=(['cv'],['interview'],'invite') if i==0 else (['write','get'],['second','fee','card'],'member')
  for j,k in enumerate(a,1):n(k,j)
  link('s',*a,'d');y=len(a)+1
  cond('d',y,var,'m' if bad else b[0],'m' if bad else ('e' if eq else 'stop'))
  if bad:
   # Two mutually exclusive edges into the same merge.
   merge('m',y+1);link('m',b[0]);y+=1
  elif not eq:end('stop',y+1,385)
  for j,k in enumerate(b,1):n(k,y+j)
  end('e',y+len(b)+1);link(*b,'e')
 elif i==1:
  n('f',1,250,'fork');n('risk',2,365 if eq else 135);n('credit',2,135 if eq else 365)
  n('j',3,250,'join');n('assess',4,250)
  link('s','f');link('f','risk','j');link('f','credit','j');link('j','assess','d')
  cond('d',5,'eligible','m' if bad else 'pack','reject',250);n('reject',6,385)
  if bad:merge('m',6);link('reject','m','pack')
  else:end('stop',7,385);link('reject','stop')
  y=7 if bad else 6
  n('pack',y);n('send',y+1);end('e',y+2);link('pack','send','e')
 elif i==2:
  n('desc',2 if bad else 1);merge('m',1 if bad else 2);n('upload',3)
  link('s',*(['m','desc'] if bad else ['desc','m']),'upload','d')
  cond('d',4,'success','u' if eq else 'ok','retry')
  cond('retry',4,'retry','m','w' if eq else 'err',380)
  if eq:
   merge('u',5);merge('w',5,380);link('u','ok');link('w','err')
  end('ok',6 if eq else 5,label='Success');end('err',6 if eq else 5,380,'Error')
 else:
  n('pr',1);n('po',2);merge('m',3);n('ship',4);link('s','pr','po','m','ship','d')
  cond('d',5,'accepted','u' if eq or bad else 'pay','notify')
  n('notify',5,390);link('notify','u' if bad else 'm')
  if eq or bad:merge('u',6);link('u','pay')
  y=7 if eq or bad else 6
  n('pay',y);end('e',y+1);link('pay','e')
 return graph(ns,es),pos
def spec_for(i):
 scenarios=[];rules=[]
 def test(name,order,values=None,seq=None):
  s=dict(id=name,values=values or {})
  if seq:s['sequences']=seq
  scenarios.append(s)
  def add(kind,a,**kw):
   rules.append(dict(id=f'{cid}-T{len(rules)+1:02}',scenario=name,kind=kind,a=a,**kw))
  for k in labels[i]:
   add('count',k,n=order.count(k),description=f'Expected executions of {k}: {order.count(k)}')
  for a,b in zip(order,order[1:]):
   if order.index(a)>=order.index(b) or a=='risk' and b=='credit':continue
   add('precedence',a,b=b,description=f'{a} before {b}')
  if i==1:
   add('precedence','risk',b='assess',description='Complete risk assessment before eligibility')
   add('concurrent_enable','risk',b='credit',description='Risk and credit checks can start together')
 if i in (0,1,4):
  for flag in [False,True]:
   var=variables[i].split(':')[0]
   order={0:['cv']+['interview']*flag,1:['risk','credit','assess']+(['pack','send'] if flag else ['reject']),4:['write','get']+['second','fee','card']*flag}[i]
   test(var+'_'+str(flag).lower(),order,{var:flag})
 if i==2:
  for name,success,retry in [('first',[True],[]),('abort',[False],[False]),('retry_ok',[False,True],[True]),('retry_abort',[False,False],[True,False]),('twice',[False,False,True],[True,True])]:
   test(name,['desc']+['upload']*len(success),seq=dict(success=success,retry=retry))
 if i==3:
  for k in range(3):test('reships_'+str(k),['pr','po']+['ship','notify']*k+['ship','pay'],seq={'accepted':[False]*k+[True]})
 return dict(id=cid,source_id=src['id'],title=titles[i],review_status=draft,variables=variables[i],aliases={k:[v] for k,v in labels[i].items()},scenarios=scenarios,rules=rules)
def svg(g,pos,i):
 typ={n['id']:n['type'] for n in g['nodes']}
 height=max(y for x,y in pos.values())+52
 parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 510 {height}" width="510" height="{height}"><defs><marker id="a" orient="auto" refX="8" refY="4" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse"><path d="M0 0L8 4L0 8Z" fill="#333"/></marker></defs><rect width="100%" height="100%" fill="white"/>']
 def text(x,y,v):
  parts.append(f'<text x="{x}" y="{y+7}" font-family="PingFang TC, sans-serif" font-size="20" text-anchor="middle" fill="#151515" stroke="white" stroke-width="5" paint-order="stroke">{v}</text>')
 def size(k):return {'action':(98,24),'start':(10,10),'end':(15,15),'decision':(53,31),'merge':(20,20),'fork':(153,5),'join':(153,5)}[typ[k]]
 for edge in g['edges']:
  a,b,q=edge['source'],edge['target'],edge['guard']
  x,y=pos[a];u,v=pos[b];w,h=size(a);l,r=size(b);no=q.startswith('not ')
  if a=='f' or b=='j':
   xx=u if a=='f' else x;pts=[(xx,y+h),(xx,v-r)]
  elif v<y:pts=[(x,y-h),(x,v),(u+l,v)];tx,ty=x+22,y-h-22
  elif x==u and no and a!="retry":
   pts=[(x+w,y),(375,y),(375,v),(u+l,v)];tx,ty=280,y-17
  elif x==u:pts=[(x,y+h),(u,v-r)];tx,ty=x-24,y+h+19
  elif y==v:
   pts=[(x+w,y),(u-l,v)] if u>x else [(x-w,y),(u+l,v)]
   tx,ty=(pts[0][0]+pts[1][0])/2,y-18
  elif a=='notify':pts=[(x,y+h),(x,v),(u+l,v)]
  else:
   direction=1 if u>x else -1
   pts=[(x+w*direction,y),(u,y),(u,v-r)];tx,ty=(x+w*direction+u)/2,y-18
  parts.append('<polyline fill="none" stroke="#333" stroke-width="2" marker-end="url(#a)" points="'+' '.join(f'{xx},{yy}' for xx,yy in pts)+'"/>')
  if q:text(tx,ty,('拒絕' if no else '邀請') if i==0 else ('否' if no else '是'))
 for k,(x,y) in pos.items():
  t=typ[k];w,h=size(k)
  if t in ['start','end']:
   if t=='end':parts.append(f'<circle cx="{x}" cy="{y}" r="15" fill="white" stroke="black" stroke-width="2"/>')
   parts.append(f'<circle cx="{x}" cy="{y}" r="10"/>')
   if k in ['err','ok']:text(x+48,y,cn[k])
   if k=='s' and i in (1,3):text(x+77,y,'收到申請' if i==1 else '低庫存')
  elif t in ['decision','merge']:
   parts.append(f'<polygon points="{x-w},{y} {x},{y-h} {x+w},{y} {x},{y+h}" fill="white" stroke="#222" stroke-width="2"/>')
   if t=='decision':text(x,y,'重試？' if k=='retry' else ['邀請？','合格？','成功？','合格？','會員？'][i])
  else:
   fill='white' if t=='action' else '#222'
   parts.append(f'<rect x="{x-w}" y="{y-h}" width="{2*w}" height="{2*h}" rx="8" fill="{fill}" stroke="#222" stroke-width="2"/>')
   if t=='action':text(x,y,cn[k])
 parts.append('</svg>')
 return ''.join(parts)
page=['''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>P04–P08 ｜ Gold 審查</title>
<style>body{background:#f3f4f6;color:#202329;font:17px/1.65 system-ui;margin:auto;max-width:1480px;padding:0 3vw 4em}nav{position:sticky;top:0;background:#202329;padding:12px;z-index:1}nav a{color:white;margin:0 1.5vw}h2{margin-bottom:6px}section{scroll-margin-top:60px;margin:38px 0 70px}summary,a{cursor:pointer;color:#2a506d}details{margin:12px 0}main{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}article{border-radius:10px;background:white;padding:12px;text-align:center}article p{font-size:16px;margin:5px 0;min-height:50px}img{width:100%;cursor:zoom-in}aside{background:#dee6ee;padding:12px 18px;border-left:4px solid #345673}dialog{border:none;max-height:95vh;padding:5px}dialog img{height:90vh;width:85vw;object-fit:contain;cursor:zoom-out}dialog::backdrop{background:#0009}small{color:#52606d} @media(max-width:800px){main{grid-template-columns:1fr}}@media print{section{break-before:page}nav{display:none}}</style>
<h1>UML 活動圖｜Gold 人工審查</h1><p>研究者待審 · 先看藍框的判定邊界，再核對三張圖及下方逐條準則。點圖放大，再點關閉。原始英文與參考圖連結可展開。</p><nav>'''+''.join(f'<a href="#P0{i}">P0{i}</a>' for i in range(4,9))+'</nav>']
rows=[]
for i,title in enumerate(titles):
 cid=f'P0{i+4}';src,ref=[a for a in sources if a['case']==cid]
 desc=(R/src['file']).read_text()
 folder=D/'cases'/cid;folder.mkdir(exist_ok=True,parents=True)
 if (folder/'human_gold.json').exists():assert read(folder/'human_gold.json')['status']==draft
 spec=spec_for(i);save(folder/'spec.json',spec)
 human=[]
 for j,(rule,anchor) in enumerate(criteria[i],1):
  t=desc.index(anchor);start=desc.rfind('. ',0,t)+2 if '. ' in desc[:t] else 0
  stop=desc.find('. ',t+len(anchor));stop=len(desc) if stop<0 else stop+1
  if i==3 and j==1:stop=desc.index('Once the P.O.')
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
  draw=svg(g,pos,i);ElementTree.fromstring(draw);(folder/(v+'.svg')).write_text(draw)
  page.append(f'<article><strong>{head}</strong><p>{note}</p><img alt="{cid} {head}" src="data:image/svg+xml;base64,{base64.b64encode(draw.encode()).decode()}" onclick="large.src=this.src;document.querySelector(\'dialog\').showModal()"></article>')
 save(folder/'checks.json',report)
 page.append('</main><h3>人工判分準則</h3>'+''.join(f'<div><b>{r["id"]}</b>　{r["description"]}</div>' for r in human)+f'<p><small>自動檢查共 {len(spec["rules"])} 項，含跨情境重複測試。標準圖與等義圖通過，錯誤圖觸發 {len(bad)} 項。分支意義、終點與合理合併仍以人工審查為準。</small></p></section>')
 print(cid,len(human),len(spec['rules']),bad)
with (D/'gold_review.csv').open('w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['case','id','description','start','end','status']);w.writerows(rows)
page.append('<dialog onclick="this.close()"><img id="large" alt="放大圖"></dialog></html>')
(D/'review.html').write_text(''.join(page))
