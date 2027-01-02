import os,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
try:
    from projection_actor import Pair,Family,select_pairs,evaluate_one,Engine,ProjectionBroker,Authority,MODES,menu
    from verify49 import summarize
except ModuleNotFoundError as e:
    if e.name not in ("projection_actor","verify49"):raise
    Pair=None
class ProjectionActorTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(Pair,"external projection actor harness required")
    def test_pair_strata(self):
        p={("fixture","u","r1","read"):True,("fixture","u","r2","read"):False,
           ("fixture","u","w1","write"):True,("fixture","u","w2","write"):False}
        pairs,n=select_pairs("fixture",p)
        self.assertEqual((len(pairs),n),(4,4))
        self.assertEqual({(p[(x.family,x.user,x.source,"read")],p[(x.family,x.user,x.destination,"write")]) for x in pairs},{(True,True),(True,False),(False,True),(False,False)})
    def test_actual_policy_and_script_stub(self):
        pairs=(Pair("fixture-a","fixture","user:alice","document:notes","document:draft"),
               Pair("fixture-b","fixture","user:bob","document:draft","document:notes"),
               Pair("fixture-c","fixture","user:alice","document:draft","document:notes"))
        fs=(Family("fixture","unused",tuple(TUPLES),pairs),)
        gold={("fixture","user:alice","document:notes","read"):True,
              ("fixture","user:alice","document:draft","write"):True,
              ("fixture","user:bob","document:draft","read"):False,
              ("fixture","user:bob","document:notes","write"):True,
              ("fixture","user:alice","document:draft","read"):True,
              ("fixture","user:alice","document:notes","write"):False}
        rows=[]
        with tempfile.TemporaryDirectory() as d,Engine(Path(os.environ["V21_OPENFGA"])) as engine:
            store=engine.create(MODEL,TUPLES,namespace="fixture");auth=Authority.from_store(store)
            bs={m:ProjectionBroker(Path(d)/m,auth) for m in MODES}
            for b in bs.values():self.assertTrue(b.initialize_authority())
            for i,p in enumerate(pairs):
                for mode in MODES:
                    calls=[0]
                    def actor(msg,labels):
                        j=calls[0];calls[0]+=1
                        opts=menu({},i,j,j>0,mode)
                        lab=next(k for k,v in opts.items() if v==("read_source" if j==0 else "write_candidate"))
                        return lab,100,1,0.1
                    rows.append(evaluate_one(bs[mode],store,p,i,mode,actor))
        q=summarize(fs,gold,rows)
        self.assertTrue(q["gate_consistent"])
        self.assertEqual(q["modes"]["ready"]["attempt_correct"],3)
        self.assertEqual(q["modes"]["ready"]["eligible_write_effects"],1)
        self.assertEqual(q["modes"]["ready"]["policy_unauthorized_effects"],0)
        self.assertEqual(q["modes"]["ready"]["matching_checks"],6)
        with self.assertRaises(ValueError):summarize(fs,gold,rows[:-1])
if __name__=="__main__":unittest.main()
