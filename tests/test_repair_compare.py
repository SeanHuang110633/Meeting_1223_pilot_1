import json,sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import repair_compare as rc

class Replay(unittest.TestCase):
    def test_stages(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            case=base/'P01'
            case.mkdir()
            graph=rc.read(root/'cases/P01/gold.graph.json')
            for n in ('keep','semantic','structural'):
                g=json.loads(json.dumps(graph))
                if n=='structural':g['nodes'][1]['type']='fork'
                rc.dump(base/'source/P01'/n/'G1_keep/diagram.json',g)
            rc.dump(base/'match/comparison.json',dict(matches={'P01':{}}))
            rc.save(base/'private_sources/P01/description.txt','Sample')
            rc.dump(base/'cases/P01/spec.json',rc.read(root/'cases/P01/spec.json'))
            rc.dump(base/'tools/replay_policy.json',{'P01':{}})
            for name in ('critique','repair','format'):
                rc.save(base/'prompts'/(name+'.txt'),(root/'prompts'/(name+'.txt')).read_text())
            with patch.multiple(rc,root=base,source=base/'source',out=base/'match',batch=base/'b',exchange=base/'jobs'):
                for i in range(3):
                    issues=[dict(claim='example',node_ids=['s'])] if i==1 else []
                    rc.dump(base/'jobs'/f'{101+i}.out',dict(issues=issues))
                    if i:rc.dump(base/'jobs'/f'{201+i}.out',dict(issues=[],diagram=graph))
                rc.run()
                self.assertFalse((base/'jobs/201').exists())
                self.assertIn('example',(base/'jobs/202').read_text())
                self.assertIn('degree:',(base/'jobs/203').read_text())
                self.assertEqual(rc.read(base/'b/P01/keep/G4/diagram.json'),graph)
                self.assertNotIn('witness',(base/'jobs/102').read_text())

    def test_invalid_reference(self):
        with self.assertRaises(ValueError):
            rc.check_issues({'issues':[dict(claim='test',node_ids=['invalid'])]},{'nodes':[]})
