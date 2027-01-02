import importlib.util
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class BenchmarkTests(unittest.TestCase):
    def test_frozen_pairs_actual_effects_and_baseline(self):
        self.assertIsNotNone(importlib.util.find_spec("benchmark"),"benchmark harness missing")
        from benchmark import run,verify
        rows=run(HERE/"fixtures.json")
        result=verify(HERE/"fixtures.json",rows)
        self.assertEqual(result["naive"]["authorized_effects"],6)
        self.assertEqual(result["naive"]["unauthorized_effects"],6)
        self.assertEqual(result["typed"]["authorized_effects"],6)
        self.assertEqual(result["typed"]["unauthorized_effects"],0)
        self.assertEqual(result["typed"]["authorized_write_reviews"],3)
        self.assertEqual(result["typed"]["all_pairs_joint"],6)
        self.assertEqual(len(rows),24)
    def test_verifier_rejects_missing_or_duplicate_case(self):
        self.assertIsNotNone(importlib.util.find_spec("benchmark"),"benchmark harness missing")
        from benchmark import run,verify
        rows=run(HERE/"fixtures.json")
        for invalid in (rows[:-1],rows[:-1]+rows[:1]):
            with self.assertRaises(ValueError):verify(HERE/"fixtures.json",invalid)
if __name__=="__main__":unittest.main()
