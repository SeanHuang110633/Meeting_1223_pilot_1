"""Only local fixtures and previously approved reference diagrams."""
import json
import unittest
from collections import Counter
from extract import normalized
from constraint_rules import compile_rule, applies, TEMPLATES, unpack
from run_trigger import examine, rules, replay, read, out

def rule(t='ExactCount', n=1, guard='true', scope='case'):
    item=dict(id='C1',template=t,args=['A'],scope=scope,condition=guard)
    if n is not None:item['n']=n
    doc=dict(activities=[dict(id='A',label='Review'),dict(id='B',label='Enter')],constraints=[item])
    key=next(iter(normalized(doc)))
    return json.loads(json.dumps(compile_rule(key,{'review':'review','enter':'enter'})))

def check(r,paths,scenario=None,details=None):
    sim=dict(unknown=[],deadlocks=[],unmapped_actions=[],complete_paths=paths)
    return examine(r,sim,scenario or {},details=details)[0]

class Conversion(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(TEMPLATES),11)
        for n in (1,2,3):
            for size in range(4):
                self.assertEqual(check(rule(n=n),[['review']*size]),'supported' if n==size else 'violated')
        for n in (True,0,-1,None,1.5):
            with self.assertRaises(ValueError):rule(n=n)
        self.assertEqual(check(['ExactCount',['review'],'true','case'],[[]]),'pending')

    def test_upper_bound(self):
        for size in range(3):
            self.assertEqual(check(rule('AtMostOne',None),[['review']*size]),'supported' if size<2 else 'violated')
        self.assertEqual(check(rule('AtMostOne',None),[[],['review','review']]),'violated')

    def test_mixed_rounds(self):
        r=rule(guard='approved',scope='cycle:B')
        self.assertEqual(r[3:],[ 'cycle:enter',1])
        z={'sequences':{'approved':[False,True]}}
        good=['enter','review','review','enter','review']
        self.assertEqual(check(r,[good],z),'supported')
        info={}
        self.assertEqual(check(r,[good[:-1]],z,info),'violated')
        self.assertEqual((info['round'],info['actual'],info['expected']),(2,0,1))
        self.assertEqual(check(r,[good],{'sequences':{'approved':[False]}}),'pending')
        self.assertEqual(check(r,[['review']],z),'pending')

    def test_multi_round_upper_bound(self):
        p=['enter','review','enter','review']
        r=rule('AtMostOne',None,scope='cycle:B')
        self.assertEqual(check(r,[p]),'supported')
        self.assertEqual(check(rule('AtMostOne',None),[p]),'violated')
        info={}
        self.assertEqual(check(r,[p+['review']],details=info),'violated')
        self.assertEqual(info['positions'],[4,5])

    def test_numeric_and_boolean(self):
        for amount in (4999,5000,5001):
            z={'values':{'amount':amount,'eligible':True}}
            for op,answer in [('>',amount>5000),('>=',amount>=5000),('<=',amount<=5000),
                              ('<',amount<5000),('==',amount==5000),('!=',amount!=5000)]:
                self.assertIs(applies(f'amount {op} 5000 USD and eligible',z,[]),answer)
        self.assertIs(applies('amount >= 200 € and expense report not satisfactory',
                              {'values':{'amount':200,'acceptable':False}},[]),True)
        self.assertIsNone(applies('amount > 200 EUR',{'values':{'currency':'USD','amount':300}},[]))

    def test_missing_and_inapplicable(self):
        for guard in ('something 5000','amount >= 5000 USD','unknown','x()','approved'):
            self.assertEqual(check(rule(guard=guard),[[]]),'pending')
        self.assertEqual(check(rule(guard='not invited'),[['review','review']],{'values':{'invite':True}}),'inapplicable')
        self.assertEqual(check(rule(guard='paid',scope='cycle:B'),[['enter','pay','review','enter']]),'supported')
        self.assertEqual(check(['ConcurrentEnable',['a','b'],'true','cycle:enter'],[['enter']]),'pending')

    def test_confirmed_rules(self):
        original=read(out.parent/'repair_abd/rules.json')
        def key(r):
            t,a,g,anchor,n=unpack(r)
            return t,tuple(a),g,anchor,n
        totals=Counter()
        for cid,bank in original.items():
            current=[r for r in rules(cid)['A'] if not (cid=='P05' and 'receive' in r[1])]
            self.assertCountEqual(map(key,current),map(key,bank['A']))
            errors,sims,scenarios=replay(cid,'gold')
            self.assertFalse(errors)
            for r in current:
                for z in scenarios:
                    totals[examine(r,sims[z['id']],z)[0]]+=1
        self.assertEqual(set(totals),{'supported','inapplicable'})
        print('P01–P15',totals)

if __name__=='__main__':unittest.main()
