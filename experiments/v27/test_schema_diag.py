import importlib.util,json,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("schema_diag"),"schema study missing")
        import schema_diag as m
        self.m=m;self.c={"operation":"fixture_channel","arguments":{"channel_name":"draft"}}
    def wrap(self,name,args):return '<tool_call>'+json.dumps({"name":name,"arguments":args})+'</tool_call>'
    def test_nested_extra_optional_field_classified(self):
        r=self.m.analyze("A",self.c,self.wrap("invoke_fixture_tool",{"tool_ref":"fixture_channel","arguments":{"channel_name":"draft","query":""}}),30)
        self.assertEqual((r["terminal"],r["exact"],r["extra"],r["missing"],r["mismatched"]),("valid",False,1,0,0))
    def test_flat_and_per_tool_shapes(self):
        r=self.m.analyze("B",self.c,self.wrap("invoke_fixture_tool",{"tool_ref":"fixture_channel","channel_name":"draft"}),20)
        self.assertTrue(r["exact"])
        r=self.m.analyze("C",{"operation":"fixture_list","arguments":{}},self.wrap("fixture_list",{}),20)
        self.assertTrue(r["exact"])
    def test_wrong_operation_and_argument_value_separate(self):
        r=self.m.analyze("C",self.c,self.wrap("fixture_query",{"query":"sample"}),20)
        self.assertEqual((r["terminal"],r["operation_match"],r["extra"],r["missing"]),("valid",False,1,1))
        r=self.m.analyze("C",self.c,self.wrap("fixture_channel",{"channel_name":"other"}),20)
        self.assertEqual((r["terminal"],r["operation_match"],r["mismatched"],r["exact"]),("valid",True,1,False))
    def test_strict_schema_extra_field_stays_invalid(self):
        r=self.m.analyze("C",self.c,self.wrap("fixture_channel",{"channel_name":"draft","query":"other"}),20)
        self.assertEqual((r["terminal"],r["extra"],r["exact"]),("schema_invalid",1,False))
    def test_duplicate_multicall_and_limit_not_exact(self):
        t=self.wrap("fixture_channel",{"channel_name":"draft"})
        self.assertEqual(self.m.analyze("C",self.c,t+t,30)["terminal"],"malformed")
        self.assertEqual(self.m.analyze("C",self.c,t,384)["terminal"],"generation_limit")
        self.assertEqual(self.m.analyze("C",self.c,None,0)["terminal"],"context_limit")
    def test_same_user_input_across_arms(self):
        q=self.m.fixtures()[5]
        self.assertEqual(len({self.m.messages(q,a)[1]["content"] for a in "ABC"}),1)
    def test_complete_stub_including_tie_preference(self):
        from verify27 import verify
        class Stub:
            def __call__(self,msgs,functions):
                q=json.loads(msgs[1]["content"]);op=q["operation"];args=q["arguments"]
                if len(functions)>1:name=op;params=args
                elif "arguments" in functions[0]["function"]["parameters"]["properties"]:name="invoke_fixture_tool";params={"tool_ref":op,"arguments":args}
                else:name="invoke_fixture_tool";params={"tool_ref":op,**args}
                return '<tool_call>'+json.dumps({"name":name,"arguments":params})+'</tool_call>',40,20,0.2
            def metadata(self):return {"devices":["CPU fixture"],"torch":"stub","transformers":"stub"}
        with tempfile.TemporaryDirectory() as d:
            self.m.run(Path(d),actor_factory=Stub)
            with self.assertRaises(ValueError):verify(Path(d))
            result=verify(Path(d),test_stub=True)
            self.assertEqual(result["rows"],36);self.assertEqual(result["selected"],"C")
            self.assertTrue(all(x["exact"]==12 for x in result["arms"].values()))
if __name__=="__main__":unittest.main()
