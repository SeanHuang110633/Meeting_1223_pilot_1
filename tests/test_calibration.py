from pathlib import Path
import sys,json,unittest,tempfile,shutil,contextlib,io
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'calibration'))
import calibrate as c

class Calibration(unittest.TestCase):
    def test_manual_and_false_match(self):
        ranks=[(.94,'A0'),(.66,'A1')]
        rows=[(k,ranks,False) for k in ('A0','A1','none','review')]
        rows.append(('A0',ranks,True))
        result=c.metrics(rows,.85,.08)
        self.assertEqual((result['precision'],result['recall'],result['coverage']),(.25,1/3,.8))
        self.assertIsNone(c.metrics(rows,.85,.30)['precision'])

    def test_synthetic_split_and_freeze(self):
        with tempfile.TemporaryDirectory() as temp,contextlib.redirect_stdout(io.StringIO()):
            folder=Path(temp)/'calibration'
            folder.mkdir()
            for name in ['calibrate.py','queries.txt']:
                shutil.copy(root/'calibration'/name,folder/name)
            (folder.parent/'tools').symlink_to(root/'tools')
            ids=list('abcdefghij')
            cases={k:dict(actions=['a','b'],queries=['label'+str(i) for i in range(12)]) for k in ids}
            (folder/'data.json').write_text(json.dumps(dict(cases=cases,dev=ids[:7],test=ids[7:])))
            with patch.object(c,'base',folder),patch('semantic.encoder') as encoder:
                encoder.return_value.similarity.return_value=.5
                c.main('cache')
                scores=json.loads((folder/'scores.json').read_text())
                data=json.loads((folder/'data.json').read_text())
                self.assertFalse(set(data['dev']) & set(data['test']))
                labels={}
                for k in scores['items']:
                    scores['items'][k]=[[[.90,'A0'],[.70,'A1']],False]
                    labels[k]={'label':'A0' if k.split('-')[0] in data['dev'] else 'none'}
                (folder/'scores.json').write_text(json.dumps(scores))
                c.write('labels.json',dict(key=scores['key'],labels=labels))
                c.main('tune')
                result=json.loads((folder/'selection.json').read_text())
                self.assertEqual(len(result['grid']),341)
                self.assertEqual(result['chosen']['correct'],84)
                c.main('test')
                self.assertEqual(json.loads((folder/'heldout.json').read_text())['wrong'],36)
                (folder/'labels.json').write_text((folder/'labels.json').read_text()+' ')
                with self.assertRaises(SystemExit):c.main('test')
