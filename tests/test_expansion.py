import csv,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'validation_v1'))
import experiment as ex

class Expansion(unittest.TestCase):
    def test_whole_offline_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            for step in range(8):
                q=ex.run(path)
                todo=[j for j in q.jobs if not j['complete']]
                if not todo:break
                if step==0:
                    self.assertEqual(len(todo),15)
                    self.assertEqual({j['stage'] for j in todo},{'generation'})
                for job in todo:
                    loc=job['source'].split('/')
                    cid,start=loc[:2]
                    file=path/'exchange'/job['job']
                    text=file.read_text()
                    sample=ex.read(ex.D/'cases'/cid/'gold.graph.json')
                    if job['stage']=='generation':
                        self.assertNotIn('REVIEWED CRITERIA',text)
                        self.assertNotIn('P0',text)
                        self.assertNotIn('"aliases"',text)
                        self.assertNotIn('ground truth',text.lower())
                        if start=='natural_2':sample=ex.read(ex.D/'cases'/cid/'defect.graph.json')
                        if start=='natural_3' and cid=='P04':sample['nodes'][1]['label']='Inspect resume'
                        answer=sample
                    elif job['stage']=='match':
                        answer={'Q0':'A0'}
                    elif job['stage']=='critique':
                        self.assertNotIn('witness',text)
                        answer=dict(issues=[dict(claim='example',node_ids=[])] if start=='defect' else [])
                    else:
                        if loc[2]=='G3':self.assertIn('witness',text)
                        answer=dict(issues=[],diagram=sample)
                    file.with_suffix('.out').write_text(json.dumps(answer))
            self.assertFalse(todo)
            self.assertEqual(len(list(path.glob('P*/*/G*/evaluation.json'))),120)
            self.assertEqual(len(ex.read(path/'blind_key.json')),120)
            self.assertEqual(sum(j['stage']=='critique' for j in q.jobs),30)
            self.assertEqual(sum(j['stage']=='repair' for j in q.jobs),45)
            f=path/'human_review/template.csv'
            rows=list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines()))
            self.assertEqual(len(rows),456)
            for r in rows:
                rel=ex.read(path/'blind_key.json')[r['diagram']]
                r['status']='violated' if rel.endswith('defect/G1') or rel.endswith('gold/G2') else 'met'
            ex.csvfile(path/'human_review/worksheet.csv',rows)
            ex.report(path,True)
            scores=list(csv.DictReader((path/'human_summary.csv').read_text(encoding='utf-8-sig').splitlines()))
            self.assertEqual(len(scores),80)
            self.assertEqual({r['repair_rate'] for r in scores if r['origin']=='defect' and r['arm']=='G3'},{'1.0'})
            self.assertEqual({r['regression_rate'] for r in scores if r['origin']=='gold' and r['arm']=='G2'},{'1.0'})
            self.assertEqual({r['unnecessary_rate'] for r in scores if r['origin']=='gold' and r['arm']=='G2'},{'1.0'})
            ex.run(path)
            (path/'human_review/worksheet.csv').write_text('status\n')
            with self.assertRaises(ValueError):ex.report(path,True)

    def test_invalid_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            q=ex.run(path)
            for j in q.jobs:
                (path/'exchange'/(j['job']+'.out')).write_text('not json')
            q=ex.run(path)
            for j in q.jobs:
                if j['complete']:continue
                (path/'exchange'/(j['job']+'.out')).write_text('bad reply')
            ex.run(path)
            self.assertTrue((path/'P04/gold/G4/critique/error.json').exists())
            self.assertTrue(ex.read(path/'P04/natural_1/G3/decision.json')['trigger'])
            self.assertEqual(ex.read(path/'P04/natural_1/G1/evaluation.json')['format_status'],'invalid')
            (path/'exchange'/(q.jobs[0]['job']+'.out')).write_text('changed')
            with self.assertRaises(ValueError):ex.run(path)
