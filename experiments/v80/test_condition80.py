import os,unittest
from pathlib import Path
from condition80 import load,run_engine,verify_engine
class ConditionalTests(unittest.TestCase):
    def test_source_and_engine(self):
        req=[os.environ.get(k) for k in ("V21_UPSTREAM","V21_OPENFGA","V21_FGA_CLI")]
        if not all(req):self.skipTest("pinned source and engine required")
        root,engine,cli=map(Path,req);g=load(root)
        self.assertEqual(len(g),6)
        r=verify_engine(root,run_engine(root,engine,cli))
        self.assertEqual(r["complete_matches"],12);self.assertEqual(r["missing_queries"],6)
if __name__=="__main__":unittest.main()
