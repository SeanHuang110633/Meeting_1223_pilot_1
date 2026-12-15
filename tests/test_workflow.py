"""Check plan-only safety and per-request isolation without invoking Ollama."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import run_pilot
from activity import parse_response


class Workflow(unittest.TestCase):
    def test_plan_makes_no_api_calls(self):
        with patch.object(sys,'argv',['run_pilot.py']),patch.object(run_pilot,'api',side_effect=AssertionError('No API in plan mode')),contextlib.redirect_stdout(io.StringIO()) as output:
            run_pilot.main()
        result=json.loads(output.getvalue())
        self.assertEqual(result['starting_graphs'],18)
        self.assertEqual(result['generation_calls'],9)

    def test_execute_requires_review_flag(self):
        with patch.object(sys,'argv',['run_pilot.py','--execute']),patch.object(run_pilot,'api',side_effect=AssertionError('No API before approval')),contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):run_pilot.main()

    def test_request_is_fresh_and_truncation_is_kept(self):
        response={'done':True,'done_reason':'length','message':{'content':'{"nodes":['}}
        with tempfile.TemporaryDirectory() as tmp,patch.object(run_pilot,'api',return_value=response) as call:
            graph,error=run_pilot.generate('gemma3:4b','test prompt',1,Path(tmp))
            self.assertIsNone(graph)
            self.assertIn('truncated_or_incomplete_output',error['format_errors'])
            body=call.call_args[0][1]
            self.assertEqual(body['messages'],[{'role':'user','content':'test prompt'}])
            self.assertNotIn('context',body)
            self.assertTrue((Path(tmp)/'response.json').exists())

    def test_neutral_ids_hide_probe_names(self):
        graph=json.loads((ROOT/'cases/P02/equivalent.graph.json').read_text())
        self.assertNotIn('neutral_merge',json.dumps(run_pilot.neutral_ids(graph)))

    def test_extra_prose_is_not_silently_extracted(self):
        with self.assertRaises(ValueError):parse_response('Here is the answer: {"nodes":[],"edges":[]}')


if __name__=='__main__':unittest.main()
