"""Development annotations. Each row links old R numbers, operator, operands, evidence sentence IDs, optional condition and scope."""
from pathlib import Path
import re,json,csv
from validate_constraints import validate
D=Path(__file__).resolve().parent
R=D.parent
out=D/'work/phase4'
ops=dict(I='Init',E='End',A='AtLeastOne',P='Precedence',F='Response',N='Absence',C='ConcurrentEnable',S='Synchronization',L='PerCycle')
cases={}
def case(i,names,rules,issues):
 cases[i]=(names,rules.strip().splitlines(),issues)
case(1,'Review invoice formally|Check invoice accuracy|Approve invoice|Trigger payment','''
1 A a 2
1 A b 2
1 P ad 2,5
1 P bd 2,5
2 A c 3 amount>5000
2 P cd 3,5 amount>5000
4 E d 5 payment_triggered
''',[('1',1,'採購至交貨階段視為背景或獨立活動，原文未說明要展開到哪一層。'),('3',1,'低額繼續是否禁止額外核准，不能只靠條件的反面推得。')])
case(2,'Receive order|Send invoice|Ship products|Receive payment','''
1 I a 1
1 P ab 1,2
1 P ac 1,2
2 A b 2
2 A c 2
2 C bc 2
3 P bd 3
34 A d 3,4
''',[('2,3,4',0,'所有分支完成才結束，終止節點須另查同步，不固定收款與出貨的先後。')])
case(3,'Enter expenses|Generate spreadsheet|Review request|Pay expenses','''
1 I a 1
13 L abc 1,2,3,4,7
4 P cd 3,5,8 approved cycle:a
4 E d 9 paid
''',[('3,4,6,7',0,'退件須進入下一輪，單靠每輪活動順序不能保證回跳。'),('5,6,7,8,9',1,'再次查驗是否獨立審核，付款為允許或義務，均需分開裁決。')])
case(4,'Review CV|Schedule interview|Conduct interview','''
1 I a 1
2 N c 2,3,4 not_invited
3 A b 3 invited
3 P ab 1,3 invited
3 P bc 3,4 invited
3 E c 3,4 invited
''',[('2',1,'拒信是決策描述或需獨立寄信，終止以拒絕分支查驗。')])
case(5,'Receive loan application|Assess loan risk|Check credit history|Assess eligibility|Prepare acceptance pack|Reject application|Send acceptance pack','''
1 I a 1
1 P ab 1,2
1 P ac 1,2
1 A b 2
1 A c 2
1 C bc 2
2 A d 3
2 S bcd 2,3
3 A e 4,7 eligible
3 P de 3,4,7 eligible
3 A g 4,7,8 eligible
3 P eg 4,7,8 eligible
3 E g 8,9 eligible
4 A f 5 not_eligible
4 P df 3,5 not_eligible
4 E f 5,6 not_eligible
''',[])
case(6,'Add image description|Upload image','''
1 I a 1
1 A b 1
1 P ab 1
2 E b 1,2,3 success
''',[('4,5,7',1,'繼續流程的回跳位置未明示。舊圖只重傳，不強制讀文字者推得說明只能填一次。'),('6,8',0,'放棄時須到錯誤終點，End(活動) 不能區分終點類型。')])
case(7,'Create purchase requisition|Submit purchase order|Ship material|Check shipment|Communicate shipment problems|Send payment','''
1 A a 2,3
1 A b 3
1 P ab 2,3
2 A c 4
2 P bc 3,4
3 P cd 4,5
3 A e 5,7,9 not_accepted cycle:c
3 F ec 7,9,11
4 A f 5,6,8 accepted cycle:c
4 P df 5,6,8 accepted cycle:c
4 E f 10 payment_sent
''',[('2,3',1,'請購重述或建單兩次無法由字面排除。'),('5,7,8,9,11',0,'重送後必須重驗及不可跳輪付款，另查迴圈轉移。')])
case(8,'Write letter|Obtain first letter|Check membership|Obtain second letter|Pay fee|Receive card','''
1 I a 1
1 A b 2
1 P ab 2
1 A c 3
1 P bc 2,3
2 E c 3,5,6,8 not_member
3 A d 3,4,6,7 member
3 P cd 3,4,6,7 member
4 F de 9
4 P de 9
4 F ef 10
4 P ef 10
''',[('3,4,5,6,7,8',1,'再查會員和再領第二封信是獨立行為還是重述，次數另列。')])
case(9,'Receive applications|Verify applications|Produce application packs|Archive applications|Dispose applications','''
1 I a 1
1 A b 2
1 P ab 2
2 A c 3
2 P bc 3
3 A d 4
3 P cd 4
4 P de 4,5
4 E e 5
''',[])
case(10,'Gather part information|Check local inventory|Retrieve local part|Record customer details|Order part from Disuki','''
1 I a 1
1 A b 2
1 P ab 1,2
2 P bc 2,3 local
2 E c 3,5 local
3 A d 4,6 not_local
3 P bd 2,4,6 not_local
3 P de 6 not_local
3 E e 6,7 not_local
''',[])
case(11,'Check SLA|Look up SLA details|Enter required processing date','''
1 I a 1
2 A b 2 not_known
2 P ab 1,2 not_known
3 P bc 2,4 not_known
3 P ac 4
3 E c 4,5
''',[('2,3',1,'已知時可繼續，是否明令禁止再次查閱並不明確。')])
case(12,'Check amount|Evaluate expense report|Approve expense report','''
3 A b 3 amount>=200
34 P bc 3,4 amount>=200
4 A c 3,4 amount>=200_and_acceptable
4 N c 3,5 amount>=200_and_not_acceptable
1 I a 1
2 A c 2 amount<200
2 P ac 1,2 amount<200
3 P ab 1,3 amount>=200
4 E c 3,4 amount>=200_and_acceptable
4 E b 3,5 amount>=200_and_not_acceptable
''',[('2,3',1,'低額直接核准是否明確禁止先評估，需統一分支排他政策。')])
case(13,'Provide Flickr credentials','''
1 I a 1
''',[('2,3,4,5,6,7',0,'每次失敗選重試必須再次輸入並判斷，成功或放棄終止。首輪輸入不能充當下一輪重填的證據。')])
case(14,'Prepare shipment|Bill customer','''
1 C ab 1
2 A a 1
2 A b 1
''',[('1,2',0,'等待兩支線完成才終止須另查終點同步。')])
case(15,'Pick up order|Request stock check|Check inventory|Request shipping details|Receive shipping details|Send goods|Send invoice|Receive payment','''
1 I a 1
1 A b 2
1 P ab 2
1 A c 3
1 P bc 3
2 E c 3,4 rejected
3 A d 4,5 not_rejected
3 P cd 3,4,5 not_rejected
3 A e 5,6 not_rejected
3 P de 5,6 not_rejected
4 A f 5,6,7 not_rejected
4 A g 5,6,7 not_rejected
4 C fg 6,7 not_rejected
5 E h 7,8 payment_received
''',[('6,7,8',1,'同時的範圍及收款是否須等兩者完成，圖比文字更明確。')])
# R-level differences between the old diagram-based decision and the text-only input.
limits={
1:{3:'免核准不等於禁止核准。'},
2:{4:'終點同步須另驗。'},
3:{2:'回跳須查路徑。',3:'本輪投影未保證回跳。',4:'核准後可付款，未強制一定付款或恰一次。',5:'不規定固定輪數，退出另驗。'},
4:{2:'拒信不強制獨立活動，僅保留不面試，終止另查。'},
5:{3:'不強制恰一份。',4:'拒絕後結束未單獨禁止寄件。'},
6:{1:'說明無恰一次上限。',2:'不檢查終止前是否另詢問重試。',3:'回跳目標未明示。',4:'錯誤終點另驗。'},
7:{1:'不採圖示恰一次。',3:'重送及重驗另驗。',4:'無付款次數上限。'},
8:{2:'結束未單獨檢查禁止繳費及領卡。',3:'重複查驗及次數不納入。'},
10:{2:'未明示禁止額外活動。',3:'登記次數上限未明示。'},
11:{2:'不另外禁止已知時查閱。'},
12:{2:'未單獨禁止額外評估。'},
13:{2:'登入結果是決策，終止另驗。',3:'跨輪重填及重新判斷另驗。',4:'放棄後終止另驗。'},
14:{2:'完成要求不等於次數或終點同步。'},
15:{2:'結束未單獨禁止後續活動。',3:'未另外推導拒絕分支的禁止義務。',5:'等待雙方與收款次數不由文字單獨確立。'}}
def write(p,d):
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def build():
 summary=[];index=[];links=[];issues=[]
 for i,(names,rows,extra) in cases.items():
  cid=f'P{i:02}';folder=out/cid;folder.mkdir(exist_ok=True,parents=True)
  text=(R/'private_sources'/cid/'description.txt').read_bytes().decode()
  sentences=re.split(r'(?<=\.) (?=[A-Z])',text)
  source=R/('' if i<4 else 'validation_v1' if i<9 else 'validation_v2')/'cases'/cid/'human_gold.json'
  old=json.loads(source.read_text(encoding='utf8'))['criteria']
  mapping={r['id']:[] for r in old}
  def ev(x):
   if i==6 and x in ('4,5,7','6,8'):return [' '.join(sentences[3:])]
   return [sentences[int(n)-1] for n in x.split(',')]
  labels=dict(zip('abcdefgh',names.split('|')))
  data=dict(activities=[dict(id=k,label=v) for k,v in labels.items()],constraints=[],exceptions=[])
  for j,row in enumerate(rows,1):
   rr,op,args,nums,*opt=row.split()
   condition=opt[0] if opt else 'true'
   for k,v in [('not_invited','not invited'),('not_local','not local'),('not_known','not known'),('not_eligible','not eligible'),('not_rejected','not rejected'),('not_accepted','not accepted'),('_and_not_',' and not '),('_and_',' and '),('>=200',' >= 200 EUR'),('<200',' < 200 EUR'),('>5000',' > 5000 USD')]:condition=condition.replace(k,v)
   code=f'C{j:02}'
   rule=dict(id=code,template=ops[op],args=list(args),condition=condition,scope=opt[1] if len(opt)>1 else 'case',evidence=ev(nums))
   data['constraints'].append(rule)
   for num in rr:mapping[cid+'-R'+num].append(code)
   index.append([cid,code,'|'.join(rr),ops[op],', '.join(labels[k] for k in args),condition,rule['scope'],nums])
  for nums,amb,reason in extra:
   status='AMBIGUOUS' if amb else 'UNSUPPORTED'
   data['exceptions'].append(dict(reason=reason,status=status,evidence=ev(nums)))
   issues.append([cid,status,nums,reason])
  result=validate(data,text)
  assert not result['warnings'],(cid,result)
  for r in old:
   rid=r['id'];note=limits.get(i,{}).get(int(rid.split('-R')[1]),'')
   assert mapping[rid] or note,rid
   links.append([cid,rid,r['description'],'|'.join(mapping[rid]),'另列' if not mapping[rid] else '部分對應' if note else '有對應',note])
  summary.append([cid,len(old),len(rows),len(extra),result['text_sha256']])
  for filename,obj in [('gold',data),('map',mapping),('validation',result)]:write(folder/(filename+'.json'),obj)
 for file,fields,items in [('coverage','case R_id original C_ids coverage note',links),('constraints','case C_id R_numbers template activities condition scope sentences',index),('exceptions','case status sentences reason',issues),('summary','case criteria candidates exceptions source_sha256',summary)]:
  with (out/(file+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
   w=csv.writer(f);w.writerow(fields.split());w.writerows(items)
 from collections import Counter
 print(len(summary),len(links),len(index),Counter(x[1] for x in issues),Counter(x[4] for x in links))
if __name__=='__main__':build()
