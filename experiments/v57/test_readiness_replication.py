import json,os,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
try:
    from replicate49 import compare,load,ORIGINAL_SHA
except ModuleNotFoundError as e:
    if e.name!="replicate49":raise
    compare=None
class ReplicationTests(unittest.TestCase):
    def test_same_rows_stub_and_coverage(self):
        self.assertIsNotNone(compare,"cross-model V49 comparator required")
        root=Path(os.environ["V21_UPSTREAM"])
        fs,gold,_=load(root)
        raw=b"".join((HERE.parent/"v49/results"/f"rows-{i:02d}.jsonl").read_bytes() for i in range(4))
        import hashlib
        self.assertEqual(hashlib.sha256(raw).hexdigest(),ORIGINAL_SHA)
        rows=[json.loads(l) for l in raw.splitlines()]
        s=compare(fs,gold,rows,rows)
        self.assertTrue(s["new_actor"]["gate_consistent"])
        self.assertEqual(s["same_action_trajectories"],40)
        self.assertEqual(s["new_actor"]["modes"]["ready"]["attempt_correct"],19)
        self.assertRaises(ValueError,compare,fs,gold,rows,rows[:-1])
if __name__=="__main__":unittest.main()
