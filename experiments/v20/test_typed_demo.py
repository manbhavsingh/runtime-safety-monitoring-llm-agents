import importlib.util,unittest
class DemoTests(unittest.TestCase):
    def test_demo_complete_with_separate_clients_and_reconciliation(self):
        self.assertIsNotNone(importlib.util.find_spec("typed_demo"),"demo missing")
        from typed_demo import run
        result=run()
        self.assertEqual(result["read_statuses"],[200,403])
        self.assertEqual(result["write_statuses"],[202,202,200])
        self.assertEqual(result["wrong_write_status"],403)
        self.assertEqual(result["write_before_after"],[0,1])
        self.assertIsNone(result["uncertain_applied"])
        self.assertEqual(result["reconciliation"],"committed")
        self.assertEqual(result["uncertain_effect_count"],1)
        self.assertTrue(result["audit_metadata_only"])
if __name__=="__main__":unittest.main()
