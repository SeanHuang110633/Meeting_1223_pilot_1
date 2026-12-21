"""Resume only approved G3 work, using the archived Gemma requests as inputs."""
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import patch

from remote import pilot as p, replay, replay_json

ROOT = Path('runs/remote_gemma4_12b_v1_rerun')
MANIFEST = Path('results/remote_gemma4_12b_v1_replay/rerun_manifest.csv')
EXPECTED_DIGEST = '6114515d63c17436a7c0417d82820ac65ad643e2806c5a3c89cb62846436ed0b'
TARGETS = {(r['case_id'], r['start_id']): r for r in replay.rows(MANIFEST)
           if r['new_state'] == 'NEEDS_RERUN'}


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


class Queue(p.Queue):
    def ask(self, folder, stage, text):
        rel = folder.relative_to(self.path)
        source = (rel / stage).as_posix()
        job = hashlib.sha256(source.encode()).hexdigest()[:16]
        target = TARGETS.get(tuple(rel.parts[:2]))
        new_allowed = (target is not None and len(rel.parts) == 3 and rel.parts[2] == 'G3'
                       and stage in ('repair', 'match'))
        original = replay.OLD / rel
        prior = original / stage / 'request.json'
        same = prior.exists() and p.read(prior)['prompt'] == text
        if stage == 'match' and same:
            same = p.read(folder / 'diagram.json') == p.read(original / 'diagram.json')
        if stage == 'repair' and same:
            same = (p.read(folder.parent / 'G1/diagram.json')
                    == p.read(original.parent / 'G1/diagram.json')
                    and p.read(folder / 'decision.json') == p.read(original / 'decision.json'))
        if same:
            p.save(self.path / 'exchange' / (job + '.out'),
                   (original / stage / 'raw.txt').read_text())
        elif not new_allowed:
            require(False, f'unapproved or changed request: {source}')
        if new_allowed and stage == 'repair':
            frozen = replay.OUT / 'fixed' / 'exchange' / job
            require(job == target['job'] and frozen.read_text() == text
                    and p.sha(frozen) == target['new_input_sha256'],
                    f'manifest mismatch: {source}')
        return super().ask(folder, stage, text)


def run():
    require(sys.flags.utf8_mode, 'use -X utf8')
    require(len(TARGETS) == 8, 'manifest')
    require(replay.snapshot() == p.read(replay.OUT / 'before.json'), 'v1 changed')
    model = next(m for m in p.api('tags')['models'] if m['name'] == p.MODEL)
    require(model['digest'] == EXPECTED_DIGEST, 'model digest')
    require(p.api('version')['version'] == '0.40.25', 'Ollama version')
    ROOT.mkdir(exist_ok=True)
    p.dump(ROOT / 'model.json', dict(model=p.MODEL, digest=EXPECTED_DIGEST,
                                   options=p.OPTIONS, think=False, base='1af7f9f'))
    original_mapping = p.mapping
    def mapping(keys, body, raw):
        return original_mapping(keys, body, replay_json.payload(raw))
    with patch.multiple(p, Queue=Queue, mapping=mapping,
                        parse_response=replay_json.parse):
        while True:
            jobs = p.run(ROOT).jobs
            missing = [j for j in jobs if not j['complete']]
            print(f'completed={len(jobs)-len(missing)} missing={len(missing)}', flush=True)
            if not missing:
                break
            for item in missing:
                parts = Path(item['source']).parts
                require((parts[0],parts[1]) in TARGETS and parts[2] == 'G3'
                        and item['stage'] in ('repair','match'), item['source'])
                source = ROOT / 'exchange' / item['job']
                require(p.sha(source) == item['input_sha256'], item['job'])
                record = source.with_suffix('.json')
                if not record.exists():
                    seed = int(item['job'][:7], 16)
                    result = p.api('chat', dict(model=p.MODEL, stream=False,
                        think=False, options=dict(p.OPTIONS, seed=seed),
                        messages=[dict(role='user', content=source.read_text())]))
                    require(result.get('done') and result.get('model') == p.MODEL
                            and result['message']['content'].strip(), item['job'])
                    temporary = record.with_suffix('.tmp')
                    temporary.write_text(json.dumps(result, ensure_ascii=False))
                    temporary.replace(record)
                result = p.read(record)
                temporary = source.with_suffix('.part')
                temporary.write_text(result['message']['content'])
                temporary.replace(source.with_suffix('.out'))
                print(item['source'], item['job'], result.get('done_reason'), flush=True)
    require(replay.snapshot() == p.read(replay.OUT / 'before.json'), 'v1 changed')
    require(len(list(ROOT.glob('P*/*/G*/evaluation.json'))) == 192, 'incomplete')
    return jobs


if __name__ == '__main__':
    run()
