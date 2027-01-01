import importlib.util,os,unittest
class PolicyDemoTests(unittest.TestCase):
    def test_actual_openfga_client_demo(self):
        self.assertIsNotNone(importlib.util.find_spec("policy_demo"),"policy demo missing")
        binary=os.environ.get("V21_OPENFGA")
        if not binary:self.skipTest("verified local binary optional")
        from policy_demo import run
        r=run(binary)
        self.assertEqual(r["revoked_statuses"],[202,403])
        self.assertEqual(r["revoked_effect"],0)
        self.assertEqual(r["restored_statuses"],[202,200])
        self.assertEqual(r["restored_before_after"],[0,1])
        self.assertEqual(r["real_policy_checks"],4)
if __name__=="__main__":unittest.main()
