"""Download fixed source versions only into ignored, local private_sources/."""
import hashlib
import json
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'source_manifest.json').read_text())
ids={27:'P01',1049:'P02',636:'P03',551:'backup_551',341:'backup_341'}
for case in manifest['cases']:
    target=ROOT/'private_sources'/ids[case['id']];target.mkdir(parents=True,exist_ok=True)
    for entry in case['files']:
        name='description.txt' if 'Process_Description/' in entry['path'] else 'reference.csv.txt'
        path=target/name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256']:continue
        with urllib.request.urlopen(entry['url'],timeout=60) as r:data=r.read()
        if hashlib.sha256(data).hexdigest()!=entry['sha256']:raise SystemExit('Source hash mismatch: '+entry['path'])
        path.write_bytes(data)
    print('Available locally:',ids[case['id']])
