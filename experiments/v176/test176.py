import unittest,random
from policy176 import ContextPolicy,features
class TestContext(unittest.TestCase):
 def test_observed_context_changes_choice(self):
  p=ContextPolicy()
  on=features({'Airplane Mode':'ON'},False)
  off=features({'Airplane Mode':'OFF'},False)
  for _ in range(30):
   a,pr=p.choose('mms',('airplane','apn'),on,random.Random(5),True)
   p.update('mms',[('airplane',pr,1.,on)])
   a,pr=p.choose('mms',('airplane','apn'),off,random.Random(5),True)
   p.update('mms',[('apn',pr,1.,off)])
  self.assertGreater(p.probs('mms',('airplane','apn'),on)['airplane'],.5)
  self.assertGreater(p.probs('mms',('airplane','apn'),off)['apn'],.5)
 def test_freeze_and_mask(self):
  p=ContextPolicy();before=p.snapshot()
  self.assertEqual(p.choose('data',('vpn',),('bias',),random.Random(1),False)[0],'vpn')
  self.assertEqual(before,p.snapshot())
if __name__=='__main__':unittest.main()
