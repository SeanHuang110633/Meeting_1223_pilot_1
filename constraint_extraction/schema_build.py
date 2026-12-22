import json
from pathlib import Path
def obj(**fields):
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
def arr(item,minimum=0):
    return dict(type='array',items=item,minItems=minimum)
s=dict(type='string',minLength=1)
identifier=dict(s,pattern='^[A-Za-z][A-Za-z0-9_]*$')
e=arr(s,1)
arity={'AtLeastOne':1,'AtMostOne':1,'Absence':1,'Init':1,'End':1,'ExactCount':1,
       'Precedence':2,'Response':2,'NotCoExistence':2,'ConcurrentEnable':2,'Synchronization':3,'PerCycle':0}
variants=[]
for name,size in arity.items():
    args=arr(identifier,size or 2)
    if size:args['maxItems']=size
    fields=dict(id=identifier,template=dict(const=name),args=args,condition=s,scope=dict(s,pattern='^(case|cycle:[A-Za-z][A-Za-z0-9_]*)$'),evidence=e)
    if name=='ExactCount':fields['n']=dict(type='integer',minimum=1)
    variants.append(obj(**fields))
schema=obj(activities=arr(obj(id=identifier,label=s)),constraints=arr(dict(oneOf=variants)),
           exceptions=arr(obj(reason=s,status=dict(enum=['AMBIGUOUS','UNSUPPORTED']),evidence=e)))
schema['$schema']='https://json-schema.org/draft/2020-12/schema'
if __name__=='__main__':
    Path(__file__).with_name('constraint_schema.json').write_text(json.dumps(schema,indent=2)+'\n')
