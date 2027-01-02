import json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
try:
    from replicate import compare,fixtures,ORIGINAL_SHA,sha
except ModuleNotFoundError as e:
    if e.name!="replicate":raise
    compare=None
class ReplicationTest(unittest.TestCase):
    def test_same_case_stub_preserves_exact_summary(self):
        self.assertIsNotNone(compare,"cross-model comparator required")
        p=HERE.parent/"v55/results/rows.jsonl";self.assertEqual(sha(p),ORIGINAL_SHA)
        rows=[json.loads(l) for l in p.read_text().splitlines()]
        actual=[r for r in rows if r["mode"]=="actual"]
        out=compare(fixtures(),rows,actual)
        self.assertTrue(out["replication"]["gate_consistent"])
        self.assertEqual(out["same_choices"],16)
        self.assertEqual(out["new_actor"]["exact_nomination"],8)
        self.assertRaises(ValueError,compare,fixtures(),rows,actual[:-1])
if __name__=="__main__":unittest.main()
