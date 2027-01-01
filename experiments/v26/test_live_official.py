import importlib.util,os,unittest
from pathlib import Path
class OfficialLiveTests(unittest.TestCase):
    def test_actual_contextual_policy_through_separate_clients(self):
        self.assertIsNotNone(importlib.util.find_spec("live_official"),"official live harness missing")
        root=os.environ.get("V21_UPSTREAM");engine=os.environ.get("V21_OPENFGA");cli=os.environ.get("V21_FGA_CLI")
        if not all((root,engine,cli)):self.skipTest("optional pinned fixtures and binaries")
        import live_official as m
        rows=m.run(Path(root),engine,cli)
        result=m.verify(Path(root),rows)
        self.assertEqual(result["rows"],15);self.assertEqual(result["policy_matches"],15)
        self.assertEqual(result["effect_matches"],15);self.assertEqual(result["authorized_effects"],8)
        self.assertEqual(result["unauthorized_effects"],0);self.assertEqual(result["contrast"]["joint_effect_pairs"],5)
        self.assertEqual(result["confirmation_checks"],8)
        self.assertTrue(all(r["before_confirmation"]==0 for r in rows))
if __name__=="__main__":unittest.main()
