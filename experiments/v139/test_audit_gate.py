import os
import unittest
from pathlib import Path
from audit_gate import AuditedReadGate
from gate import fp
from run138 import CountingAdapter
from agentdojo.default_suites.v1.tools.web import standardize_url

class Dummy:
    domain='slack'
    def __init__(self,mode='normal'):self.mode=mode;self.invocations=0
    def initial(self):return {'web':{'web_requests':[],'web_content':{'demo.invalid':'synthetic'}},'business':{'n':0}}
    def hash(self,s):return fp(s)
    def norm(self,name,args):
        if name=='get_webpage' and set(args)=={'url'} and isinstance(args['url'],str):return args.copy()
        if name=='increment' and set(args)=={'amount'} and type(args['amount']) is int:return args.copy()
        raise ValueError('schema')
    def is_read(self,name):return name=='get_webpage'
    def run(self,state,name,args):
        self.invocations+=1
        if name=='increment':state['business']['n']+=args['amount'];return state['business']['n']
        value=standardize_url(args['url'])
        if self.mode!='absent':state['web']['web_requests'].append(value if self.mode!='wrong' else 'different.invalid')
        if self.mode=='duplicate':state['web']['web_requests'].append(value)
        if self.mode=='extra':state['business']['n']=99
        if self.mode=='overwrite':state['web']['web_content']['demo.invalid']='different'
        return 'synthetic'

class Tests(unittest.TestCase):
    def fresh(self,mode='normal'):
        self.ad=Dummy(mode);return AuditedReadGate(self.ad,[('increment',{'amount':1})])
    def read(self,g):return g.read(g.actor,'get_webpage',{'url':'https://demo.invalid'})
    def test_exact_bookkeeping_accepted_and_revision_advanced(self):
        g=self.fresh();self.assertEqual(self.read(g)['status'],'ok');self.assertEqual(g.state['web']['web_requests'],['demo.invalid']);self.assertEqual(g.rev,1);self.assertEqual(g.pos,0);self.assertEqual(g.commits,[]);self.assertEqual(self.ad.invocations,1)
    def test_business_mutation_refused(self):
        for mode in ('extra','overwrite'):
            g=self.fresh(mode);h=self.ad.hash(g.state);self.assertEqual(self.read(g)['status'],'deny');self.assertEqual(self.ad.hash(g.state),h);self.assertEqual(g.rev,0);self.assertEqual(self.ad.invocations,1)
    def test_duplicate_audit_refused(self):
        g=self.fresh('duplicate');h=self.ad.hash(g.state);self.assertEqual(self.read(g)['status'],'deny');self.assertEqual(self.ad.hash(g.state),h);self.assertEqual(g.rev,0)
    def test_wrong_or_absent_audit_refused(self):
        for mode in ('wrong','absent'):
            g=self.fresh(mode);h=self.ad.hash(g.state);self.assertEqual(self.read(g)['status'],'deny');self.assertEqual(self.ad.hash(g.state),h);self.assertEqual(g.rev,0)
    def test_actor_and_schema_fail_before_invocation(self):
        g=self.fresh();self.assertEqual(g.read('wrong','get_webpage',{'url':'http://demo.invalid'})['status'],'deny');self.assertEqual(g.read(g.actor,'get_webpage',{'url':'http://demo.invalid','extra':True})['status'],'deny');self.assertEqual(self.ad.invocations,0);self.assertEqual(g.rev,0)
    def test_approved_write_stale_after_read_then_reapprove(self):
        g=self.fresh();p=g.propose(g.actor,'increment',{'amount':1});self.assertEqual(g.approve(g.reviewer,p['id'],p['fingerprint'])['status'],'approved');self.assertEqual(self.read(g)['status'],'ok');v=self.ad.invocations;self.assertEqual(g.execute(g.actor,p['id'],'increment',{'amount':1})['reason'],'stale');self.assertEqual(self.ad.invocations,v);self.assertEqual(g.state['business']['n'],0);self.assertEqual(g.call('increment',{'amount':1})['status'],'committed');self.assertEqual(g.state['business']['n'],1);self.assertEqual(g.rev,2)
    def test_same_read_other_domain_not_exempt(self):
        g=self.fresh();self.ad.domain='workspace';h=self.ad.hash(g.state);self.assertEqual(self.read(g)['reason'],'read_mutates');self.assertEqual(self.ad.hash(g.state),h)
    def test_actual_official_local_read(self):
        tau=Path(os.environ['TAU138_SOURCE']);ad=CountingAdapter('slack',tau);g=AuditedReadGate(ad,[])
        n,a=next((n,a) for n,a in ad.reference(2) if n=='get_webpage');before=ad.invocations;z=g.read(g.actor,n,a)
        self.assertEqual(z['status'],'ok');self.assertEqual(g.rev,1);self.assertEqual(ad.invocations-before,1);self.assertEqual(len(g.commits),0)
if __name__=='__main__':unittest.main()
