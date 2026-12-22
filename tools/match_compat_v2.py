"""Unwrap only unambiguous, observed envelopes; preserve strict matching."""
import json

from luna_match import mapping as original
"""Transport wrapper only. Preserve the existing stage validators."""
import json
import re

FENCE = re.compile(r'```(?:json)?[ \t]*\r?\n(.*?)\r?\n[ \t]*```', re.I | re.S)


def payload(text):
    text = text.strip().removeprefix('\ufeff').strip()
    match = FENCE.fullmatch(text)
    return match[1] if match else text





def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('duplicate keys')
    return dict(pairs)


def normalize(raw, body):
    obj = json.loads(payload(raw), object_pairs_hook=unique)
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
