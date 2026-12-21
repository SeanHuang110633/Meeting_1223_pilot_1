import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from remote import multimodel_runner as m


class Offline(unittest.TestCase):
    def test_resume(self):
        with TemporaryDirectory() as tmp, patch.object(m.p,'api') as api:
            for model in m.MODELS:
                base = Path(tmp)/m.root(model)
                api.return_value = dict(done=True,model=model,message=dict(content='bad',thinking='private'))
                for _ in range(2):
                    raw=m.call(base,'abcdef01','test',dict(model=model,think=False))
                    self.assertEqual(raw,'bad')
                    self.assertIsNone(m.p.parse(raw))
                with self.assertRaises(ValueError):
                    m.call(base,'abcdef01','changed',dict(model=model,think=False))
            self.assertEqual(api.call_count,3)

    def test_mapping(self):
        body=dict(actions={'A0':'Ring'},queries={'Q0':'Bell'})
        self.assertEqual(m.mapping(['a'],body,'```json\n{"Q0":"A0"}\n```')['Bell']['match'],'a')

    def test_batch(self):
        with patch.multiple(m.p,MODEL='qwen3:14b',parse_response=m.replay_json.parse,mapping=m.mapping):
            m.p.offline()
