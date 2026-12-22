import contextlib,csv,io,json,tempfile,unittest
from pathlib import Path
from formal import evaluate,request
from extract import D,SCHEMA,prompt,formal_validate,load

def line(*labels):
    nodes=[dict(id=str(i),type=t,label=l) for i,(t,l) in enumerate(
        [('start','')]+[('action',l) for l in labels]+[('end','')])]
    return dict(nodes=nodes,edges=[dict(source=str(i),target=str(i+1)) for i in range(len(nodes)-1)])

def spec(t='AtLeastOne',args='A',**extra):
    text='Record receipt. Inspect package. Close file.'
    acts=[dict(id=k,label=x) for k,x in zip('ABC',text[:-1].split('. '))]
    c=dict(id='C1',template=t,args=list(args),condition='true',scope='case',evidence=[text])
    c.update(extra)
    return dict(text=text,version='dev',reviewer='fixture',approved=True,parents={'C1':['R1']},
                document=dict(activities=acts,constraints=[c],exceptions=[]),scenarios=[dict(id='regular')])

def graph(seq):
    return line(*[spec()['document']['activities'][ord(i)-65]['label'] for i in seq])

def parallel():
    g=graph('AB')
    g['nodes']+= [dict(id='f',type='fork',label=''),dict(id='j',type='join',label='')]
    g['edges']=[dict(source=a,target=b) for a,b in ['0f','f1','f2','1j','2j','j3']]
    return g

class Formal(unittest.TestCase):
    def test_batch(self):
        from run_trigger import run
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            d=Path(tmp)
            run(d)
            data=load((d/'checks.json').read_text())
            with (d/'results.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(data),270)
            self.assertEqual(set(data),{'/'.join([r['case'],r['start'],r['arm']]) for r in rows})
            bank=load((d/'rules.json').read_text())
            self.assertEqual(sum(not v['checks'] for v in data.values()),24)
            for key,v in data.items():
                case,_,arm=key.split('/')
                if not v['checks']:
                    self.assertTrue(v['evidence']['format_errors'] or not bank[case][arm])
                else:
                    self.assertEqual(len(v['checks']),len(bank[case][arm])*len({r['scenario'] for r in v['checks']}))
                self.assertTrue(all(r['id'].startswith(case+'-'+arm) for r in v['checks']))
            self.assertTrue(any(r['witness'] for v in data.values() for r in v['checks']))
    def test_schema(self):
        self.assertTrue(prompt('X').startswith((D/'26_extraction_prompt.txt').read_text()))
        self.assertEqual(len(SCHEMA['properties']['constraints']['items']['oneOf']),11)
        for s in [spec('NotCoExistence','AB'),spec(evidence=['fiction']),spec('ExactCount',n=-1),spec(args='D')]:
            with self.assertRaises(ValueError):formal_validate(s['document'],s['text'])
        with self.assertRaises(ValueError):load('{"a":1,"a":2}')
    def test_templates(self):
        for t,args,ok,bad in [('AtLeastOne','A','AB','B'),('Absence','A','B','A'),
            ('AtMostOne','A','B','AA'),('ExactCount','A','A','B'),('Init','A','AB','BA'),
            ('End','A','BA','AB'),('Response','AB','AB','BA'),('Precedence','AB','AB','BA'),
            ('Synchronization','ABC','BAC','ACB'),('PerCycle','AB','ABAB','ABA'),
            ('ConcurrentEnable','AB',None,'AB')]:
            with self.subTest(t=t):
                s=spec(t,args,**({'n':1} if t=='ExactCount' else {}))
                self.assertEqual(evaluate(s,parallel() if ok is None else graph(ok),'demo')['state'],'pass')
                ev=evaluate(s,graph(bad),'demo')
                self.assertTrue(ev['trigger'])
                self.assertEqual(ev['evidence'][0]['id'],'C1/regular')
    def test_rounds(self):
        s=spec('Precedence','BC',scope='cycle:A')
        self.assertTrue(evaluate(s,graph('ABCAC'),'x')['trigger'])
        for seq,status in [('BC','pending'),('AB','untriggered')]:
            self.assertEqual(evaluate(s,graph(seq),'x')['checks'][0]['status'],status)
        s=spec(condition='not approved',scope='cycle:A')
        s['scenarios'][0]['sequences']={'approved':[False]}
        self.assertEqual(evaluate(s,graph('AA'),'x')['state'],'pending')
    def test_provenance(self):
        s=spec(condition='amount > 5000')
        s['scenarios']=[dict(id=str(n),values=dict(amount=n)) for n in [5001,5000]]
        s['document']['constraints'].append(dict(s['document']['constraints'][0],id='C2',args=['B']))
        s['parents']['C2']=['R2']
        result=evaluate(s,graph('B'),'demo')
        self.assertEqual(result['checks'][0]['status'],'inapplicable')
        self.assertEqual(result['parents'][result['evidence'][0]['parent']],['R1'])
        s['document']['constraints'].reverse()
        s['scenarios'].reverse()
        self.assertEqual(result['checks'],evaluate(s,graph('B'),'demo')['checks'])
        s['approved']=False
        with self.assertRaises(ValueError):evaluate(s,graph('A'),'demo')
    def test_mapping(self):
        s=spec()
        s['aliases']={'A':['Pay > $5000']}
        self.assertEqual(evaluate(s,line('PAY > $5000'),'x')['state'],'pass')
        for label in ['Pay < $5000','Do not pay > $5000','Receive > $5000','Pay > $5001','Pay > €5000']:
            ev=evaluate(s,line(label),'x')
            self.assertEqual(ev['state'],'pending')
            self.assertFalse(ev['trigger'])
        s['aliases']['B']=['Pay > $5000']
        self.assertFalse(evaluate(s,line('Pay > $5000'),'x')['trigger'])
    def test_independent_count(self):
        s=spec('AtMostOne')
        self.assertTrue(evaluate(s,line('Record receipt','Unknown','Record receipt'),'x')['trigger'])
        self.assertFalse(evaluate(s,line('Record receipt','Unknown'),'x')['trigger'])
    def test_interview(self):
        s=spec('ExactCount',n=1)
        s['aliases']={'A':['Interview']}
        s['pairs']=[['Arrange','Interview','A']]
        for n,state in [(1,'pass'),(2,'failed')]:
            self.assertEqual(evaluate(s,line(*(['Arrange','Interview']*n)),'x')['state'],state)
        self.assertEqual(evaluate(s,line('Arrange'),'x')['state'],'pending')
    def test_block(self):
        g=parallel()
        g['nodes'][-2]['type']='decision'
        g['edges'][1]['guard']='True'
        g['edges'][2]['guard']='False'
        g['nodes'][1]['label']='unresolved'
        r=evaluate(spec(),g,'x')
        self.assertTrue(r['trigger'])
        self.assertEqual(r['evidence'][0]['blocked'][0]['node'],'j')
        g=parallel()
        g['nodes'][-1]['type']='action'
        g['nodes'][-1]['label']='Close file'
        self.assertEqual(evaluate(spec(),g,'x')['state'],'pass')
    def test_final(self):
        g=parallel()
        g['nodes'].pop()
        g['edges']=g['edges'][:3]+[dict(source='1',target='3',guard='False'),dict(source='2',target='3')]
        ev=evaluate(spec(args='B'),g,'x')
        self.assertEqual(ev['state'],'pass')
        self.assertFalse(ev['trigger'])
    def test_limits(self):
        self.assertEqual(evaluate(spec(),graph('A'*105),'x')['state'],'pending')
        self.assertEqual(evaluate(spec(),'{','x')['layer'],'data')
        g=graph('A')
        g['edges'].append(dict(source='2',target='1'))
        self.assertEqual(evaluate(spec(),g,'x')['layer'],'structure')
    def test_requests(self):
        s=spec()
        s['aliases']={'B':['SECRET']}
        g=graph('B')
        ev=evaluate(s,g,'x')
        for arm in ['G1','G2','G3','critic','G4']:
            req=request(arm,s['text'],{},criteria=['REVIEWED'],graph=g,result=ev,critique=[{'claim':'CRITIC'}])
            self.assertEqual(len(req),1)
            body=req[0]['content']
            self.assertNotIn('SECRET',body)
            self.assertEqual('REVIEWED' in body,arm!='G1')
            self.assertEqual('CRITIC' in body,arm=='G4')
            self.assertEqual('regular' in body,arm=='G3')
    def test_metrics(self):
        from formal_metrics import summarize
        rows=[dict(id=i,before=a,after=b,decision=d,sent=d=='failed',changed=True,equivalent=True)
              for i,(a,b,d) in enumerate([('failed','pass','failed'),('pass','invalid','failed'),
                 ('pass','pass','pass'),('failed','failed','pass'),('failed','pending','pending')])]
        cost=dict(stage='extract',id='shared',calls=1,tokens=7)
        result=summarize(rows,[cost,cost])
        self.assertEqual(result['costs']['extract']['calls'],1)
        for key in ('TP','FP','FN','TN','undecided','fixed','damaged','equivalent_rewrite','unnecessary'):
            self.assertEqual(result['counts'][key],1)
        self.assertEqual(result['rates']['overall'],2/5)
        self.assertEqual(result['rates']['semantic'],2/3)
        self.assertIsNone(summarize([])['rates']['damage'])
    def test_failure_log(self):
        from extract import run
        from argparse import Namespace
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp,patch('urllib.request.urlopen') as api:
            api.return_value=io.BytesIO(b'{"done":true,"message":{"content":"{}"}}')
            folder=Path(tmp)/'one'
            with self.assertRaises(ValueError):
                run(Namespace(mode='run',source=D/'example/source.txt',out=folder,model='mock',seed=0))
            self.assertEqual(api.call_count,1)
            self.assertEqual(load((folder/'request.json').read_text())['format'],SCHEMA)
            self.assertFalse(load((folder/'failure.json').read_text())['retry'])
    def test_retry_wait(self):
        g=graph('AB')
        g['edges'].append(dict(source='2',target='1'))
        ev=evaluate(spec(),g,'retry')
        self.assertEqual(ev['evidence'][0]['blocked'][0]['missing'],['2'])
    def test_gates(self):
        s=spec()
        g=graph('A')
        cfg=dict(criteria=['Record receipt'],graph=g,result=evaluate(s,g,'x'))
        self.assertIsNotNone(request('G2',s['text'],{},**cfg))
        for arm in ('G3','G4'):self.assertIsNone(request(arm,s['text'],{},**cfg))
        g['edges'].append(dict(source='2',target='1'))
        cfg['result']=evaluate(s,g,'x')
        for arm in ('G2','G3','G4'):self.assertIsNotNone(request(arm,s['text'],{},**cfg))
