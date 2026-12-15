"""Deterministic tool checks only: no model invocation, no formal pilot scores."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from activity import evaluate, validate, guard_value, explore


def load(cid,name):return json.loads((ROOT/'cases'/cid/name).read_text())


class Checks(unittest.TestCase):
    def test_gold_and_neutral_merge_are_supported(self):
        for cid in ['P01','P02','P03']:
            for variant in ['gold','equivalent']:
                result=evaluate(load(cid,variant+'.graph.json'),load(cid,'spec.json'))
                self.assertEqual(result['format_status'],'valid',(cid,variant,result))
                self.assertTrue(all(r['status']=='supported_on_tested_paths' for r in result['requirements']),(cid,variant,result))

    def test_known_defects_have_behavior_witnesses(self):
        for cid in ['P01','P02','P03']:
            result=evaluate(load(cid,'defect.graph.json'),load(cid,'spec.json'))
            self.assertEqual(result['format_status'],'valid',cid)
            self.assertTrue(any(r['status']=='violated' and r['witness'] is not None for r in result['requirements']),cid)

    def test_parallel_cannot_be_replaced_by_serial(self):
        g=load('P02','gold.graph.json');g['nodes']=[n for n in g['nodes'] if n['type'] not in ['fork','join']]
        g['edges']=[{'source':a,'target':b,'guard':''} for a,b in [('s','a'),('a','i'),('i','p'),('p','h'),('h','e')]]
        result=evaluate(g,load('P02','spec.json'))
        self.assertTrue(any(r['status']=='violated' and 'missing_enabled_pair' in (r['witness'] or {}) for r in result['requirements']))

    def test_unknown_label_is_pending(self):
        g=load('P01','gold.graph.json');g['nodes'][1]['label']='Unrecognized paraphrase'
        result=evaluate(g,load('P01','spec.json'))
        self.assertTrue(all(r['status']=='pending' for r in result['requirements']))

    def test_invalid_reference_is_rejected(self):
        g=load('P01','gold.graph.json');g['edges'][0]['target']='missing'
        self.assertTrue(validate(g))

    def test_exhausted_loop_scenario_is_pending(self):
        spec=load('P03','spec.json');spec['scenarios']=[{'id':'rejected','values':{},'sequences':{'approved':[False]}}]
        spec['rules']=[{'id':'test','kind':'occurs','scenario':'rejected','a':'pay'}]
        result=evaluate(load('P03','gold.graph.json'),spec)
        self.assertEqual(result['requirements'][0]['status'],'pending')

    def test_exploration_limit_is_visible(self):
        spec=load('P02','spec.json')
        result=explore(load('P02','gold.graph.json'),spec['scenarios'][0],spec['aliases'],max_states=1)
        self.assertIn('state_limit',result['unknown'])

    def test_guard_parser_does_not_execute_code(self):
        with self.assertRaises(ValueError):guard_value('__import__("os").system("true")',{})
        self.assertTrue(guard_value('amount > 5000',{'amount':5001}))
        self.assertFalse(guard_value('amount > 5000',{'amount':5000}))


if __name__=='__main__':unittest.main()
