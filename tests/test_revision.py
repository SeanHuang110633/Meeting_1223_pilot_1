import sys, unittest, json, copy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from activity import evaluate, repair_evidence, guard_value
from semantic import suggest

class Revision(unittest.TestCase):
    def test_literal_only(self):
        self.assertTrue(guard_value('approved == true',{'approved':True}))
        self.assertTrue(guard_value('approved == FALSE',{'approved':False}))
        with self.assertRaises(ValueError):
            guard_value('true_value',{})

    def test_close_or_opposite_is_pending(self):
        aliases={'a':['approve'],'b':['review']}
        for name in ['Reject invoice','Do not approve','Review and approve']:
            self.assertIsNone(suggest(name,aliases,lambda a,b: .97 if b=='approve' else .5)['match'])
        self.assertIsNone(suggest('Inspect',aliases,lambda a,b: .91 if b=='approve' else .90)['match'])

    def test_diagnostic_copy_retains_failure_and_exposes_violation(self):
        folder=root/'cases/P03'
        g=json.loads((folder/'gold.graph.json').read_text())
        g['nodes']=[n for n in g['nodes'] if n['type']!='merge']
        g['edges']=[e for e in g['edges'] if e['source']!='m']
        for edge in g['edges']:
            if edge['target']=='m':edge['target']='a'
            if edge['guard']:edge['guard']='not approved' if edge['guard']=='approved' else 'approved'
        original=copy.deepcopy(g)
        result=evaluate(g,json.loads((folder/'spec.json').read_text()))
        self.assertEqual(g,original)
        self.assertEqual(result['format_status'],'invalid')
        self.assertTrue(repair_evidence(result)['violations'])
        self.assertEqual(result['format_recheck']['evaluation']['format_status'],'valid')
