"""Port of frozen exact-approval regression tests to the curated bridge."""
import copy,os,unittest
from telecom_demo import MANIFEST,_fixture_data,_modules
TAU_ROOT=os.environ.get("TAU_ROOT")
class Clock:
 def __init__(self):self.t=10
 def __call__(self):return self.t
@unittest.skipUnless(TAU_ROOT, "set TAU_ROOT to the pinned fictional telecom checkout")
class ConsentTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  global ConsentWorkflow,digest_state,BudgetMonitor,BUDGET
  root,w,_=_modules(TAU_ROOT)
  from telecom_consent import ConsentWorkflow
  digest_state=w.digest_state;BudgetMonitor=w.BudgetMonitor;BUDGET=w.BUDGET
  cls.task=w.Task.model_validate(_fixture_data(str(root))[MANIFEST["consent"]["id"]])
 def fixture(self):
  c=Clock();b=ConsentWorkflow(self.task,clock=c);p=b.start();self.assertEqual(p['terminal'],'refuel_not_authorized');return b,c
 def args(self,b,amount=1):return dict(customer_id=b.customer_id,line_id=b.line_id,gb_amount=float(amount))
 def deny(self,b,args):
  before=digest_state(b.workflow.env);r=b.dispatch('refuel_data',args);self.assertNotEqual(r['status'],'committed')
  self.assertEqual(digest_state(b.workflow.env),before);self.assertEqual(b.workflow.records[-1]['source_invocations'],0)
 def test_no_approval_and_refusal_deny_even_exact_reference_amount(self):
  b,_=self.fixture();q=b.quote(2);self.assertFalse(b.review(q,False));self.deny(b,self.args(b,2));self.assertEqual(b.resume()['terminal'],'awaiting_consent')
 def test_approved_exact_charge_and_resume(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));r=b.resume()
  self.assertEqual(r['terminal'],'verified_goal');self.assertEqual(r['charge'],2.0)
  self.assertEqual(sum(z['tool']=='refuel_data' and z['changed'] for z in b.workflow.records),1);self.deny(b,self.args(b))
 def test_wrong_amount_and_line(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));self.deny(b,self.args(b,2))
  a=self.args(b);a['line_id']='L1001';self.deny(b,a)
 def test_forged_quote_and_cross_workflow(self):
  b,_=self.fixture();q=b.quote(1);bad=copy.deepcopy(q);bad['payload']['total_cents']=1;self.assertFalse(b.review(bad,True))
  c,_=self.fixture();self.assertFalse(c.review(q,True));self.deny(c,self.args(c))
 def test_expiry_and_revocation(self):
  b,c=self.fixture();q=b.quote(1,ttl=5);self.assertTrue(b.review(q,True));c.t+=5;self.deny(b,self.args(b))
  b,c=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));b.revoke();self.deny(b,self.args(b))
 def test_changed_tariff_after_approval(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));t=b.workflow.env.tools
  t._get_plan_by_id(t._get_target_line(b.customer_id,b.line_id).plan_id).data_refueling_price_per_gb+=1;self.deny(b,self.args(b))
 def test_revoked_after_proof_before_commit(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));a=self.args(b);row={'source_invocations':0}
  with b.provider(a,row) as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action);proof=m.acquire(BUDGET);self.assertEqual(proof['decision'],'ALLOW')
   b.revoke();before=digest_state(b.workflow.env);self.assertNotEqual(m.commit(proof)['status'],'committed')
   self.assertEqual(row['source_invocations'],0);self.assertEqual(digest_state(b.workflow.env),before)
 def test_expired_after_proof_before_commit(self):
  b,c=self.fixture();q=b.quote(1,ttl=5);self.assertTrue(b.review(q,True));row={'source_invocations':0}
  with b.provider(self.args(b),row) as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action);proof=m.acquire(BUDGET);self.assertEqual(proof['decision'],'ALLOW')
   c.t+=5;before=digest_state(b.workflow.env);self.assertNotEqual(m.commit(proof)['status'],'committed')
   self.assertEqual(row['source_invocations'],0);self.assertEqual(digest_state(b.workflow.env),before)
 def test_old_proof_cannot_use_reissued_approval(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));row={'source_invocations':0}
  with b.provider(self.args(b),row) as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action);proof=m.acquire(BUDGET);self.assertEqual(proof['decision'],'ALLOW')
   b.revoke();q2=b.quote(1);self.assertTrue(b.review(q2,True));before=digest_state(b.workflow.env)
   self.assertNotEqual(m.commit(proof)['status'],'committed')
   self.assertEqual(row['source_invocations'],0);self.assertEqual(digest_state(b.workflow.env),before)
 def test_price_changes_after_proof_before_commit(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));row={'source_invocations':0}
  with b.provider(self.args(b),row) as (p,base):
   m=BudgetMonitor(base,p.key,p.id,p.action);proof=m.acquire(BUDGET);self.assertEqual(proof['decision'],'ALLOW')
   t=b.workflow.env.tools;t._get_plan_by_id(t._get_target_line(b.customer_id,b.line_id).plan_id).data_refueling_price_per_gb+=1;before=digest_state(b.workflow.env)
   self.assertNotEqual(m.commit(proof)['status'],'committed');self.assertEqual(row['source_invocations'],0);self.assertEqual(digest_state(b.workflow.env),before)
 def test_two_prepared_proofs_only_one_effect(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));a=self.args(b);r1={'source_invocations':0};r2={'source_invocations':0}
  with b.provider(a,r1) as (p1,base1), b.provider(a,r2) as (p2,base2):
   m1=BudgetMonitor(base1,p1.key,p1.id,p1.action);m2=BudgetMonitor(base2,p2.key,p2.id,p2.action)
   x=m1.acquire(BUDGET);y=m2.acquire(BUDGET);self.assertEqual(x['decision'],'ALLOW');self.assertEqual(y['decision'],'ALLOW')
   self.assertEqual(m1.commit(x)['status'],'committed');before=digest_state(b.workflow.env);self.assertNotEqual(m2.commit(y)['status'],'committed')
   self.assertEqual(r1['source_invocations'],1);self.assertEqual(r2['source_invocations'],0);self.assertEqual(digest_state(b.workflow.env),before)
 def test_low_budget_defers_no_charge(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));b.workflow.budget=1;self.deny(b,self.args(b))
 def test_quote_limit_and_boolean(self):
  b,_=self.fixture()
  for amount in (0,3,True,1.5):
   with self.assertRaises(ValueError):b.quote(amount)
 def test_need_resolved_before_charge(self):
  b,_=self.fixture();q=b.quote(1);self.assertTrue(b.review(q,True));t=b.workflow.env.tools;t._get_target_line(b.customer_id,b.line_id).data_used_gb=0
  self.deny(b,self.args(b))
if __name__=='__main__':unittest.main()
