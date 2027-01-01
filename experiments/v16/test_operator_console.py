import importlib.util
import unittest
class ConsoleTests(unittest.TestCase):
    def test_confirmation_does_not_supply_missing_authorization(self):
        self.assertIsNotNone(importlib.util.find_spec("operator_console"))
        from operator_console import exercise
        shown=[]
        def approve(p):shown.append(p);return True
        scoped=exercise("scope_present",approve)
        missing=exercise("missing_scope",approve)
        self.assertEqual(scoped["state_after"],1)
        self.assertEqual(missing["state_after"],0)
        self.assertEqual(missing["final_status"],"review")
        self.assertEqual(shown[0],shown[1])
    def test_operator_declines_no_effect(self):
        from operator_console import exercise
        r=exercise("scope_present",lambda _:False)
        self.assertEqual(r["state_after"],0)
        self.assertFalse(r["operator_confirmed"])
        self.assertTrue(r["session_closed"])

if __name__=="__main__":unittest.main()
