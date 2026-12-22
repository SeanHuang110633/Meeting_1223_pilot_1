import unittest, tempfile, json, argparse, contextlib,io
from unittest.mock import patch
from extract import D,load,read,validate,compare,run,prompt
from schema_build import schema,arity

class Pilot(unittest.TestCase):
    def setUp(self):
        self.s=read(D/'example/source.txt')
        self.g=load(read(D/'example/gold.json'))
        self.r=self.g['constraints'][0]
    def test_schema(self):
        self.assertEqual(load(read(D/'constraint_schema.json')),schema)
        self.g['activities'].append(dict(id='C',label='Finish'))
        for t,n in arity.items():
            self.r.update(template=t,args=list('ABC'[:n or 2]))
            if t=='ExactCount':self.r['n']=1
            validate(self.g,self.s)
            self.r.pop('n',None)
    def test_direction(self):
        result=compare(self.g,load(read(D/'example/reversed.json')))
        self.assertEqual(result['f1'],0.5)
    def test_duplicate(self):
        self.g['constraints'].append(dict(self.r,id='C3'))
        self.assertIn('duplicate',validate(self.g,self.s)['warnings'][0])
    def test_bad(self):
        for update in [dict(args=['A']),dict(args=['A','D']),dict(evidence=['made up']),dict(template='Fake'),dict(id='C2'),dict(scope='cycle:K'),dict(n=True),dict(template='ExactCount',args=['A'],n=0)]:
            self.g['constraints'][0]=dict(self.r,**update)
            with self.assertRaises(ValueError):validate(self.g,self.s)
    def test_contradiction(self):
        self.r.update(template='AtLeastOne',args=['B'])
        self.g['constraints'][1]['template']='Absence'
        self.assertIn('contradiction',validate(self.g,self.s)['warnings'][0])
    def test_repeated(self):
        self.assertTrue(validate(self.g,self.s+self.s)['warnings'])
    def test_symmetric(self):
        self.r['template']='ConcurrentEnable'
        p=json.loads(json.dumps(self.g));p['constraints'][0]['args'].reverse()
        self.assertEqual(compare(self.g,p)['f1'],1)
    def test_json(self):
        with self.assertRaises(ValueError):load('{"a":1,"a":2}')
    def test_isolated_call(self):
        with tempfile.TemporaryDirectory() as tmp,patch('urllib.request.urlopen') as api,contextlib.redirect_stdout(io.StringIO()):
            api.return_value=io.BytesIO(json.dumps(dict(done=True,message=dict(content=json.dumps(self.g)))).encode())
            a=argparse.Namespace(mode='run',source=D/'example/source.txt',out=D/tmp/'sample',model='gemma4:12b',seed=1)
            run(a)
            self.assertEqual(json.loads(api.call_args.args[0].data)['messages'],[dict(role='user',content=prompt(self.s))])
            self.assertTrue((a.out/'report.json').exists())
            with self.assertRaises(FileExistsError):run(a)
