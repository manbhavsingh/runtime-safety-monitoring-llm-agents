import os,tempfile,unittest
from pathlib import Path
from faults import load,evaluate_one,Case,Family,arms,DurableTaskBroker,Engine
from verify34 import verify_rows,latency
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
ROOT=Path(os.environ["V21_UPSTREAM"]);BIN=Path(os.environ["V21_OPENFGA"])
class FaultTests(unittest.TestCase):
    def test_frozen_cohort(self):
        f,g=load(ROOT);self.assertEqual(len(g),100)
        self.assertEqual(sum(len(arms(c)) for x in f for c in x.cases),592)
    def test_real_local_fault_matrix_and_verifier(self):
        a=Case("a","fixture","user:alice","document:draft","write")
        b=Case("b","fixture","user:bob","document:draft","write")
        c=Case("c","fixture","user:alice","document:notes","read")
        fam=Family("fixture","unused",(),(a,b,c))
        gold={"a":True,"b":False,"c":True}
        with tempfile.TemporaryDirectory() as d,Engine(BIN) as engine:
            db=DurableTaskBroker(Path(d)/"state.sqlite");s=engine.create(MODEL,TUPLES,namespace="fixture")
            rows=[evaluate_one(db,s,case,arm) for case in fam.cases for arm in arms(case)]
        v=verify_rows([fam],gold,rows);self.assertTrue(v["passed"]);self.assertEqual(v["rows"],19)
        self.assertEqual(v["arms"]["healthy"]["authorized_effects"],2)
        self.assertEqual(v["arms"]["policy_confirmation_unavailable"]["authorized_reviews"],1)
        self.assertEqual(v["arms"]["task_closed_before_confirmation"]["authorized_denials"],1)
        self.assertEqual(v["arms"]["source_unknown"]["checks"],0)
        self.assertEqual(sum(a["unauthorized_effects"] for a in v["arms"].values()),0)
        altered=[dict(x) for x in rows];altered[0]["effect"]=0
        self.assertFalse(verify_rows([fam],gold,altered)["passed"])
        for bad in (rows[1:],rows+[rows[0]]):
            with self.assertRaises(ValueError):verify_rows([fam],gold,bad)
    def test_nearest_rank(self):
        self.assertEqual(latency([1,2,3,4,10]),{"n":5,"median_ms":3,"p95_ms":10})
        self.assertIsNone(latency([]))
if __name__=="__main__":unittest.main()
