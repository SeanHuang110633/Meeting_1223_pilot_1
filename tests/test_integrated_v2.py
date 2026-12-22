import sys, json, unittest, copy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from integrated_validator import review_graph
from match_compat_v2 import mapping

class Replay(unittest.TestCase):
    def setUp(self):
        self.spec=json.loads((root/'validation_v1/cases/P04/spec.json').read_text())
        self.spec['policy']={}
        data=root/'results/remote_qwen3_14b_v1/review/P04/natural_1/G1/diagram.json'
        if not data.exists():data=root/'runs/multimodel_c2ffac7'/data.relative_to(root/'results')
        self.g=json.loads(data.read_text())
    def test_envelopes(self):
        answers={'Q0':'A1','Q1':'A1','Q2':'none'}
        for obj in [answers,*[{k:answers} for k in ('queries','matches','mapping')],
                    {'actions':{'A0':'Review CV','A1':'Arrange and conduct interview'},'queries':answers}]:
            self.assertEqual(review_graph(self.g,self.spec,raw='```json\n'+json.dumps(obj)+'\n```')['state'],'pass')
    def test_bad(self):
        for raw in ['{"Q0":"A1","Q0":"A0"}','{"0":"A0"}','{"Q0":"A3"}','{"actions":{},"queries":{"Q0":"A0"}}']:
            with self.assertRaises(ValueError):
                mapping(['cv'],{'queries':{'Q0':'Review CV'},'actions':{'A0':'Review CV'}},raw)
    def test_reverse(self):
        a,b=self.g['nodes'][4:6]
        a['label'],b['label']=b['label'],a['label']
        self.assertNotEqual(review_graph(self.g,self.spec)['state'],'pass')
    def test_missing(self):
        self.g['nodes'][5]['label']='Invite Candidate'
        self.assertNotEqual(review_graph(self.g,self.spec)['state'],'pass')
    def test_double(self):
        self.g['nodes'].extend([dict(n,id=n['id']+'b') for n in self.g['nodes'][4:6]])
        self.g['edges'][-1]['target']='n05b'
        self.g['edges'].extend([dict(source='n05b',target='n06b'),dict(source='n06b',target='n07')])
        self.assertEqual(review_graph(self.g,self.spec)['state'],'failed')
if __name__=='__main__':unittest.main()
