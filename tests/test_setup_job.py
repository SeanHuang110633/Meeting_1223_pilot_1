"""Check persistent setup status transitions without downloading or calling a model."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import complete_setup


class SetupJob(unittest.TestCase):
    def test_complete_requires_successful_pull_and_json_smoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'setup_check';out.mkdir()
            def smoke(*args,**kwargs):
                (out/'summary.json').write_text(json.dumps({'json_check_passed':True}))
            stream=io.BytesIO(b'{"status":"pulling","completed":1,"total":2}\n{"status":"success"}\n')
            with patch.object(complete_setup,'OUT',out),patch.object(complete_setup,'ROOT',Path(tmp)),patch.object(complete_setup.urllib.request,'urlopen',return_value=stream),patch.object(complete_setup.subprocess,'run',side_effect=smoke):
                complete_setup.main()
            self.assertEqual(json.loads((out/'download_state.json').read_text())['phase'],'complete')

    def test_failed_download_never_runs_smoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'setup_check'
            with patch.object(complete_setup,'OUT',out),patch.object(complete_setup.urllib.request,'urlopen',side_effect=OSError('connection lost')),patch.object(complete_setup.time,'sleep'),patch.object(complete_setup.subprocess,'run') as smoke:
                with self.assertRaises(OSError):complete_setup.main()
                smoke.assert_not_called()
            self.assertEqual(json.loads((out/'download_state.json').read_text())['phase'],'failed')


if __name__=='__main__':unittest.main()
