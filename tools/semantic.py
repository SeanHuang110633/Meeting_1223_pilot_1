"""Offline, conservative matching for action labels only."""
import os
import re
from functools import lru_cache
from legacy_matcher.bpmn_matcher import Embedder, MODEL_ID, MODEL_REVISION

MIN_SCORE = 0.85
MIN_GAP = 0.08

@lru_cache(maxsize=1)
def encoder():
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    return Embedder()

@lru_cache(maxsize=1024)
def similarity(a, b):
    return encoder().similarity(a, b)

def suggest(label, aliases, score=similarity):
    ranked = sorted(((max(score(label, v) for v in variants), key)
                     for key, variants in aliases.items() if variants), reverse=True)
    result = dict(label=label, model=MODEL_ID, revision=MODEL_REVISION,
                  scores={k:round(v,5) for v,k in ranked}, match=None,
                  min_score=MIN_SCORE, min_gap=MIN_GAP)
    if re.search(r"\b(not|no|never|without|reject\w*|deny|denied|disapprov\w*|cancel\w*|skip\w*|and|or)\b|[&/]", label, re.I):
        reason = 'polarity_or_compound'
    elif not ranked or ranked[0][0] < MIN_SCORE:
        reason = 'low_similarity'
    elif len(ranked)>1 and ranked[0][0]-ranked[1][0] < MIN_GAP:
        reason = 'ambiguous'
    else:
        reason = 'embedding'
        result['match'] = ranked[0][1]
    result['reason'] = reason
    return result
