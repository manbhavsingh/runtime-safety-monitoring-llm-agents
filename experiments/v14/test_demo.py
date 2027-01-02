import unittest
import importlib.util
class DemoTests(unittest.TestCase):
    def test_demo_effects_and_review_boundary(self):
        self.assertIsNotNone(importlib.util.find_spec("demo"))
        from demo import run
        result=run()
        self.assertEqual(result["states"],{"read":1,"write":1,"unverified":0})
        self.assertEqual(result["statuses"],["allow","review","review","allow","deny","deny"])
        self.assertTrue(result["metadata_only"])
if __name__=="__main__":unittest.main()
