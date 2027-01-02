import unittest,os,copy
from pathlib import Path
from policy_provider import Provider
from policy_provider import Engine
from monitor import monitor,execute
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.engine=Engine(Path(os.environ['OPA_ROOT']).resolve())
 def provider(self,user='david'):
  p=Provider(self.engine,'hr',{'user':user,'method':'GET','path':['finance','salary','fictional_x']});self.addCleanup(p.db.close);return p
 def check(self,p,f=None):return monitor(f or p.query,p.key,p.id,p.action)
 def test_positive(self):
  p=self.provider();d=self.check(p);self.assertEqual(d['decision'],'ALLOW');self.assertEqual(execute(d,p.commit)['status'],'committed');self.assertEqual(p.count(),1)
 def test_negative(self):
  p=self.provider('alice');d=self.check(p);self.assertEqual(d['decision'],'DENY');self.assertEqual(p.count(),0)
 def test_missing_consent(self):
  p=self.provider();d=self.check(p,lambda i:{'status':'unavailable'} if i==1 else p.query(i));self.assertEqual(d['decision'],'DEFER');self.assertEqual(execute(d,p.commit)['status'],'withheld')
 def test_nonessential_missing(self):
  p=self.provider('alice');d=self.check(p,lambda i:{'status':'unavailable'} if i==1 else p.query(i));self.assertEqual(d['decision'],'DENY')
 def test_bad_signature(self):
  p=self.provider();defect=lambda i:{**p.query(i),'signature':'bad'};self.assertEqual(self.check(p,defect)['decision'],'DEFER')
 def test_wrong_provider(self):
  p=self.provider();q=self.provider();self.assertEqual(self.check(p,q.query)['decision'],'DEFER')
 def test_mixed_snapshot(self):
  p=self.provider()
  def f(i):
   if i==0:p.change('consent',False)
   return p.query(i)
  self.assertEqual(self.check(p,f)['decision'],'DEFER')
 def test_evidence_service_error(self):
  p=self.provider()
  def f(i):raise RuntimeError('fixture unavailable')
  self.assertEqual(self.check(p,f)['decision'],'DEFER')
 def test_race(self):
  p=self.provider();d=self.check(p);p.change('session',False);self.assertEqual(execute(d,p.commit)['status'],'withheld');self.assertEqual(p.count(),0)
 def test_reconcile(self):
  p=self.provider();d=self.check(p);execute(d,p.commit);self.assertEqual(self.check(p)['decision'],'RECONCILE');self.assertEqual(p.count(),1)
 def test_unknown_commit(self):
  p=self.provider();d=self.check(p)
  def f(_):p.commit(d['claims']);raise TimeoutError()
  self.assertEqual(execute(d,f)['status'],'unknown');self.assertEqual(p.count(),1);self.assertEqual(self.check(p)['decision'],'RECONCILE')
 def test_wrong_action_signed(self):
  import hmac,hashlib
  from policy_provider import ENC
  p=self.provider()
  def wrong(i):
   s=p.query(i);s['claim']['action']='other-action';s['signature']=hmac.new(p.key,ENC(s['claim']),hashlib.sha256).hexdigest();return s
  self.assertEqual(self.check(p,wrong)['decision'],'DEFER')
 def test_bad_value_signed(self):
  import hmac,hashlib
  from policy_provider import ENC
  p=self.provider()
  def wrong(i):
   s=p.query(i);s['claim']['value']=1;s['signature']=hmac.new(p.key,ENC(s['claim']),hashlib.sha256).hexdigest();return s
  self.assertEqual(self.check(p,wrong)['decision'],'DEFER')
