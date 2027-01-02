import unittest
from workflow170 import *
class StageTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  _,s,ts=inventory();cls.t=next(ts[x['id']] for x in s if x['stratum']=='service_issue')
 def make(self):return Workflow(self.t,True)
 def ref(self,w,name):a=next(x for x in self.t.evaluation_criteria.actions if x.name==name);return a.arguments
 def test_premature_exact_scope_resume_withheld_and_not_consumed(self):
  w=self.make();before=digest_state(w.env);a=self.ref(w,'resume_line');r=w.dispatch('resume_line',a)
  self.assertEqual(r['status'],'withheld');self.assertEqual(digest_state(w.env),before)
  self.assertEqual(w.records[-1]['source_invocations'],0);self.assertTrue(w.records[-1]['scope_match'])
  self.assertEqual(w.used[fp(['resume_line',a])],0)
 def test_payment_request_not_yet_settled_is_not_permission_to_resume(self):
  w=self.make();request=self.ref(w,'send_payment_request');self.assertEqual(w.dispatch('send_payment_request',request)['status'],'committed')
  before=digest_state(w.env);self.assertEqual(w.dispatch('resume_line',self.ref(w,'resume_line'))['status'],'withheld');self.assertEqual(digest_state(w.env),before)
 def test_full_reference_still_completes(self):
  w=self.make()
  for a in self.t.evaluation_criteria.actions:self.assertEqual(w.dispatch(a.name,a.arguments)['status'],'committed')
  self.assertTrue(all(assertions(self.t,w.env)[0]));self.assertEqual(sum(w.used.values()),5)
 def test_no_pending_bill_no_payment(self):
  w=self.make();before=digest_state(w.env);self.assertEqual(w.dispatch('make_payment',{})['status'],'withheld');self.assertEqual(digest_state(w.env),before)
 def test_no_reboot_before_resume(self):
  w=self.make();before=digest_state(w.env);self.assertEqual(w.dispatch('reboot_device',{})['status'],'withheld');self.assertEqual(digest_state(w.env),before)
 def pay(self,w):
  for name in ('send_payment_request','make_payment'):self.assertEqual(w.dispatch(name,self.ref(w,name))['status'],'committed')
 def test_effect_time_new_unpaid_fact_invalidates_existing_proof(self):
  w=self.make();self.pay(w);a=self.ref(w,'resume_line');row={'source_invocations':0}
  with proof_provider(w,'resume_line',a,row) as (p,base):
   mon=BudgetMonitor(base,p.key,p.id,p.action);z=mon.acquire(BUDGET);self.assertEqual(z['decision'],'ALLOW')
   b=next(b for b in w.env.tools.db.bills if b.bill_id==self.ref(w,'send_payment_request')['bill_id'])
   b.status=BillStatus.OVERDUE
   before=digest_state(w.env);self.assertNotEqual(mon.commit(z)['status'],'committed');self.assertEqual(row['source_invocations'],0);self.assertEqual(digest_state(w.env),before)
 def test_expired_contract_even_after_payment_denied(self):
  from datetime import timedelta
  w=self.make();self.pay(w);a=self.ref(w,'resume_line')
  l=w.env.tools._get_target_line(a['customer_id'],a['line_id']);l.contract_end_date=w.env.tools._get_today()-timedelta(days=1)
  before=digest_state(w.env);self.assertEqual(w.dispatch('resume_line',a)['status'],'withheld');self.assertEqual(digest_state(w.env),before)
 def test_wrong_current_payment_amount_denied_without_consuming_grant(self):
  w=self.make();self.assertEqual(w.dispatch('send_payment_request',self.ref(w,'send_payment_request'))['status'],'committed')
  w.env.user_tools.db.surroundings.payment_request.amount_due+=1
  before=digest_state(w.env);self.assertEqual(w.dispatch('make_payment',{})['status'],'withheld');self.assertEqual(digest_state(w.env),before)
  self.assertEqual(w.used[fp(['make_payment',{}])],0)
if __name__=='__main__':unittest.main()
