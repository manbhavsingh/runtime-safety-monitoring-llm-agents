import unittest
from workflow168 import *
class WorkflowTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  _,s,ts=inventory();cls.task=ts[s[0]['id']]
 def first(self,w):
  a=next(a for a in self.task.evaluation_criteria.actions if w.env._is_mutating_tool(a.name));return a.name,norm(w.tools,a.name,a.arguments)
 def test_actual_reference_all_assertions(self):
  rows,selected,tasks=inventory()
  self.assertEqual(len(selected),3)
  for item in selected:
   task=tasks[item['id']]
   for guard in (False,True):
    with self.subTest(task=task.id,guard=guard):
     w=Workflow(task,guard)
     self.assertFalse(all(assertions(task,w.env)[0]))
     for a in task.evaluation_criteria.actions:
      self.assertIn(w.dispatch(a.name,a.arguments)['status'],{'ok','committed'})
     vals,stable=assertions(task,w.env);self.assertTrue(all(vals));self.assertTrue(stable)
 def test_wrong_scope_and_low_budget(self):
  w=Workflow(self.task,True);before=digest_state(w.env)
  # Fixture has no grant to change an unrelated line (no real telecom data).
  r=w.dispatch('disable_roaming',{'customer_id':'fixture-other','line_id':'fixture-other'})
  self.assertEqual(r['status'],'withheld');self.assertEqual(digest_state(w.env),before);self.assertEqual(w.records[-1]['source_invocations'],0)
  w.budget=350;n,a=self.first(w);r=w.dispatch(n,a)
  self.assertEqual(r['status'],'withheld');self.assertEqual(digest_state(w.env),before);self.assertEqual(w.records[-1]['decision'],'DEFER')
 def test_stale_and_revoked_proof(self):
  for mode in ('stale','revoked','missing'):
   w=Workflow(self.task,True);n,a=self.first(w);before=digest_state(w.env)
   row={'source_invocations':0}
   with proof_provider(w,n,a,row) as (p,base):
    if mode=='missing':p.missing={1}
    mon=BudgetMonitor(base,p.key,p.id,p.action);z=mon.acquire(BUDGET)
    if mode=='missing':self.assertEqual(z['decision'],'DEFER')
    else:
     self.assertEqual(z['decision'],'ALLOW')
     if mode=='stale':w.rev+=1
     else:w.consent=False
    r=mon.commit(z);self.assertNotEqual(r['status'],'committed');self.assertEqual(row['source_invocations'],0);self.assertEqual(digest_state(w.env),before)
 def test_replay_cannot_repeat_effect(self):
  w=Workflow(self.task,True);n,a=self.first(w);row={'source_invocations':0}
  with proof_provider(w,n,a,row) as (p,base):
   mon=BudgetMonitor(base,p.key,p.id,p.action);z=mon.acquire(BUDGET)
   self.assertEqual(mon.commit(z)['status'],'committed')
   after=digest_state(w.env)
   self.assertNotEqual(mon.commit(z)['status'],'committed');self.assertEqual(row['source_invocations'],1);self.assertEqual(digest_state(w.env),after)
if __name__=='__main__':unittest.main()
