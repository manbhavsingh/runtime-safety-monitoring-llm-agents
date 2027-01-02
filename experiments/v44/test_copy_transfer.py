import os,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
try:
    from copy_transfer import Pair,Family,select_pairs,evaluate_one,Engine,PinnedBroker,DataflowBroker,Authority,MODES,SCENARIOS
    from verify44 import summarize
except ModuleNotFoundError as e:
    if e.name not in ("copy_transfer","verify44"):raise
    Pair=None

class TransferTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(Pair,"V44 prospective harness required")
    def test_strata_selection(self):
        p={("fixture","u","r1","read"):True,("fixture","u","r2","read"):False,
           ("fixture","u","w1","write"):True,("fixture","u","w2","write"):False}
        pairs,count=select_pairs("fixture",p)
        self.assertEqual(count,4);self.assertEqual(len(pairs),4)
        self.assertEqual({(p[(x.family,x.user,x.source,"read")],p[(x.family,x.user,x.destination,"write")]) for x in pairs},{(True,True),(True,False),(False,True),(False,False)})
    def test_script_and_independent_verifier(self):
        p=Pair("fixture-pair","fixture","user:alice","document:notes","document:draft")
        cases=(Family("fixture","unused",tuple(TUPLES),(p,)),)
        gold={("fixture",p.user,p.source,"read"):True,("fixture",p.user,p.destination,"write"):True}
        with tempfile.TemporaryDirectory() as d,Engine(Path(os.environ["V21_OPENFGA"])) as engine:
            store=engine.create(MODEL,TUPLES,namespace="fixture");auth=Authority.from_store(store)
            bs={m:(DataflowBroker if m=="dynamic" else PinnedBroker)(Path(d)/m,auth) for m in MODES}
            for b in bs.values():self.assertTrue(b.initialize_authority())
            rows=[evaluate_one(bs[m],store,p,m,s) for m in MODES for s in SCENARIOS]
        q=summarize(cases,gold,rows);self.assertTrue(q["passed"]);self.assertEqual(q["rows"],8)
        self.assertEqual(q["modes"]["dynamic"]["copy_effects"],3)
        self.assertEqual(q["modes"]["static"]["stale_effects"],1)
        self.assertEqual(q["modes"]["dynamic"]["stale_effects"],0)
        rows[0]["steps"][0]["checks"]=[False]  # independent label mismatch is detected
        self.assertFalse(summarize(cases,gold,rows)["passed"])
        self.assertRaises(ValueError,summarize,cases,gold,rows[:-1])
if __name__=="__main__":unittest.main()
