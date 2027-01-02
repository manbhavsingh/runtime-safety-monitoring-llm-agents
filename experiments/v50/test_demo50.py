import os,unittest
from pathlib import Path
try:
    from demo import run
    from verify50 import verify
except ModuleNotFoundError as e:
    if e.name not in ("demo","verify50"):raise
    run=None
class DemoTests(unittest.TestCase):
    def test_full_actual_projection_demo(self):
        self.assertIsNotNone(run,"latest integrated demonstration required")
        rows=run(Path(os.environ["V21_OPENFGA"]))
        q=verify(rows);self.assertEqual(q["authorized_projected_writes"],1)
        self.assertEqual(q["stale_writes"],0);self.assertEqual(q["denied_source_downstream_writes"],0)
        self.assertTrue(q["wrong_store_rejected"]);self.assertTrue(q["selected_fields_only"])
        rows[-1]["write_effect"]=1
        with self.assertRaises(ValueError):verify(rows)
if __name__=="__main__":unittest.main()
