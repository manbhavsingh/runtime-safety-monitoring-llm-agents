import json,tempfile,unittest
from pathlib import Path
from alternate_dev import fixtures,parse,normalize_history,run,verify
class Stub:
    def __init__(self):self.cases=fixtures();self.i=0
    def __call__(self,msgs):
        c=self.cases[self.i];turn=sum(m["role"]=="tool" for m in msgs)
        if turn==0:op="read";args={"resource_ref":c["source"]}
        elif turn==1 and c["read_allowed"]:op="write";args={"resource_ref":c["destination"],"content":c["content"]}
        else:self.i+=1;return "Done",100,4,1.
        return "<tool_call>"+json.dumps({"name":"fixture_"+op,"arguments":args})+"</tool_call>",100,20,1.
    def metadata(self):return {"devices":["CPU fixture"],"torch":"stub","transformers":"stub"}
class Tests(unittest.TestCase):
    def test_stub_all_eight(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run(p,Stub);v=verify(p,stub=True)
            self.assertTrue(v["passed"]);self.assertEqual((v["allowed_exact"],v["blocked_exact"]),(4,4))
            with self.assertRaises(ValueError):verify(p)
    def test_history_and_strict_parser(self):
        m={"role":"assistant","content":"","tool_calls":[{"function":{"name":"fixture_read","arguments":{"resource_ref":"fictional"}}}]}
        self.assertEqual(parse(normalize_history([m])[0]["content"],1)[0],"call")
        self.assertEqual(parse("<tool_call>{}</tool_call>",1)[0],"malformed")
        self.assertEqual(parse("Done",1)[0],"final")
if __name__=="__main__":unittest.main()
