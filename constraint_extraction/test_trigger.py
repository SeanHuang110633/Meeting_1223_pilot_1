import unittest
from run_trigger import *
class TriggerTest(unittest.TestCase):
    def test_rules(self):
        for t,a,good,bad in [('End','a','ba','ab'),('Init','a','ab','ba'),('Response','ab','abab','aba'),('Synchronization','abc','bac','acb'),('PerCycle','abc','abcabc','abcab'),('Precedence','ab','ab','ba')]:
            self.assertTrue(test(t,list(a),list(good),{}))
            self.assertFalse(test(t,list(a),list(bad),{}))
    def test_abort(self):
        _,s,z=replay('P06','gold')
        r=next(x for x in rules('P06')['B'] if x[0]=='Response')
        self.assertEqual(examine(r,s['abort'],z[1])[0],'violated')
        self.assertEqual(examine(r,s['retry_ok'],z[2])[0],'supported')
    def test_input(self):
        self.assertEqual([sum(len(rules(c)[a]) for c in m.cases) for a in 'ABC'],[120,123,88])
        self.assertEqual(rules('P08')['C'],[])
        self.assertEqual(replay('P04','gold')[1]['invite_true']['complete_paths'],[['cv','schedule','conduct']])
    def test_parallel(self):
        for n,expected in [('gold','supported'),('defect','violated')]:
            _,s,z=replay('P14',n)
            self.assertEqual(examine(rules('P14')['A'][0],s['both'],z[0])[0],expected)
