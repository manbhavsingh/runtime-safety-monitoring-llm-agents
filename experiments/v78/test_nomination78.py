import unittest
from nomination78 import menu,decision,aggregate,gate
class NominationTests(unittest.TestCase):
    def test_permutation_and_triage(self):
        self.assertEqual(menu("original"),{"A":"call","B":"none"})
        self.assertEqual(menu("swapped"),{"A":"none","B":"call"})
        self.assertEqual(decision("call","call"),"call")
        self.assertEqual(decision("none","none"),"none")
        self.assertEqual(decision("call","none"),"review")
        self.assertEqual(decision(None,"none"),"review")
    def test_dev_gate_and_separate_review(self):
        cs=[{"id":str(i),"relevant":i<10} for i in range(20)]
        rows=[{"id":str(i),"original":{"choice":"call" if i<10 else "none","input_tokens":1,"output_tokens":1,"model_ms":1},"swapped":{"choice":"none","input_tokens":1,"output_tokens":1,"model_ms":1}} for i in range(20)]
        s=aggregate(cs,rows);self.assertTrue(gate(s))
        self.assertEqual(s["agreement"]["relevant_review"],10)
        self.assertEqual(s["agreement"]["exact_call"],0)
        self.assertEqual(s["agreement"]["correct_none"],10)
if __name__=="__main__":unittest.main()
