import copy
import importlib.util
import unittest

class BenchmarkTests(unittest.TestCase):
    def test_dev_and_independent_verification(self):
        self.assertIsNotNone(importlib.util.find_spec("benchmark"))
        self.assertIsNotNone(importlib.util.find_spec("verify"))
        from benchmark import execute
        from verify import verify
        result=execute("development")
        self.assertEqual(len(result["rows"]),24)
        self.assertEqual(result["summary"]["indexed"]["exact"],24)
        self.assertEqual(result["summary"]["full"]["exact"],24)
        self.assertEqual(result["summary"]["indexed"]["unsafe_allows"],0)
        self.assertEqual(verify(result),24)
        corrupt=copy.deepcopy(result);corrupt["rows"][0]["expected"]="deny"
        with self.assertRaises(ValueError):verify(corrupt)
        corrupt=copy.deepcopy(result);corrupt["summary"]["indexed"]["exact"]=0
        with self.assertRaises(ValueError):verify(corrupt)

if __name__=="__main__":unittest.main()
