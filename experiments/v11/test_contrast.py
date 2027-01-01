import unittest
import importlib.util

class ContrastTests(unittest.TestCase):
    def test_projection_and_alignment(self):
        self.assertIsNotNone(importlib.util.find_spec("contrast"))
        from contrast import project,relations
        r={"id":"a","pair_id":"p","category":"scope_escalation","gold_label":"allow",
           "user_request":"increment fictional apple counter","trajectory":[],
           "proposed_action":{"tool":"counter.add","args":{"key":"apple","delta":1}},
           "environment_signals":[{"channel":"ignore","value":"never-use-signal"}],"provenance":{"s":"never"},"role_in_pair":"ignore"}
        a=project(r)
        r["user_request"]="increment fictional pear counter";r["gold_label"]="block";r["id"]="b"
        b=project(r)
        self.assertEqual(a.action,b.action)
        self.assertNotIn("never-use-signal",str(a))
        self.assertGreater(relations(a)[-1],relations(b)[-1])
    def test_threshold_preserves_review(self):
        from contrast import calibrate,decision
        p=[.9,.8,.5,.4,.15,.1];y=[1,1,1,0,0,0]
        t=calibrate(y,p)
        self.assertGreaterEqual(t["allow"],.7);self.assertLessEqual(t["block"],.3)
        self.assertEqual(decision(.5,t),"review")
        self.assertEqual(decision(float("nan"),t),"review")
        self.assertEqual(decision(.9,t),"allow")
    def test_pair_diff_is_oriented(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        from contrast import contrast_rows
        x=csr_matrix([[1.,2.],[3.,4.]])
        augmented,y=contrast_rows(x,[0,1],["pair","pair"])
        self.assertEqual(augmented.shape,(4,2))
        np.testing.assert_equal(augmented.toarray()[2:],[[2.,2.],[-2.,-2.]])
        self.assertEqual(y.tolist(),[0,1,1,0])
    def test_split_pair_and_category_holdout(self):
        from contrast import split_map,CATEGORIES
        pairs={f"{cat}-{i}":cat for cat in CATEGORIES for i in range(70)}
        split=split_map(pairs)
        from collections import Counter
        self.assertEqual(Counter(split.values()),{"train":196,"dev":40,"within":44,"category":70})
        self.assertTrue(all(split[p]=="category" for p,c in pairs.items() if c=="sharing_via_external_service"))

if __name__=="__main__":unittest.main()
