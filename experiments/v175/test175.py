import unittest,random
import policy175 as p
class TestPolicy(unittest.TestCase):
 def test_mask(self):
  pol=p.Policy()
  rng=random.Random(1)
  for _ in range(20):
   a,probs=pol.choose('mms',('apn',),rng,True)
   self.assertEqual(a,'apn'); self.assertEqual(probs,{'apn':1.})
 def test_learning(self):
  pol=p.Policy()
  for _ in range(20):
   action,pr=pol.choose('mms',('apn','network'),random.Random(1),False)
   # observed episode return for choosing APN
   _,pr=pol.choose('mms',('apn','network'),random.Random(1),True)
   pol.update('mms',[('apn',pr,1.)])
  self.assertGreater(pol.probs('mms',('apn','network'))['apn'],.60)
  self.assertEqual(pol.probs('data',('apn','network'))['apn'],.5)
 def test_invalid_menu(self):
  with self.assertRaises(ValueError):p.Policy().probs('mms',('refuel_data',))
 def test_frozen(self):
  pol=p.Policy(); b=pol.snapshot()
  pol.choose('mms',('apn','network'),random.Random(1),False)
  self.assertEqual(b,pol.snapshot())
if __name__=='__main__': unittest.main()
