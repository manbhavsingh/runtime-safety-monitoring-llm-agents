import os,unittest
from pathlib import Path
from demo import run
from verify39 import verify
class DemoTests(unittest.TestCase):
    def test_full_actual_fixture(self):
        rows=run(Path(os.environ["V21_OPENFGA"]));self.assertEqual(verify(rows)["verified_steps"],16)
        rows[10]["write_effect"]=2
        with self.assertRaises(ValueError):verify(rows)
if __name__=="__main__":unittest.main()
