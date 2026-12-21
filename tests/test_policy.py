import unittest
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'tools'))
from activity import evaluate

def load(cid):
    folder = root/'cases'/cid
    spec = json.loads((folder/'spec.json').read_text())
    spec['policy'] = json.loads((root/'tools/replay_policy.json').read_text())[cid]
    return json.loads((folder/'gold.graph.json').read_text()), spec

class PolicyTests(unittest.TestCase):
    def test_local(self):
        graph, spec = load('P01')
        graph['nodes'][1]['label'] = 'Unknown'
        rows = evaluate(graph,spec)['requirements']
        self.assertEqual(rows[0]['status'],'pending')
        self.assertEqual(rows[2]['status'],'supported_on_tested_paths')

    def test_order_is_explicit(self):
        graph, spec = load('P01')
        graph['nodes'][1]['label'] = 'Combined'
        for order, expected in [(['formal','accuracy'],'supported_on_tested_paths'),
                                (['accuracy','formal'],'violated')]:
            spec['policy']['ordered_actions']['Combined'] = order
            self.assertEqual(evaluate(graph,spec)['requirements'][3]['status'],expected)

    def test_decision_requires_context(self):
        graph, spec = load('P03')
        graph['nodes'] = [n for n in graph['nodes'] if n['id']!='c']
        graph['edges'] = [e for e in graph['edges'] if e['source']!='c']
        for edge in graph['edges']:
            if edge['target']=='c': edge['target']='d'
        decision = next(n for n in graph['nodes'] if n['id']=='d')
        for label, expected in [('Request approved?', 'supported_on_tested_paths'),('Other?', 'violated')]:
            decision['label'] = label
            self.assertEqual(evaluate(graph,spec)['requirements'][2]['status'],expected)

    def test_repeated_guard_and_exhaustion(self):
        graph, spec = load('P03')
        graph['nodes'].append(dict(id='d2',type='decision',label='Again?'))
        for e in graph['edges']:
            if e['target']=='p': e['target']='d2'
        graph['edges'].extend([dict(source='d2',target='m',guard='not approved'),
                               dict(source='d2',target='p',guard='approved')])
        sim = evaluate(graph,spec)['simulations']['one_rejection']
        self.assertEqual(sim['repeated_decisions'],['d2'])
        self.assertEqual(sim['complete_paths'][0].count('enter'),2)
        spec['scenarios'][1]['sequences']['approved']=[False]
        self.assertTrue(evaluate(graph,spec)['simulations']['one_rejection']['unknown'])

    def test_defect_survives(self):
        for cid in ['P01','P02','P03']:
            graph, spec = load(cid)
            defect = json.loads((root/'cases'/cid/'defect.graph.json').read_text())
            self.assertTrue(any(r['status']=='violated' for r in evaluate(defect,spec)['requirements']))
            self.assertTrue(all(r['status']=='supported_on_tested_paths' for r in evaluate(graph,spec)['requirements']))

class DecisionRule(unittest.TestCase):
    def setUp(self):
        self.g,self.spec=load('P03')
        self.spec['policy']['stable_across']={'approved':['pay']}
        self.g['nodes'].append(dict(id='again',type='decision',label='Again?'))
        for e in self.g['edges']:
            if e['target']=='e':e['target']='again'
        self.g['edges'].extend([dict(source='again',target='m',guard='not approved'),
                                dict(source='again',target='e',guard='approved')])

    def test_same_result(self):
        from activity import repair_evidence
        v=evaluate(self.g,self.spec)
        self.assertEqual(v['decision_violations'][0]['witness']['path'],['d','p','again'])
        self.assertIn(v['decision_violations'][0],repair_evidence(v)['violations'])

    def test_possible_update(self):
        self.spec['policy']['stable_across']['approved']=[]
        self.assertEqual(evaluate(self.g,self.spec)['decision_violations'],[])

    def test_different_approver(self):
        for e in self.g['edges']:
            if e['source']=='again':e['guard']=e['guard'].replace('approved','director')
        for s in self.spec['scenarios']:s['values']['director']=True
        self.assertEqual(evaluate(self.g,self.spec)['decision_violations'],[])

    def test_next_cycle(self):
        self.assertEqual(evaluate(load('P03')[0],self.spec)['decision_violations'],[])
