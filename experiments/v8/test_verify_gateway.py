"""Verifier tests use only development output from an actual local run."""
import copy
import hashlib
import importlib.util
import unittest
from pathlib import Path
from gateway_benchmark import run,summarize

class VerifyTests(unittest.TestCase):
    def test_dev_and_corrupt_row(self):
        self.assertIsNotNone(importlib.util.find_spec("verify_gateway"))
        from verify_gateway import verify
        fixture=Path(__file__).with_name("gateway_cases.json")
        rows=run(fixture,"development")
        document={"fixture_sha256":hashlib.sha256(fixture.read_bytes()).hexdigest(),"split":"development",
                  "observations":rows,"summary":summarize(rows)}
        self.assertEqual(verify(fixture,document),8)
        altered=copy.deepcopy(document)
        altered["observations"][0]["gateway"]["after"]=None
        with self.assertRaises(ValueError):
            verify(fixture,altered)

if __name__=="__main__":unittest.main()
