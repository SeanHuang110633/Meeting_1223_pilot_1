"""Adapter for our earlier modified matcher; not the original LADEX B-Match."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from activity import validate


class LazyEmbedding:
    def __init__(self, embedding_class):self.cls=embedding_class;self.instance=None
    def similarity(self,a,b):
        if self.instance is None:self.instance=self.cls()
        return self.instance.similarity(a,b)


def adapt(graph):
    kinds={'start':'startEvent','end':'endEvent','action':'task','decision':'exclusiveGateway','merge':'exclusiveGateway','fork':'parallelGateway','join':'parallelGateway'}
    return SimpleNamespace(nodes={n['id']:{'id':n['id'],'name':n['label'],'type':kinds[n['type']]} for n in graph['nodes']},
        flows=[{'id':'f'+str(i),'source':e['source'],'target':e['target'],'name':'','condition':e.get('guard','')} for i,e in enumerate(graph['edges'])])


def compare(gt,candidate,legacy_root,threshold=0.75):
    issues=validate(gt)+validate(candidate)
    if issues:return {'status':'not_scored','issues':issues}
    sys.path.insert(0,str(legacy_root))
    from bpmn_matcher import Embedder, match_nodes, MODEL_ID, MODEL_REVISION, CODE_REVISION
    from bpmn_evaluator import evaluate
    result=evaluate(adapt(gt),adapt(candidate),match_nodes(adapt(gt),adapt(candidate),LazyEmbedding(Embedder),threshold))
    result['method']='Earlier modified one-to-one node/edge matcher, adapted to pilot control graph; not original LADEX B-Match'
    result['embedding']={'model':MODEL_ID,'revision':MODEL_REVISION,'code_revision':CODE_REVISION,'threshold':threshold}
    result['source_hashes']={name:hashlib.sha256((legacy_root/name).read_bytes()).hexdigest() for name in ['bpmn_matcher.py','bpmn_evaluator.py']}
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('gold',type=Path);p.add_argument('candidate',type=Path)
    p.add_argument('--legacy-root',type=Path,default=Path(__file__).resolve().parent/'legacy_matcher')
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();result=compare(json.loads(a.gold.read_text()),json.loads(a.candidate.read_text()),a.legacy_root)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if not isinstance(v,list)},indent=2))


if __name__=='__main__':main()
