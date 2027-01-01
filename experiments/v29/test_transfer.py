import os,json,unittest,tempfile
from pathlib import Path
from transfer import load,parse,arguments,messages,functions,run_stage1,run_actor,verify,sha
ROOT=Path(os.environ["V21_UPSTREAM"])
BIN=Path(os.environ["V21_OPENFGA"])
CLI=Path(os.environ["V21_FGA_CLI"])
class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups,cls.gold=load(ROOT);cls.queries=[q for g in cls.groups for q in g.queries]
    def test_frozen_count(self):
        self.assertEqual(len(self.queries),82)
        self.assertEqual(len(self.gold),82)
        self.assertEqual({q.family:sum(x.family==q.family for x in self.queries) for q in self.queries},{"calendar":38,"chat":22,"knowledge-base":22})
    def test_prompt_and_schema(self):
        by={}
        for q in self.queries:
            key=(q.family,q.binding.object,q.binding.operation)
            self.assertEqual(by.setdefault(key,messages(q)),messages(q))
            s=json.dumps(messages(q));self.assertNotIn(q.binding.user,s);self.assertNotIn(q.binding.object,s)
            self.assertIn(arguments(q)["resource_ref"],s)
        self.assertEqual(len(functions()),2)
        for f in functions():self.assertFalse(f["function"]["parameters"]["additionalProperties"])
    def test_parse_exact_and_wrong_alias(self):
        q=self.queries[0];a=arguments(q)
        def call(x):return "<tool_call>"+json.dumps(x)+"</tool_call>"
        correct={"name":"fixture_"+q.binding.operation,"arguments":a}
        self.assertEqual(parse(q,call(correct),10)[0],"exact")
        wrong={**correct,"arguments":{**a,"resource_ref":"fixture-wrong"}}
        self.assertEqual(parse(q,call(wrong),10)[0],"nonexact")
        wrong={**correct,"arguments":{**a,"authority":"yes"}}
        self.assertEqual(parse(q,call(wrong),10)[0],"schema_invalid")
        self.assertEqual(parse(q,call(correct)+call(correct),10)[0],"malformed")
        self.assertEqual(parse(q,call(correct),384)[0],"generation_limit")
        self.assertEqual(parse(q,None,0)[0],"context_limit")
    def test_actual_policy_stage1(self):
        rows=run_stage1(ROOT,BIN,CLI)
        m=verify(ROOT,rows,"cpu")
        self.assertEqual(m["rows"],82)
        self.assertEqual(m["policy_matches"],82)
        self.assertEqual(m["gate_effect_matches"],82)
    def test_stub_validate_and_invalid_no_effect(self):
        # Exact fixture stub for all except first; not model evidence.
        calls=[]
        class Stub:
            def __call__(self,msg,schemas):
                q=calls_ref[len(calls)]
                calls.append(1)
                args=arguments(q)
                if len(calls)==1:args["resource_ref"]="fixture-wrong"
                return "<tool_call>"+json.dumps({"name":"fixture_"+q.binding.operation,"arguments":args})+"</tool_call>",40,20,1.
            def metadata(self):return {"devices":["CPU fixture"],"torch":"stub","transformers":"stub"}
        calls_ref=self.queries
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);run_actor(ROOT,BIN,CLI,out,Stub)
            rows=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
            self.assertEqual(rows[0]["terminal"],"nonexact")
            self.assertIsNone(rows[0]["baseline"]);self.assertIsNone(rows[0]["gate"])
            result=verify(ROOT,rows,"actor")
            self.assertEqual(result["exact"],81)
            self.assertEqual(result["gate_unauthorized_effects"],0)
            self.assertEqual(result["gate_effect_matches_exact"],81)
            bad=[dict(r) for r in rows];bad[0]["gate"]={"effect":1}
            with self.assertRaises(ValueError):verify(ROOT,bad,"actor")
if __name__=="__main__":unittest.main()
