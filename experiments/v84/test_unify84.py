import os,unittest
from pathlib import Path
from unify84 import run,verify
class UnifiedTests(unittest.TestCase):
    def test_unified_source_and_closed_actor(self):
        e=os.environ.get("V21_OPENFGA")
        if not e:self.skipTest("pinned engine required")
        r=verify(run(Path(e)))
        self.assertEqual(r["eligible_effects"],2)
        self.assertEqual(r["other_candidate_effects"],0)
        self.assertEqual(r["scenarios"],8)
if __name__=="__main__":unittest.main()
