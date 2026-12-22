from compare_repair import *
L={(x['case'],x['start'],x['arm']):x for x in csv.DictReader((F/'seven_groups.csv').open(encoding='utf-8-sig'))}
ev=read(F/'checks.json')
def pairs():
 for c in m.cases:
  for n in starts:
   a,b=[L[c,n,k] for k in ['G3','G3-A']]
   if a['after']==b['after']:continue
   p=origin(c,n).parent/'G3'
   if c=='P03':p= D/'runs/repair_redundancy_v1'/c/n/'G3' if n!='defect' else origin(c,n).parent/'G3_evidence'
   decision=read(p/'decision.json')
   old=decision.get('evidence',decision.get('trigger_evidence'))
   new=ev[f'{c}/{n}/A']['evidence']
   yield c,n,p,old,new
if __name__=='__main__':
 for c,n,p,old,new in pairs():
  print(c,n,str(old)[:450],str(new)[:130])

def report():
 import base64,html,tempfile
 from pathlib import Path
 notes=[
 '拒絕與核准都走到付款。舊版以退回後的重新輸入、產表及審核次數抓到短路。新版只約束已發生的每輪，不要求拒絕後必須有下一輪。',
 '核准後判斷兩次且付款兩次。舊版有次數與重讀證據。新版付款為最後動作就可符合終點要求。',
 '輸入費用有多條入線，且二次審核、付款。舊版暫補合流後繼續檢查。新版僅報格式，修好合流仍重複付款。',
 '和生成一同類，雖然 guard 大小寫不同，核准後仍支付兩次。新版未限制上限。',
 '重試回到填寫說明。舊版檢查說明次數，新版只要求說明在上傳前，重填亦滿足。',
 '舊版補合流後指出重複請購，新版只報出貨與付款節點格式。修後保留兩次建單。',
 '兩組都只報格式。舊提示另含建單一次的測項，修後重用出貨迴圈。新版仍兩次建單，重送活動也有兩條入線。不能確定單次輸出差異的原因。',
 '舊版指出連建兩單。新版修好出貨合流，但至少一次容許兩次。',
 '已知 SLA 仍強制查閱。舊版已知情境要求零次。新版不熟悉時才要求查閱，沒有禁止其他情況查閱。原文可略過與禁止須分開。',
 '選擇重試卻直接結束。舊版依重試次數檢查資料輸入次數，新版只檢查起始活動。',
 '反向案例。舊版修完重填節點不可達，直接回登入。新版重填後合流再登入。兩者均收到格式提示。']
 keys=['P03/defect','P03/natural_1','P03/natural_2','P03/natural_3','P06/defect','P07/natural_1','P07/natural_2','P07/natural_3','P11/defect','P13/defect','P13/natural_3']
 sections=[];index=[];links=[]
 def image(g):
    with tempfile.TemporaryDirectory() as t:
        f=Path(t)/'g.svg';act.portable_svg(g,f)
        return '<img src="data:image/svg+xml;base64,'+base64.b64encode(f.read_bytes()).decode()+'">'
 for j,(c,n,p,o,h) in enumerate(pairs()):
    assert c+'/'+n==keys[j]
    title=c+' '+('人工錯圖' if n=='defect' else '生成'+n[-1])
    base=read(origin(c,n)/'diagram.json')
    fixed=read(p/'diagram.json')
    called=L[c,n,'G3-A']['call']=='True'
    new=newgraph(c,n,'A')[0] if called else base
    cards=''.join('<div><h3>'+name+'</h3>'+image(g)+'</div>' for name,g in [('原圖',base),('舊 G3'+(' ✗' if j==10 else ' ✓'),fixed),('G3-A'+(' ✓' if j==10 else ' ✗')+('' if called else ' · 未送修'),new)])
    index.append(f'<a href="#p{j}">{title}</a>')
    sections.append(f'<section id="p{j}"><h2>{title}</h2><p>{notes[j]}</p><details><summary>展開兩組送修證據</summary><pre>'+html.escape(json.dumps({'舊 G3':o,'G3-A':h},ensure_ascii=False,indent=2))+'</pre></details><main>'+cards+'</main><a href="#">回目錄</a></section>')
    links.append(dict(case=c,start=n,old=str(p.relative_to(D)),new=str((F/c/n/'A').relative_to(D)) if called else 'unchanged',note=notes[j]))
 assert len(sections)==11
 savecsv('pair_evidence.csv',links)
 (m.D/'18_G3_pairs.html').write_text('''<!doctype html><html lang="zh-Hant"><meta charset=utf-8><title>G3 與 G3-A 逐圖比較</title><style>body{font:17px/1.6 system-ui;margin:3%;color:#222}a{color:#24526a;margin:6px;display:inline-block}section{border-top:2px solid #333;margin:36px 0}main{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}img{width:100%}h3{text-align:center;background:#eee;position:sticky;top:0}pre{max-height:36vh;overflow:auto}summary{cursor:pointer}@media(max-width:800px){main{grid-template-columns:1fr}}</style><h1>舊 G3 與 G3-A｜11 張結果不同的圖</h1><p>同為正確 74 張，僅舊版正確 10 張，僅新版正確 1 張，兩者皆錯 5 張。圖依原始節點與連線重繪，✓ 表示符合判準，✗ 表示未通過。</p>'''+''.join(index+sections)+'</html>')
if __name__=='__main__':report()
