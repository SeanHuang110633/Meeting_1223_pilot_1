"""Verify before/after denominators on a tiny authored worksheet."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class HumanMetrics(unittest.TestCase):
    def test_repairs_and_damage_are_counted_against_baseline(self):
        with tempfile.TemporaryDirectory() as temporary:
            batch=Path(temporary);(batch/'human_review').mkdir()
            key={};rows=[]
            for blind,arm,statuses in [('D1','G1_keep',['violated','met']),('D2','G2_generic',['met','violated']),('D3','G3_evidence',['met','met'])]:
                key[blind]={'case':'P01','start':'natural_1','arm':arm}
                for i,status in enumerate(statuses):rows.append({'diagram':blind,'requirement':'R'+str(i),'status':status})
            (batch/'blind_key.json').write_text(json.dumps(key))
            with (batch/'human_review/worksheet.csv').open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=['diagram','requirement','status']);writer.writeheader();writer.writerows(rows)
            subprocess.run([sys.executable,str(ROOT/'tools/summarize_human.py'),str(batch)],check=True,capture_output=True)
            results={r['arm']:r for r in json.loads((batch/'human_summary.json').read_text())['results']}
            self.assertEqual(results['G2_generic']['fix_rate'],1)
            self.assertEqual(results['G2_generic']['damage_rate'],1)
            self.assertEqual(results['G3_evidence']['damage_rate'],0)
            self.assertEqual(results['G3_evidence']['original_met'],1)
            self.assertEqual(results['G3_evidence']['original_violated'],1)


if __name__=='__main__':unittest.main()
