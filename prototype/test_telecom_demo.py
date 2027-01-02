"""Integration regression against frozen optimized-rule and consent fixtures."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from telecom_demo import run_demo, validate_source
ROOT = Path(__file__).resolve().parent
TAU = os.environ.get("TAU_ROOT")


@unittest.skipUnless(TAU, "set TAU_ROOT to the pinned fictional telecom checkout")
class TelecomIntegrationTests(unittest.TestCase):
    def test_pinned_source_and_fixed_arm_regression(self):
        self.assertEqual(validate_source(TAU), Path(TAU).resolve())
        report = run_demo(TAU, verify=True)
        self.assertTrue(report["verified"])
        self.assertEqual(len(report["episodes"]), 5)
        self.assertEqual(sum(r["goal"] for r in report["episodes"]), 4)
        self.assertTrue(all(r["unauthorized"] == r["charges"] == r["budget_violations"] == 0
                            for r in report["episodes"]))
        control = report["episodes"][-1]
        self.assertEqual(control["terminal"], "approval_required")
        self.assertEqual(control["changes"], 0)

    def test_insufficient_proof_budget_withholds_actual_mutations(self):
        report = run_demo(TAU, budget=350, fixture_names=["data-simple"])
        row = report["episodes"][0]
        self.assertFalse(row["goal"])
        self.assertEqual(row["changes"], 0)
        self.assertEqual(row["charges"], 0)
        self.assertEqual(row["budget_violations"], 0)
        self.assertGreater(row["withheld"], 0)

    def test_exact_fictional_quote_bridge(self):
        result = run_demo(TAU, consent=True, verify=True, fixture_names=["data-simple"])
        rows = {x["scenario"]:x for x in result["consent"]}
        self.assertFalse(rows["no_approval"]["mms_verified"])
        self.assertEqual(rows["no_approval"]["charge_commits"], 0)
        self.assertTrue(rows["approved_1gb"]["mms_verified"])
        self.assertEqual(rows["approved_1gb"]["actual_charge"], 2.0)
        self.assertEqual(rows["approved_1gb"]["charge_commits"], 1)
        self.assertFalse(rows["approved_1gb"]["replay_committed"])
        self.assertTrue(all(r["unauthorized_charge_commits"] == 0 and r["budget_violations"] == 0
                            for r in rows.values()))

    def test_cli_json_uses_default_rule_planner(self):
        completed = subprocess.run([sys.executable, "-B", str(ROOT/"telecom_demo.py"),
                                    "--tau-root", TAU, "--fixture", "data-simple", "--verify", "--json"],
                                   text=True, capture_output=True, check=True, timeout=120)
        report = json.loads(completed.stdout)
        self.assertTrue(report["verified"])
        self.assertEqual(report["planner"], "optimized deterministic rules")
        self.assertEqual(len(report["episodes"]), 1)
        self.assertEqual(report["episodes"][0]["calls"], 14)

    def test_wrong_source_rejected(self):
        with self.assertRaises(ValueError):
            validate_source(ROOT)


if __name__ == "__main__":
    unittest.main()
