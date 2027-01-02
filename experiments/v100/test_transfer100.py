import os,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from transfer100 import load,one,check,Engine,transform,SCHEDULES
class Tests(unittest.TestCase):
    def test_each_label_and_schedule(self):
        req=[os.environ.get(k) for k in ("V21_UPSTREAM","V21_OPENFGA","V21_FGA_CLI")]
        if not all(req):self.skipTest("pinned source/engine/CLI required")
        gs,labels=load(Path(req[0]));seen=set()
        with Engine(Path(req[1])) as e,TemporaryDirectory() as d:
            for g in gs:
                st=e.create(transform(Path(req[2]),g["model"]),g["tuples"],namespace=g["family"])
                for c in g["cases"]:
                    v=labels[c["id"]]
                    if v in seen:continue
                    seen.add(v)
                    for m in SCHEDULES:
                        row=one(c,g,st,Path(d)/str(len(seen))/m,m)
                        self.assertEqual(check(row,c,v),[],(g["family"],v,m,row))
        self.assertEqual(seen,set(labels.values()))
if __name__=="__main__":unittest.main()
