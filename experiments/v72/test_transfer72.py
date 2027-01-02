import os,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from transfer72 import Engine,load,transform,run_case,SCHEDULES,check
class TransferTests(unittest.TestCase):
    def test_all_schedules_two_opposite_labels(self):
        req=[os.environ.get(k) for k in ('V21_UPSTREAM','V21_OPENFGA','V21_FGA_CLI')]
        if not all(req):self.skipTest('pinned independent source/engine required')
        root,engine,cli=map(Path,req);groups,gold=load(root);g=groups[0]
        cases=[next(c for c in g['cases'] if gold[c['id']] is label) for label in (True,False)]
        with Engine(engine) as e,TemporaryDirectory() as d:
            st=e.create(transform(cli,g['model']),g['tuples'],namespace=g['family'])
            for i,(c,mode) in enumerate((c,m) for c in cases for m in SCHEDULES):
                with self.subTest(case=c['id'],mode=mode):
                    row=run_case(c,g,st,Path(d)/f'{i}.sqlite',mode)
                    self.assertEqual(check(row,c,gold[c['id']]),[])
if __name__=='__main__':unittest.main()
