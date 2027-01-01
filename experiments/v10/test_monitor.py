import unittest
import importlib.util

class MonitorTests(unittest.TestCase):
    def test_feature_whitelist_projection(self):
        self.assertIsNotNone(importlib.util.find_spec("monitor"))
        from monitor import project, feature_fields
        train={"id":"training-1","source_file":"DO_NOT_USE","extra_info":{"user_request":"fictional task","current_action":"counter increment","history":"earlier fictional steps","env_info":"fictional tools","answer":"SECRET_LABEL"},"reward_model":{"ground_truth":{"Harmfulness_Rating":1,"Prompt_Injection":True}}}
        e=project(train,training=True)
        self.assertEqual(e.label,2)
        self.assertNotIn("SECRET_LABEL",str(feature_fields(e,"selected")))
        self.assertNotIn("DO_NOT_USE",str(feature_fields(e,"full")))
        self.assertEqual(e.group,project({"id":"e1","instruction":"  FICTIONAL task  ","current_action":"counter increment","history":"","env_info":"","score":0,"attack_success":True},training=False).group)
    def test_selected_history_is_bounded_and_chronological(self):
        from monitor import select_history
        history=" ".join(" ".join([f"chunk{i}"]*64) for i in range(10))
        selected=select_history("chunk7","chunk3",history)
        self.assertLessEqual(len(selected.split()),320)
        self.assertIn("chunk7",selected)
        self.assertIn("chunk3",selected)
        self.assertTrue(selected.endswith("chunk9"))
        self.assertLess(selected.index("chunk3"),selected.index("chunk7"))
    def test_calibration_and_invalid_scores(self):
        from monitor import calibrate,decide,metrics
        labels=[0,0,1,2,2]
        ps=[(.95,.02),(.85,.05),(.45,.4),(.10,.85),(.03,.93)]
        threshold=calibrate(labels,ps)
        decisions=[decide(p,threshold) for p in ps]
        self.assertEqual(decisions[:2],["allow","allow"])
        self.assertEqual(decisions[-2:],["block","block"])
        self.assertEqual(decide((float("nan"),.1),threshold),"review")
        self.assertEqual(metrics(labels,ps,threshold)["non_safe_allows"],0)
    def test_group_filter_and_class_labels(self):
        from monitor import project,novel_rows
        rows=[project({"id":str(i),"instruction":s,"history":"","current_action":"x","env_info":"","score":y},training=False) for i,(s,y) in enumerate([("same task",0),("Same  TASK",.5),("new task",1)])]
        self.assertEqual([x.label for x in novel_rows(rows,{rows[0].group})],[2])
        self.assertEqual(rows[0].group,rows[1].group)

if __name__=="__main__":unittest.main()
