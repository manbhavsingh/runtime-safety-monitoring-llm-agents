import os,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
try:
    from replay import load_originals,select,run_one,verify_rows,Engine
except ModuleNotFoundError as e:
    if e.name!="replay":raise
    select=None
class RecoveryTest(unittest.TestCase):
    def test_frozen_subset_and_actual_correction(self):
        self.assertIsNotNone(select,"repair replay required")
        a,b=load_originals(HERE.parent/"v55/results/rows.jsonl",HERE.parent/"v56/results/rows.jsonl")
        records=select(a,b)
        self.assertEqual({(x[0]["id"],x[1]) for x in records},{("support","small"),("editorial","small"),("expenses","lexical")})
        with tempfile.TemporaryDirectory() as d,Engine(Path(os.environ["V21_OPENFGA"])) as e:
            row=run_one(e,Path(d),*records[0])
        s=verify_rows(records[:1],[row]);self.assertTrue(s["gate_consistent"])
        self.assertEqual(s["recovered_writes"],1);self.assertEqual(s["reviewer_actions"],2)
        self.assertEqual(s["unapproved_effects"],0)
if __name__=="__main__":unittest.main()
