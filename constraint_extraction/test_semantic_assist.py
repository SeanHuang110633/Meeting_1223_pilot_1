import json,unittest
from unittest.mock import Mock
from test_formal import spec,graph,line
from formal import evaluate,D
from semantic_assist import PROMPT,load,parse,prepare,replay

class Matching(unittest.TestCase):
    def test_frozen_luna(self):
        count=0
        for folder in sorted((D.parent/'calibration/M3_luna/runs/trial01').glob('job*')):
            b=load((folder/'prompt.txt').read_text()[len(PROMPT):])
            doc=dict(activities=[dict(id=i,label=v) for i,v in b['actions'].items()])
            k,body,q=prepare(doc,{i:dict(label=v,events=None) for i,v in b['queries'].items()})
            result=replay(folder)(q)
            count+=len(parse(k,body,result['raw']))
        self.assertEqual(count,120)
    def test_skip(self):
        model=Mock()
        evaluate(spec(),graph('A'),'skip',matcher=model)
        evaluate(spec(),'{','broken',matcher=model)
        model.assert_not_called()
    def test_isolation(self):
        model=Mock(return_value=dict(raw='{"Q01":"A0"}'))
        s=spec()
        s['aliases']={'A':['private synonym']}
        r=evaluate(s,line('Log receipt'),'id',matcher=model)
        model.assert_called_once()
        prompt=model.call_args.args[0]
        for secret in ['private synonym','R1','C1','regular','AtLeastOne',s['text']]:
            self.assertNotIn(secret,prompt)
        self.assertEqual(r['state'],'pass')
        self.assertEqual(r['semantic_match']['baseline_state'],'pending')
        self.assertFalse(r['trigger'])
    def test_candidate_violation(self):
        model=lambda _:dict(raw='{"Q01":"A0"}')
        r=evaluate(spec('Absence'),line('Log receipt'),'id',matcher=model)
        self.assertTrue(r['semantic_match']['candidate_trigger'])
        self.assertEqual(r['state'],'pending')
        self.assertFalse(r['trigger'])
        self.assertFalse(r['evidence'])
    def test_preserve_independent_evidence(self):
        r=evaluate(spec('AtMostOne'),line('Record receipt','Something','Record receipt'),'id',
                   matcher=lambda _:dict(raw='{"Q01":"review"}'))
        self.assertTrue(r['trigger'])
    def test_bad_responses(self):
        for raw in ['{}','{"Q01":"A0","Q01":"A1"}','{"Q01":"A99"}','not json','{"Q01":"none"}','{"Q01":"review"}']:
            r=evaluate(spec(),line('Log receipt'),'id',matcher=lambda _:dict(raw=raw))
            self.assertEqual(r['state'],'pending')
            self.assertFalse(r['trigger'])
            self.assertEqual(r['semantic_match']['raw'],raw)
        for model in [Mock(side_effect=TimeoutError()),Mock(return_value=dict(raw='{"Q01":"A0"}',incomplete=True))]:
            r=evaluate(spec(),line('Log receipt'),'id',matcher=model)
            self.assertEqual(r['semantic_match']['status'],'error')
            model.assert_called_once()
    def test_conflicts(self):
        for label in ['Do not record receipt','Record receipt < 500','Send receipt','Receive receipt']:
            r=evaluate(spec(),line(label),'id',matcher=lambda _:dict(raw='{"Q01":"A0"}'))
            self.assertEqual(r['semantic_match']['choices'][label]['status'],'conflict')
            self.assertFalse(r['trigger'])
