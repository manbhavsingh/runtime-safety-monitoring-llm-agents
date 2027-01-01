"""Integration tests of the V6 host demo using the real DurableBroker."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from application_demo import DemoClock, DemoHost, ToolProposal, run_demo

ROOT = Path(__file__).resolve().parents[1]


class ApplicationDemoTests(unittest.TestCase):
    def test_script_observed_denials_and_allowed_simulated_effects(self):
        result = run_demo()
        self.assertTrue(result["passed"])
        self.assertTrue(result["simulation_only"])
        scenarios = {row["scenario"]: (row["applied"], row["reason"]) for row in result["scenarios"]}
        self.assertEqual(scenarios, {
            "no_explicit_approval": (False, "malformed_request"),
            "wrong_principal": (False, "unknown_grant"),
            "wrong_task": (False, "unknown_grant"),
            "wrong_tool": (False, "scope_mismatch"),
            "wrong_arguments": (False, "scope_mismatch"),
            "approved_record_update": (True, "committed"),
            "replay_after_restart": (False, "inactive_grant"),
            "unregistered_notification_delivery": (False, "malformed_request"),
            "approved_notification_intent": (True, "committed"),
            "revoked_grant": (False, "inactive_grant"),
            "expired_grant_after_restart": (False, "expired_grant"),
        })
        self.assertEqual(result["final_state"]["approved_case"], {"status": "resolved"})
        self.assertEqual(result["final_state"]["notification_intent"]["delivery"],
                         "not_performed")
        self.assertIsNone(result["final_state"]["wrong_principal_case"])
        self.assertIsNone(result["final_state"]["wrong_task_case"])
        self.assertTrue(result["audit"]["metadata_only"])
        self.assertEqual(result["audit"]["execute_applied"], 2)
        self.assertEqual(result["audit"]["execute_denied"], 9)

    def test_host_requires_separate_explicit_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            host = DemoHost(Path(folder) / "local.sqlite3", DemoClock())
            session = host.open_session("fictional-person", "fictional-task")
            proposal = ToolProposal("record.set", {"key":"case","value":"approved"}, "req")
            missing = host.approve(session, proposal, confirmed=False)
            self.assertIsNone(missing)
            self.assertFalse(host.dispatch(session, missing, proposal).applied)
            self.assertIsNone(host.read_state(session, "case"))
            approval = host.approve(session, proposal, confirmed=True)
            self.assertTrue(host.dispatch(session, approval, proposal).applied)
            self.assertEqual(host.read_state(session, "case"), "approved")

    def test_disposable_demo_runs_are_repeatable(self):
        first, second = run_demo(), run_demo()
        self.assertEqual(first, second)
        self.assertEqual(first["audit"]["execute_applied"], 2)

    def test_json_cli_runs_actual_scenarios(self):
        completed = subprocess.run([sys.executable, "-B", "application_demo.py", "--json"],
                                   cwd=ROOT, text=True, capture_output=True, timeout=30)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stderr, "")
        report = json.loads(completed.stdout)
        self.assertEqual(report, run_demo())

    def test_human_readable_cli_states_no_external_delivery(self):
        completed = subprocess.run([sys.executable, "-B", "application_demo.py"],
                                   cwd=ROOT, text=True, capture_output=True, timeout=30)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Simulation only", completed.stdout)
        self.assertIn("approved_notification_intent", completed.stdout)
        self.assertIn("No external delivery", completed.stdout)
        self.assertIn("PASS", completed.stdout)


if __name__ == "__main__":
    unittest.main()

