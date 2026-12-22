import unittest,tempfile,csv,json
from pathlib import Path
from formal_runner import run
from formal_review import export,report,read
from test_formal import spec,graph

def response(obj):
    return dict(done=True,message=dict(content=json.dumps(obj)),prompt_eval_count=12,eval_count=3)

class Runner(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out=Path(tmp.name)/'one'
        self.spec=dict(spec(),criteria=['Business requirement'],variables={'x':'numeric input'},
                       aliases={'B':['PRIVATE_ALIAS']})
    def execute(self,call,start=None):
        return run(self.spec,self.out,'anonymous_model',123,call,start=start,matcher_model='matcher')
    def test_chain(self):
        bad=graph('B')
        issues=[dict(claim='Missing receipt',node_ids=['1'])]
        replies=iter([bad,dict(diagram=graph('A')),dict(diagram=graph('A')),dict(issues=issues),dict(diagram=graph('AB'))])
        calls=[]
        def call(req):
            calls.append(req)
            return response(next(replies))
        records=self.execute(call)
        from audit_requests import audit
        self.assertEqual(len(audit(self.out)),5)
        self.assertEqual(len(calls),5)
        for i,c in enumerate(calls):
            self.assertEqual(c['options']['seed'],123)
            self.assertEqual(len(c['messages']),1)
            body=c['messages'][0]['content']
            self.assertNotIn('PRIVATE_ALIAS',body)
            self.assertEqual('Business requirement' in body,i>0)
            self.assertEqual(json.dumps(bad,sort_keys=True) in body,i>0)
            self.assertEqual('C1/regular' in body,i==2)
            self.assertEqual('Missing receipt' in body,i==4)
        self.assertTrue(all(records[a]['sent'] for a in ('G2','G3','G4')))
        with self.assertRaises(FileExistsError):self.execute(call)
        dest=self.out.parent/'reviews'
        export(dest,[self.out])
        public=dest/'blind'
        self.assertEqual(len(list(public.glob('*.svg'))),3)
        for f in public.iterdir():
            for marker in ('anonymous_model','PRIVATE_ALIAS','G3','model_name'):
                self.assertNotIn(marker,f.read_text())
        with (public/'ratings.csv').open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['id','verdict','minutes'])
            for p in public.glob('*.json'):
                verdict='failed' if read(p)['graph']['nodes'][1]['label']==bad['nodes'][1]['label'] else 'pass'
                w.writerow([p.stem,verdict,2])
        shared=dict(id='case',stage='extract',calls=1,tokens=20)
        stats=report(dest,public/'ratings.csv',[shared,shared])
        self.assertEqual(stats['costs']['review']['minutes'],6)
        self.assertEqual(stats['costs']['extract']['calls'],1)
        self.assertEqual(stats['costs']['repair']['tokens'],45)
        self.assertEqual(stats['groups'][2]['rates']['fixed'],1)
    def test_invalid(self):
        rows=self.execute(lambda _:response({}))
        self.assertEqual(len(read(self.out/'costs.json')),1)
        self.assertTrue(all(r['evaluation']['layer']=='data' for r in rows.values()))
    def test_timeout(self):
        def timeout(req):raise TimeoutError('timeout')
        rows=self.execute(timeout,graph('A'))
        self.assertEqual(rows['G2']['status'],'incomplete')
        self.assertEqual(rows['G3']['status'],'keep')
        self.assertEqual(rows['G4']['status'],'critique_error')
        self.assertEqual(len(read(self.out/'costs.json')),2)
    def test_match(self):
        calls=[]
        def send(req):
            calls.append(req)
            return response({'Q01':'A0'} if req['model']=='matcher' else {'issues':[],'diagram':graph('A')})
        start=graph('A')
        start['nodes'][1]['label']='Log receipt'
        records=self.execute(send,start)
        self.assertEqual(records['G1']['evaluation']['state'],'pass')
        self.assertEqual(calls[0]['model'],'matcher')
        self.assertNotIn('Business requirement',str(calls[0]))
        self.assertEqual(records['G3']['status'],'keep')
    def test_extra_context_rejected(self):
        from audit_requests import audit
        self.execute(lambda _:response({'issues':[],'diagram':graph('B')}),graph('A'))
        audit(self.out)
        p=self.out/'G2_repair.request.json'
        req=read(p)
        req['messages'].append(dict(role='user',content='extra'))
        p.write_text(json.dumps(req))
        with self.assertRaises(ValueError):audit(self.out)
    def test_equivalence_requires_judgment(self):
        self.execute(lambda _:response({'issues':[],'diagram':graph('AB')}),graph('A'))
        dest=self.out.parent/'reviews'
        export(dest,[self.out])
        sheet=dest/'blind/ratings.csv'
        with sheet.open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['id','verdict','minutes'])
            for p in (dest/'blind').glob('*.json'):w.writerow([p.stem,'pass',1])
        stats=report(dest,sheet)
        self.assertEqual(stats['groups'][1]['counts']['equivalence_pending'],1)
        p=dest/'pairs.csv'
        p.write_text(p.read_text().replace(',,\n',',yes,1\n'))
        stats=report(dest,sheet)
        self.assertEqual(stats['groups'][1]['counts']['equivalent_rewrite'],1)
        self.assertEqual(stats['costs']['review']['minutes'],3)
