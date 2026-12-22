"""Unwrap only unambiguous, observed envelopes; preserve strict matching."""
import json
from remote import replay_json
from remote.multimodel_runner import original


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('duplicate keys')
    return dict(pairs)


def normalize(raw, body):
    obj = json.loads(replay_json.payload(raw), object_pairs_hook=unique)
    kind = 'direct'
    if isinstance(obj,dict):
        if set(obj)=={'actions','queries'}:
            if obj['actions'] != body['actions']:
                raise ValueError('changed actions')
            obj,kind = obj['queries'],'actions_queries'
        elif len(obj)==1 and next(iter(obj)) in ('queries','matches','mapping'):
            kind = next(iter(obj))
            obj = obj[kind]
    return obj,kind


def mapping(keys, body, raw):
    obj,kind = normalize(raw,body)
    return original(keys,body,json.dumps(obj,ensure_ascii=False))
