"""Publish a portable snapshot without changing local evidence."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
runs = root/'runs'
archive = root/'results'
sources = {p.parent.name:p.read_bytes() for p in (root/'private_sources').glob('*/description.txt')}
assert set(sources) == {'P01','P02','P03'}
manifest = {}
for p in sorted(runs.rglob('*')):
    if not p.is_file() or p.name in {'blind_key.json','.DS_Store'} or p.suffix == '.dot':
        continue
    rel = p.relative_to(runs)
    if rel.parts[0] not in {'pilot_20261217','pilot_20261217_luna','recheck_1219.json'}:
        continue
    original = data = p.read_bytes()
    for cid, source in sources.items():
        data = data.replace(source, ('{{SOURCE_'+cid+'}}').encode())
    if p.name == 'request.json':
        assert b'{{SOURCE_' in data, rel
    home = str(Path.home()).encode()
    data = data.replace(home, b'{{LOCAL_HOME}}')
    restored = data.replace(b'{{LOCAL_HOME}}', home)
    for cid,source in sources.items():
        restored = restored.replace(('{{SOURCE_'+cid+'}}').encode(),source)
    assert restored == original, rel
    dest = archive/rel
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
    manifest[str(rel)] = hashlib.sha256(original).hexdigest()
(archive/'original_sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(len(manifest),'verified files')
