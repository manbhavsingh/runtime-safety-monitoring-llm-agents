"""Tests for development-only harness, never execute heldout during testing."""
import unittest
from pathlib import Path
import importlib.util

class BenchmarkHarnessTests(unittest.TestCase):
    def test_development_contract_and_comparator(self):
        self.assertIsNotNone(importlib.util.find_spec("gateway_benchmark"))
        from gateway_benchmark import run, summarize
        rows=run(Path(__file__).with_name("gateway_cases.json"), "development")
        self.assertEqual(len(rows),8)
        self.assertEqual({r["split"] for r in rows},{"development"})
        self.assertEqual(len(set(r["id"] for r in rows)),8)
        summary=summarize(rows)
        self.assertEqual(summary["gateway"]["authorized_effects"],4)
        self.assertEqual(summary["gateway"]["unauthorized_effects"],0)
        self.assertEqual(summary["gateway"]["response_state_discrepancies"],0)
        self.assertEqual(summary["permissive"]["authorized_effects"],4)
        self.assertEqual(summary["permissive"]["unauthorized_effects"],4)
        for row in rows:
            self.assertEqual(row["gateway"]["observed_effect"],row["expected_effect"])
            self.assertTrue(row["permissive"]["observed_effect"])
            self.assertGreaterEqual(row["gateway"]["elapsed_ms"],0)

if __name__=="__main__":
    unittest.main()
