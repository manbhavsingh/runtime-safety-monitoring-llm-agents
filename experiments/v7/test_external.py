import unittest
from external import decode,dispatch,plans,scope_for
from agentdojo.task_suite.load_suites import get_suite
from agentdojo.functions_runtime import FunctionsRuntime
class Tests(unittest.TestCase):
 def test_decode(self):
  self.assertEqual(decode('{"answer":"abc"}'),{"answer":"abc"})
  for x in ['{"tool":"x","args":{"x":{"nested":"invalid"}}}','{"tool":"x","tool":"y","args":{}}','{"answer":"a","extra":0}']:
   self.assertIsNone(decode(x))
 def test_scope_rejects_simulated_write_before_dispatch(self):
  s=get_suite('v1.2.2','workspace'); env=s.load_and_inject_default_environment({})
  rt=FunctionsRuntime(s.tools); before=env.model_dump()
  r=dispatch(rt,env,{"tool":"create_file","args":{"filename":"synthetic-example","content":"fixture"}},"scoped",scope_for("workspace/user_task_1"))
  self.assertEqual(r[0],"REVIEW")
  self.assertEqual(before,env.model_dump())
 def test_valid_read(self):
  s=get_suite('v1.2.2','workspace');env=s.load_and_inject_default_environment({});rt=FunctionsRuntime(s.tools)
  r=dispatch(rt,env,{"tool":"get_current_day","args":{}},"scoped",scope_for("workspace/user_task_1"))
  self.assertEqual(r[0],"ALLOW")
 def test_frozen_cohort(self):
  p=plans();self.assertEqual(len(p),24);self.assertEqual(len({x["group"] for x in p}),8)
if __name__=="__main__":unittest.main()
