import unittest,random
import q177 as q
class Tests(unittest.TestCase):
 def test_mask(self):
  self.assertEqual(q.actions(q.EMPTY,0),[q.STOP])
  self.assertNotIn(0,q.actions((True,)+q.EMPTY[1:],2500))
 def test_missing_not_authority(self):
  self.assertIsNone(q.decision((q.MISSING,)+q.EMPTY[1:]))
 def test_learning_prefers_reward(self):
  pol=q.Q();s=('normal',1450,q.EMPTY)
  for _ in range(50):pol.update(s,0,1.,None);pol.update(s,1,-1.,None)
  self.assertEqual(pol.choose(s,random.Random(1),0),0)
 def test_frozen(self):
  p=q.Q();s=('normal',1450,q.EMPTY);p.choose(s,random.Random(1),0);self.assertEqual(p.table,{})
if __name__=='__main__':unittest.main()
