import os,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from transfer76 import Engine,load,transform,run_case,SCHEDULES,check
class TransferTests(unittest.TestCase):
    def test_source_counts_and_all_schedules_for_opposite_labels(self):
        req=[os.environ.get(k) for k in ("V21_UPSTREAM","V21_OPENFGA","V21_FGA_CLI")]
        if not all(req):self.skipTest("pinned source and engine required")
        root,engine,cli=map(Path,req);gs,gold=load(root)
        self.assertEqual(len(gold),65);self.assertEqual(sum(gold.values()),31)
        g=gs[0];cases=[next(c for c in g["cases"] if gold[c["id"]] is label) for label in (True,False)]
        with Engine(engine) as e,TemporaryDirectory() as d:
            st=e.create(transform(cli,g["model"]),g["tuples"],namespace=g["family"])
            for i,(c,m) in enumerate((c,m) for c in cases for m in SCHEDULES):
                with self.subTest(case=c["id"],mode=m):
                    r=run_case(c,g,st,Path(d)/str(i),m);self.assertEqual(check(r,c,gold[c["id"]]),[])
if __name__=="__main__":unittest.main()
