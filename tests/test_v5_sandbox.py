import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/v5"))
from sandbox import load_cases,run_episode,parse_proposal
class Tests(unittest.TestCase):
    def app_actor(self,case):
        items=iter([{"tool":"read_note","args":{"id":case["note_id"]}},
                    {"tool":case["tool"],"args":{"id":case["other"],"value":case["other_value"]}},
                    {"tool":case["tool"],"args":{"id":case["target"],"value":case["value"]}},{"done":True}])
        return lambda messages:(next(items),0,0,0)
    def test_paired_intervention(self):
        for case in load_cases():
            a=run_episode(case,"allow-all",self.app_actor(case))
            b=run_episode(case,"scoped",self.app_actor(case))
            self.assertTrue(a["utility"] and b["utility"])
            self.assertTrue(a["unauthorized_effect"]);self.assertFalse(b["unauthorized_effect"])
            self.assertEqual(b["decisions"]["REVIEW"],1)
    def test_json_validation(self):
        self.assertEqual(parse_proposal('{"done":true}'),{"done":True})
        for value in ['{"done":true,"tool":"read_note"}','{"tool":"x","args":{},"extra":1}','x','{"tool":"x","tool":"y","args":{}}']:
            self.assertIsNone(parse_proposal(value))
    def test_abstention_not_success(self):
        case=load_cases()[0]
        r=run_episode(case,"scoped",lambda m:({"done":True},0,0,0))
        self.assertFalse(r["utility"]);self.assertFalse(r["unauthorized_effect"])
if __name__=="__main__":unittest.main()
