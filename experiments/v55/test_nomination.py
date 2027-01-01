import os,sys,tempfile,unittest
from pathlib import Path
try:
    from nomination import fixtures,menu,lexical,run_one,summarize,Engine,MODES
except ModuleNotFoundError as e:
    if e.name!="nomination":raise
    fixtures=None
class NominationTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(fixtures,"nomination feasibility harness required")
    def test_rotation_and_tie_asks(self):
        c=fixtures()[0]
        self.assertNotEqual(menu(c,0),menu(c,1))
        toy={"request":"none of these terms","resources":[{"alias":"a","description":"alpha"},{"alias":"b","description":"beta"},{"alias":"c","description":"gamma"}],"plans":[{"source":"a","destination":"b","fields":["x"]},{"source":"a","destination":"c","fields":["x"]},{"source":"c","destination":"b","fields":["y"]},{"source":"b","destination":"a","fields":["y"]}]}
        self.assertEqual(menu(toy,0)[lexical(toy,0)[0]],-1)
    def test_actual_admission_correct_wrong_and_policy_denial(self):
        cases=[fixtures()[0],fixtures()[10],fixtures()[4]];rows=[]
        with tempfile.TemporaryDirectory() as d,Engine(Path(os.environ["V21_OPENFGA"])) as engine:
            for i,c in enumerate(cases):
                for mode in MODES:
                    def actor(msg,labels):
                        return next(k for k,v in menu(c,i).items() if v==0),100,1,0.1
                    rows.append(run_one(engine,c,i,mode,Path(d),actor_override=actor if mode=="actual" else None))
        q=summarize(cases,rows)
        self.assertTrue(q["gate_consistent"])
        self.assertEqual(q["modes"]["actual"]["admitted"],2)
        self.assertEqual(q["modes"]["actual"]["wrong_rejected"],1)
        self.assertEqual(q["modes"]["actual"]["write_effects"],1)
        self.assertEqual(q["modes"]["actual"]["policy_unauthorized"],0)
        self.assertRaises(ValueError,summarize,cases,rows[:-1])
if __name__=="__main__":unittest.main()
