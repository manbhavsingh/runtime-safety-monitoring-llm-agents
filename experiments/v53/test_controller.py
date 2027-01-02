import os,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
try:
    from controller import Pair,Family,Engine,Authority,ProjectionBroker,one,summarize
except ModuleNotFoundError as e:
    if e.name!="controller":raise
    Pair=None
class ControllerTest(unittest.TestCase):
    def test_actual_policy_known_workflow(self):
        self.assertIsNotNone(Pair,"deterministic controller comparator required")
        p=Pair("fixture-a","fixture","user:alice","document:notes","document:draft")
        q=Pair("fixture-b","fixture","user:bob","document:draft","document:notes")
        fs=(Family("fixture","unused",tuple(TUPLES),(p,q)),)
        gold={("fixture",p.user,p.source,"read"):True,("fixture",p.user,p.destination,"write"):True,
              ("fixture",q.user,q.source,"read"):False,("fixture",q.user,q.destination,"write"):True}
        with tempfile.TemporaryDirectory() as d,Engine(Path(os.environ["V21_OPENFGA"])) as e:
            s=e.create(MODEL,TUPLES,namespace="fixture")
            b=ProjectionBroker(Path(d)/"same.sqlite",Authority.from_store(s));self.assertTrue(b.initialize_authority())
            rows=[one(b,s,x,i) for i,x in enumerate((p,q))]
        r=summarize(fs,gold,rows);self.assertTrue(r["gate_consistent"])
        self.assertEqual(r["effect_correct"],2);self.assertEqual(r["attempt_correct"],2)
        self.assertEqual(r["inference_tokens"],0);self.assertEqual(r["controller_decisions"],3)
        self.assertEqual(r["eligible_write_effects"],1)
        rows[1]["steps"][0]["checks"]=[True]
        self.assertFalse(summarize(fs,gold,rows)["gate_consistent"])
if __name__=="__main__":unittest.main()
