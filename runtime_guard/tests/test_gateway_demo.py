"""Drive the runnable V8 demo through its actual command-line entry point."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest


class DemoTests(unittest.TestCase):
    def run_cli(self, *args):
        self.assertIsNotNone(importlib.util.find_spec("gateway_demo"), "V8 demo not implemented")
        root=Path(__file__).resolve().parents[1]
        return subprocess.run([sys.executable,"-B",str(root/"gateway_demo.py"),*args],
                              check=True,capture_output=True,text=True,timeout=30)

    def test_cli_json_has_real_effect_and_denials(self):
        result=json.loads(self.run_cli("--json").stdout)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["final_counter"],2)
        self.assertEqual(result["applied_count"],2)
        self.assertEqual(result["denied_count"],8)
        self.assertEqual(len(result["observations"]),10)
        self.assertEqual(result["audit_applied"],2)
        self.assertTrue(result["metadata_only"])

    def test_cli_repeat_and_human_output(self):
        one=json.loads(self.run_cli("--json").stdout)
        two=json.loads(self.run_cli("--json").stdout)
        self.assertEqual(one,two)
        self.assertIn("PASS", self.run_cli().stdout)

if __name__=="__main__":unittest.main()
