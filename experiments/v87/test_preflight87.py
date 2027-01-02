import os,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from transfer87 import Engine,transform,load,one,check,SCHEDULES
class PreflightTests(unittest.TestCase):
    def test_source_strata_schedules(self):
        req=[os.environ.get(k) for k in ("V21_UPSTREAM","V21_OPENFGA","V21_FGA_CLI")]
        if not all(req):self.skipTest("pinned source and engine required")
        root,engine,cli=map(Path,req);g,labels=load(root);first=g[0]
        cases=[next(c for c in first["cases"] if labels[c["id"]]==v) for v in ((True,True),(True,False),(False,False))]
        with Engine(engine) as e,TemporaryDirectory() as d:
            s=e.create(transform(cli,first["model"]),first["tuples"],namespace=first["family"])
            for i,(c,m) in enumerate((c,m) for c in cases for m in SCHEDULES):
                with self.subTest(case=c["id"],mode=m):
                    row=one(c,first,s,Path(d)/str(i),m);self.assertEqual(check(row,c,labels[c["id"]]),[])
if __name__=="__main__":unittest.main()
