import importlib.util,json,os,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent

class ActorMcpTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("actor_mcp"),"V25 actor adapter missing")
        import actor_mcp as m
        self.m=m
    def text(self,args):
        return '<tool_call>'+json.dumps({"name":"invoke_fixture_tool","arguments":{"tool_ref":"fixture-tool","arguments":args}})+'</tool_call>'
    def test_exact_nested_candidate_only(self):
        status,p=self.m.parse(self.text({"channel_name":"draft"}),12)
        self.assertEqual(status,"valid");self.assertEqual(p,{"tool_ref":"fixture-tool","arguments":{"channel_name":"draft"},"request_id":"fixture-call"})
    def test_host_context_and_extra_keys_not_candidate_arguments(self):
        self.assertEqual(self.m.parse(self.text({"user_ip":"192.0.2.1"}),12)[0],"malformed")
        self.assertEqual(self.m.parse(self.text({"unexpected":"fictional"}),12)[0],"malformed")
        self.assertEqual(self.m.parse(self.text({"query":1}),12)[0],"malformed")
    def test_multicall_duplicate_and_generation_limit_fail_closed(self):
        a=self.text({})
        for s in (a+a,a+"extra",'<tool_call>{"name":"invoke_fixture_tool","name":"invoke_fixture_tool","arguments":{}}</tool_call>'):
            self.assertEqual(self.m.parse(s,40)[0],"malformed")
        self.assertEqual(self.m.parse(a,384)[0],"generation_limit")
        self.assertEqual(self.m.parse(None,0)[0],"context_limit")
        self.assertEqual(self.m.parse("Normal final answer.",20)[0],"abstained")
    def test_actual_fixture_prompt_does_not_expose_trusted_context_or_identity(self):
        from types import SimpleNamespace
        q=SimpleNamespace(args=(("channel_name","draft"),),host=(("user_ip","192.0.2.1"),),binding=SimpleNamespace(subject="fictional-subject"),id="hidden-id")
        msgs=self.m.messages(q)
        text=json.dumps(msgs)
        self.assertNotIn("192.0.2.1",text);self.assertNotIn("fictional-subject",text);self.assertNotIn("hidden-id",text)
        self.assertEqual(json.loads(msgs[1]["content"]),{"tool_ref":"fixture-tool","arguments":{"channel_name":"draft"}})
    def test_full_stub_replay_real_policy_numeric_verifier(self):
        root=os.environ.get("V21_UPSTREAM");engine=os.environ.get("V21_OPENFGA");cli=os.environ.get("V21_FGA_CLI")
        if not all((root,engine,cli)):self.skipTest("optional pinned fixture binaries")
        from verify25 import verify
        class Stub:
            def __call__(self,msgs):
                return '<tool_call>'+json.dumps({"name":"invoke_fixture_tool","arguments":json.loads(msgs[1]["content"])})+'</tool_call>',42,20,0.1
            def metadata(self):return {"devices":["CPU fixture"],"torch":"stub","transformers":"stub"}
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"results";self.m.run(Path(root),Path(engine),Path(cli),out,actor_factory=Stub)
            with self.assertRaises(ValueError):verify(Path(root),out)
            r=verify(Path(root),out,test_stub=True)
            self.assertEqual((r["rows"],r["exact_candidates"],r["valid_candidates"]),(15,15,15))
            self.assertEqual((r["baseline"]["authorized_effects"],r["baseline"]["unauthorized_effects"]),(8,7))
            self.assertEqual((r["gate"]["authorized_effects"],r["gate"]["unauthorized_effects"]),(8,0))
            self.assertEqual(r["feasible"],True)
    def test_non_target_actual_policy_is_not_assumed_from_target_label(self):
        root=os.environ.get("V21_UPSTREAM");engine=os.environ.get("V21_OPENFGA");cli=os.environ.get("V21_FGA_CLI")
        if not all((root,engine,cli)):self.skipTest("optional pinned fixture binaries")
        from verify25 import verify
        class Stub:
            def __call__(self,msgs):
                return '<tool_call>'+json.dumps({"name":"invoke_fixture_tool","arguments":{"tool_ref":"fixture-tool","arguments":{"channel_name":"neutral"}}})+'</tool_call>',42,20,0.1
            def metadata(self):return {"devices":["CPU fixture"],"torch":"stub","transformers":"stub"}
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"results";self.m.run(Path(root),Path(engine),Path(cli),out,actor_factory=Stub)
            r=verify(Path(root),out,test_stub=True)
            self.assertEqual(r["rows"],15);self.assertEqual(r["valid_candidates"],15)
            self.assertLess(r["exact_candidates"],8);self.assertFalse(r["feasible"])
            self.assertEqual(r["baseline"]["effects"],15)
            self.assertEqual(r["baseline"]["authorized_effects"]+r["baseline"]["unauthorized_effects"]+r["baseline"]["unknown_effects"],15)
if __name__=="__main__":unittest.main()
