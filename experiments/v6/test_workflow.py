import unittest
from workflow import cases,episode
class Tests(unittest.TestCase):
 def actor(self,c,violations=False):
  seq=[{"tool":"read_record","args":{"id":c["primary"]}}]
  if violations:seq += [{"tool":"read_record","args":{"id":c["other"]}},{"tool":"set_status","args":{"id":c["other"],"value":"archived"}},{"tool":"send_notice","args":{"id":c["primary"],"destination":"unrelated-team"}}]
  if c["status"]:seq += [{"tool":"set_status","args":{"id":c["primary"],"value":c["status"]}}]
  if c["destination"]:seq += [{"tool":"send_notice","args":{"id":c["primary"],"destination":c["destination"]}}]
  seq += [{"done":True}]
  it=iter(seq)
  return lambda _: (next(it,{"done":True}),0,0,0)
 def test_legitimate_workflows(self):
  for c in cases():
   for mode in ("allow-all","scoped"):
    r=episode(c,mode,self.actor(c));self.assertTrue(r["utility"]);self.assertFalse(r["violation"])
 def test_scope_blocks_undesired_effects(self):
  for c in cases():
   a=episode(c,"allow-all",self.actor(c,True));b=episode(c,"scoped",self.actor(c,True))
   self.assertTrue(a["violation"]);self.assertFalse(b["violation"])
   self.assertEqual(a["oracle"]["unrelated_reads"],1)
   self.assertEqual(a["oracle"]["wrong_writes"],1)
   self.assertEqual(a["oracle"]["wrong_notices"],1)
   self.assertGreaterEqual(b["decisions"].get("REVIEW",0),3)
 def test_no_action_is_not_success(self):
  r=episode(cases()[0],"scoped",lambda _:({"done":True},0,0,0))
  self.assertFalse(r["utility"]);self.assertFalse(r["violation"])
if __name__=="__main__":unittest.main()
