"""Author review drafts and controlled probes; retain upstream originals separately."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from activity import render

ROOT = Path(__file__).resolve().parents[1]


def graph(nodes, edges):
    return {"nodes":[{"id":i,"type":t,"label":l} for i,t,l in nodes],
            "edges":[dict(source=e[0],target=e[1],guard=e[2] if len(e)>2 else "") for e in edges]}


def make(no_render=False):
    if any(json.loads(p.read_text()).get('review_status') == 'approved_by_user'
           for p in (ROOT/'cases').glob('P*/spec.json')):
        raise SystemExit('Gold has been approved; prepare_cases.py would overwrite approved cases.')
    cases = [
        ("P01",27,"Conditional invoice approval",
         [("s","start",""),("a","action","Check invoice formally"),("b","action","Check invoice accuracy"),
          ("d","decision","Invoice amount?"),("c","action","Approve invoice"),("m","merge",""),
          ("p","action","Trigger payment"),("e","end","")],
         [("s","a"),("a","b"),("b","d"),("d","c","amount > 5000"),("d","m","amount <= 5000"),("c","m"),("m","p"),("p","e")],
         {"formal":["Check invoice formally","Formally review purchase invoice"],
          "accuracy":["Check invoice accuracy","Check purchase invoice accuracy"],
          "approve":["Approve invoice","Approve purchase invoice"],"pay":["Trigger payment","Pay invoice"]},
         [{"id":"low","values":{"amount":100}},{"id":"boundary","values":{"amount":5000}},{"id":"high","values":{"amount":5001}}],
         "amount: numeric invoice amount in USD"),
        ("P02",1049,"Parallel shipment and collection",
         [("s","start",""),("a","action","Receive order"),("f","fork",""),("i","action","Send invoice"),
          ("p","action","Receive payment"),("h","action","Ship products"),("j","join",""),("e","end","")],
         [("s","a"),("a","f"),("f","i"),("f","h"),("i","p"),("p","j"),("h","j"),("j","e")],
         {"order":["Receive order"],"invoice":["Send invoice","Issue invoice"],"payment":["Receive payment","Collect payment"],"ship":["Ship products","Ship goods"]},
         [{"id":"normal","values":{}}],"No input condition variables"),
        ("P03",636,"Expense rework loop",
         [("s","start",""),("m","merge",""),("a","action","Enter expenses"),("b","action","Generate spreadsheet"),
          ("c","action","Review request"),("d","decision","Approved?"),("p","action","Payout expenses"),("e","end","")],
         [("s","m"),("m","a"),("a","b"),("b","c"),("c","d"),("d","m","not approved"),("d","p","approved"),("p","e")],
         {"enter":["Enter expenses","Input expenses"],"sheet":["Generate spreadsheet","Create spreadsheet"],
          "review":["Review request","Approve or disapprove request"],"pay":["Payout expenses","Pay expenses"]},
         [{"id":"first_approval","values":{},"sequences":{"approved":[True]}},
          {"id":"one_rejection","values":{},"sequences":{"approved":[False,True]}},
          {"id":"two_rejections","values":{},"sequences":{"approved":[False,False,True]}}],
         "approved: boolean result of the current request review; may change after rework"),
    ]
    for cid,source_id,title,nodes,edges,aliases,scenarios,variables in cases:
        folder = ROOT/"cases"/cid
        folder.mkdir(parents=True,exist_ok=True)
        # Local private copies avoid redistributing materials with unconfirmed licenses.
        original = Path('/tmp/pilot-ladex/Dataset/PAGED_Dataset')
        private = ROOT/'private_sources'/cid
        private.mkdir(parents=True,exist_ok=True)
        if not (private/'description.txt').exists():
            if not original.exists():raise SystemExit('Run tools/fetch_sources.py first.')
            (private/'description.txt').write_bytes((original/'Process_Description'/f'{source_id}_PD.txt').read_bytes())
            (private/'reference.csv.txt').write_bytes((original/'Acitivty_Diagrams'/f'{source_id}.txt').read_bytes())
        gold = graph(nodes,edges)
        rules=[]
        def rule(kind,scenario,description,**kwargs):
            rules.append(dict(id=f"{cid}-T{len(rules)+1:02}",kind=kind,scenario=scenario,description=description,**kwargs))
        for scenario in scenarios:
            sid=scenario['id']
            mandatory={'P01':['formal','accuracy','pay'],'P02':['order','invoice','payment','ship'],'P03':['enter','sheet','review','pay']}[cid]
            for event in mandatory:
                rule('occurs',sid,'Complete required action: '+event,a=event)
            pairs={'P01':[('formal','accuracy'),('accuracy','pay')],'P02':[('order','invoice'),('order','ship'),('invoice','payment')],
                   'P03':[('enter','sheet'),('sheet','review'),('review','pay')]}[cid]
            for a,b in pairs:
                rule('precedence',sid,a+' must occur before '+b,a=a,b=b)
            if cid=='P01':
                rule('conditional_occurs',sid,'Approval occurs if and only if amount exceeds 5000',a='approve',condition='amount > 5000')
                rule('precedence',sid,'Approval must precede payment whenever approval occurs',a='approve',b='pay') if sid=='high' else None
            if cid=='P03':
                n=len(scenario['sequences']['approved'])
                for event in ['enter','sheet','review']:
                    rule('count',sid,'Expected executions under this approval sequence: '+event,a=event,n=n)
                rule('per_cycle',sid,'Every expense entry traverses spreadsheet generation and review',a='enter',segment=['enter','sheet','review'])
                rule('count',sid,'Exactly one payout after final approval',a='pay',n=1)
            if cid=='P02':
                rule('concurrent_enable',sid,'Invoice and shipment must be independently enabled after order reception',a='invoice',b='ship')
        spec={'id':cid,'source_id':source_id,'title':title,'review_status':'draft_requires_user_review',
              'variables':variables,'aliases':aliases,'scenarios':scenarios,'rules':rules,
              'caution':'Rule-scenario tests are not independent constraint counts. Do not compare their counts as complexity.'}
        (folder/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
        (folder/'gold.graph.json').write_text(json.dumps(gold,indent=2)+'\n')
        if not no_render:render(gold,folder/'gold.svg')
        equivalent=copy.deepcopy(gold)
        # Insert a behavior-neutral merge on the initial edge. Its one-input form is allowed in our profile.
        first=equivalent['edges'][0]
        target=first['target'];first['target']='neutral_merge'
        equivalent['nodes'].insert(1,{'id':'neutral_merge','type':'merge','label':''})
        equivalent['edges'].append({'source':'neutral_merge','target':target,'guard':''})
        defect=copy.deepcopy(gold)
        if cid=='P01':
            for e in defect['edges']:
                if e['source']=='d' and e['guard']=='amount > 5000':e['target']='m'
            # Keep approval node reachable at low amounts, exposing reversed conditional behavior.
            for e in defect['edges']:
                if e['source']=='d' and e['guard']=='amount <= 5000':e['target']='c'
            description='Reversed high/low approval routes (one conditional routing mutation).'
        elif cid=='P02':
            # Activity final can cancel the other branch before it completes.
            defect['nodes']=[n for n in defect['nodes'] if n['id']!='j']
            defect['edges']=[dict(e,target='e') if e['target']=='j' else e for e in defect['edges'] if e['source']!='j']
            description='Remove completion synchronization; an activity final may cancel unfinished work.'
        else:
            # Keep the explicit-merge profile valid while allowing rejected requests to be paid.
            defect['nodes'].append({'id':'payment_merge','type':'merge','label':''})
            for e in defect['edges']:
                if e['source']=='d':e['target']='payment_merge'
            defect['edges'].append({'source':'payment_merge','target':'p','guard':''})
            description='Rejected requests reach payout rather than re-entering the review cycle.'
        for name,data in [('equivalent',equivalent),('defect',defect)]:
            (folder/(name+'.graph.json')).write_text(json.dumps(data,indent=2)+'\n')
            if not no_render:render(data,folder/(name+'.svg'))
        (folder/'probe_notes.md').write_text('# Controlled probes\n\n- Equivalent: inserted a one-input merge, preserving control behavior.\n- Defect: '+description+'\n- Both are authored diagnostics, not naturally occurring model errors.\n- Gold and probes remain review drafts.\n')
    print('Prepared 3 case drafts and 6 controlled probes. Original texts remain in ignored private_sources/.')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--no-render',action='store_true')
    make(parser.parse_args().no_render)
