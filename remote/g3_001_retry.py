"""One authorized retry for the missing G3-001 Qwen3 P07 natural_3 repair."""
import sys
from remote.g3_001 import OUT, MODELS, p, prepare, require, digest


def main():
    require(sys.flags.utf8_mode, 'UTF-8 required')
    selected = [(r, engine, job, text) for r, engine, job, text, _ in prepare()
                if (r['model'], r['case'], r['start']) == ('qwen3', 'P07', 'natural_3')]
    require(len(selected) == 1, 'target not unique')
    _, engine, job, text = selected[0]
    folder = OUT/'qwen3/P07/natural_3/repair'
    retry = folder/'retry_1'
    request = p.read(folder/'request.json')
    require(request == dict(model=engine['model'], stream=False, think=False,
                           options=dict(p.OPTIONS, seed=int(job[:7], 16)),
                           messages=[dict(role='user', content=text)]), 'request changed')
    require(p.read(folder/'attempt.json') == dict(job=job, input_sha256=digest(text)), 'first attempt changed')
    require(not (folder/'response.json').exists(), 'original response exists')
    require(not retry.exists(), 'retry already attempted')
    local = {m['name']: m for m in p.api('tags')['models']}
    require(engine['digest'] == MODELS[engine['model']] == local[engine['model']]['digest'], 'model changed')
    p.dump(retry/'attempt.json', dict(job=job, input_sha256=digest(text),
                                     request_sha256=p.sha(folder/'request.json')))
    response = p.api('chat', request)
    p.dump(retry/'response.json', response)
    require(response.get('done') and response.get('model') == engine['model'], 'incomplete retry response')
    p.dump(folder/'response.json', response)
    print('retry response saved', p.sha(retry/'response.json'), flush=True)


if __name__ == '__main__':
    main()
