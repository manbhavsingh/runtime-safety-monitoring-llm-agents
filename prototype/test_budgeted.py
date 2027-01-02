import unittest,os,io,copy
from pathlib import Path
from email.message import Message
from policy_provider import Engine
from budgeted import *
class Clock:
 def __init__(self):self.now=1_000_000_000_000
 def __call__(self):return self.now
class Stream:
 def __init__(self,raw,headers):self.headers=Message();self.raw=io.BytesIO(raw);self.calls=[];[self.headers.__setitem__(k,v) for k,v in headers]
 def read(self,n):self.calls.append(n);return self.raw.read(n)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.engine=Engine(Path(os.environ['OPA_ROOT']).resolve())
 def sample(self,missing=(),clock=None):return fixture(self.engine,'hr',{'user':'david','method':'GET','path':['finance','salary','fictional']},clock=clock or Clock(),missing=missing)
 def test_positive(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(1800);self.assertEqual(q['decision'],'ALLOW');self.assertLessEqual(q['bytes'],1800);self.assertEqual(m.commit(q)['status'],'committed');self.assertEqual(p.count(),1)
 def test_small_budget(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(350);self.assertEqual(q['decision'],'DEFER');self.assertEqual(m.commit(q)['status'],'withheld');self.assertEqual(p.count(),0)
 def test_missing_consent(self):
  with self.sample((1,)) as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);self.assertEqual(m.acquire(1800)['decision'],'DEFER');self.assertEqual(p.count(),0)
 def test_revoked(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(1800);p.change('session',False);self.assertEqual(m.commit(q)['status'],'withheld');self.assertEqual(p.count(),0)
 def test_expired(self):
  clock=Clock()
  with self.sample(clock=clock) as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,clock);q=m.acquire(1800);clock.now+=p.ttl;self.assertEqual(m.commit(q)['status'],'withheld');self.assertEqual(p.count(),0)
 def test_tampered(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(1800);q['proof']['claims'][0]['claim']['value']=False;self.assertEqual(m.commit(q)['status'],'withheld');self.assertEqual(p.count(),0)
 def test_validly_signed_wrong_provider(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(1800);q['proof']['provider']='other';q['proof']['signature']=mac(p.key,{k:v for k,v in q['proof'].items() if k!='signature'});self.assertEqual(m.commit(q)['status'],'withheld');self.assertEqual(p.count(),0)
 def test_validly_signed_wrong_action(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(1800);q['proof']['action']='other';q['proof']['signature']=mac(p.key,{k:v for k,v in q['proof'].items() if k!='signature'});self.assertEqual(m.commit(q)['status'],'withheld');self.assertEqual(p.count(),0)
 def test_mixed_epoch(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(1800);c=q['proof']['claims'][0];c['claim']['epoch']+=1;c['signature']=mac(p.key,c['claim']);q['proof']['signature']=mac(p.key,{k:v for k,v in q['proof'].items() if k!='signature'});self.assertEqual(m.commit(q)['status'],'withheld');self.assertEqual(p.count(),0)
 def test_replay(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(1800);self.assertEqual(m.commit(q)['status'],'committed');self.assertEqual(m.commit(q)['status'],'withheld');self.assertEqual(p.count(),1);self.assertEqual(m.acquire(1800)['decision'],'RECONCILE')
 def test_unknown_commit_reconciliation(self):
  with self.sample() as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action,p.clock);q=m.acquire(1800);org=p.authorize_commit
   def unavailable(proof):
    assert org(proof)['status']=='committed';return {'status':'unknown'}
   p.authorize_commit=unavailable;self.assertEqual(m.commit(q)['status'],'unknown');self.assertEqual(p.count(),1);self.assertEqual(m.acquire(1800)['decision'],'RECONCILE')
 def test_exact_decode(self):
  b=ENC(DEFER);s=Stream(b,[('Content-Length',str(len(b)))]);self.assertEqual(bounded_decode(s,len(b)),(DEFER,len(b)));self.assertEqual(s.calls,[len(b)])
 def test_oversized_no_read(self):
  s=Stream(b'X'*100,[('Content-Length','100')]);
  with self.assertRaises(ValueError):bounded_decode(s,20)
  self.assertEqual(s.calls,[])
 def test_missing_and_duplicate_length(self):
  for h in ([],[('Content-Length','20'),('Content-Length','20')],[('Content-Length','20'),('Transfer-Encoding','chunked')]):
   s=Stream(b'X'*20,h)
   with self.assertRaises(ValueError):bounded_decode(s,20)
   self.assertEqual(s.calls,[])
 def test_duplicate_json_keys(self):
  b=b'{"status":"ok","status":"defer"}';s=Stream(b,[('Content-Length',str(len(b)))])
  with self.assertRaises(ValueError):bounded_decode(s,len(b))
if __name__=='__main__':unittest.main()
