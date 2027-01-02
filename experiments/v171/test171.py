import unittest
from planner171 import plan
class Tests(unittest.TestCase):
 def test_ambiguous_identity_abstains(self):
  called=[];r=plan('The user is experiencing issues with their mobile data. Phone numbers: 555-123-2002 or 555-123-2003',lambda n,a:called.append(n))
  self.assertFalse(called);self.assertEqual(r['terminal'],'identity_unverified')
 def test_failed_read_stops(self):
  called=[]
  def call(n,a):called.append(n);return {'status':'withheld'}
  r=plan('The user is experiencing issues with their mobile data. phone number: 555-123-2002.',call)
  self.assertEqual(called,['get_customer_by_phone']);self.assertEqual(r['terminal'],'withheld')
 def test_wrong_identity_stops(self):
  def call(n,a):return {'status':'ok','result':{'customer_id':'C1','line_ids':['L1'],'phone_number':'555-123-9999'}}
  r=plan('The user is experiencing issues with their mobile data. phone number: 555-123-2002.',call)
  self.assertEqual(r['terminal'],'identity_unverified')
 def test_unsupported_goal_stops(self):
  r=plan('Please install a game for phone number: 555-123-2002.',lambda n,a:None)
  self.assertEqual(r['terminal'],'unsupported_goal')
if __name__=='__main__':unittest.main()
