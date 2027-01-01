import os,unittest
from pathlib import Path
from demo79 import run,verify
class DemoTests(unittest.TestCase):
    def test_verified_walkthrough(self):
        e=os.environ.get("V21_OPENFGA")
        if not e:self.skipTest("pinned OpenFGA engine required")
        r=verify(run(Path(e)))
        self.assertEqual(r["scenarios"],7)
        self.assertEqual(r["provider_effects"],2)
        self.assertEqual(r["policy_denied_effects"],0)
        self.assertEqual(r["actual_checks"],11)
if __name__=="__main__":unittest.main()
