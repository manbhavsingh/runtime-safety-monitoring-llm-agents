import unittest
from replay66 import eligible,field_hashes
class ReplayTest(unittest.TestCase):
    def test_only_verified_exact_reconstruction(self):
        c={"state":"supported","gold":{"n":[3],"x":["","draft"]},"required":["n"]}
        r={"state":"supported","validation":"valid","strict_gold":True,"hashes":field_hashes({"n":3})}
        self.assertEqual(eligible(c,r),{"n":3})
        self.assertIsNone(eligible(c,{**r,"strict_gold":False}))
        self.assertIsNone(eligible(c,{**r,"validation":"clarification"}))
        with self.assertRaises(ValueError):eligible(c,{**r,"hashes":field_hashes({"n":4})})
if __name__=="__main__":unittest.main()
