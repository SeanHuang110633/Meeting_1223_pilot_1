from compare_repair import *
import unittest
class Check(unittest.TestCase):
    def test_policy(self):
        for L in policy('P07').values():
            self.assertFalse(any(t=='Precedence' and a==['notify','ship'] and s=='case' for t,a,g,s in L))
        for L in policy('P15').values():
            self.assertFalse(any(a==['h'] and g=='true' for t,a,g,s in L))
        self.assertTrue(any(a==['h'] and g=='payment_received' for t,a,g,s in policy('P15')['A']))
    def test_calls(self):
        jobs=read(F/'manifest.json')
        self.assertEqual(Counter(k[-1] for k in jobs),dict(A=17,B=30,D=12))
        self.assertTrue(all(k[:-1]+'B' in jobs for k in jobs if k.endswith('D')))
    def test_inputs(self):
        for k,h in read(F/'manifest.json').items():
            f=F/k/'input.txt'
            self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(),h)
            c,n,a=k.split('/')
            self.assertIn(json.dumps(read(origin(c,n)/'diagram.json')),m.read(f))
            self.assertIn(source_text(c),m.read(f))
    def test_summary(self):
        with (F/'seven_groups.csv').open(encoding='utf-8-sig') as f:d=list(csv.DictReader(f))
        self.assertEqual(len({(x['arm'],x['case'],x['start']) for x in d}),630)
        self.assertEqual(sum(x['call']=='True' for x in d if x['arm'].startswith('G3-')),59)
        for x in d:
            if x['call']=='False':
                self.assertEqual(x['before'],x['after'])
                self.assertEqual(x['changed'],'False')
def source_text(c):return m.read(D/'private_sources'/c/'description.txt')
