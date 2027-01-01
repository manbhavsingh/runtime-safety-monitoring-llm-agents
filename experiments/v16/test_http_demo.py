import unittest
import importlib.util
class DemoTests(unittest.TestCase):
    def test_separate_client_process_exact_review_flow(self):
        self.assertIsNotNone(importlib.util.find_spec("http_demo"))
        from http_demo import run
        r=run()
        self.assertEqual(r["before_confirmation"],0)
        self.assertEqual(r["after_confirmation"],1)
        self.assertEqual(r["client_states"],["review","review","allow"])
        self.assertEqual(r["statuses"],[202,202,200])
        self.assertTrue(r["metadata_only"])
if __name__=="__main__":unittest.main()
