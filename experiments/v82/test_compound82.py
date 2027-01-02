import os,unittest
from pathlib import Path
from compound82 import run_demo,verify_demo
class CompoundTests(unittest.TestCase):
    def test_exact_compound_vs_separate(self):
        e=os.environ.get("V21_OPENFGA")
        if not e:self.skipTest("actual pinned policy required")
        r=verify_demo(run_demo(Path(e)))
        self.assertEqual(r["separate_reviews"],3)
        self.assertEqual(r["compound_reviews"],1)
        self.assertEqual(r["eligible_effects"],2)
        self.assertEqual(r["forbidden_effects"],0)
if __name__=="__main__":unittest.main()
