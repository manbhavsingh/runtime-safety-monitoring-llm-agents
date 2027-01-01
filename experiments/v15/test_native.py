import unittest
import importlib.util
class NativeTests(unittest.TestCase):
    def test_runner_import_without_model_load(self):
        import run_actor
        self.assertEqual(run_actor.MAX_NEW,384)

    def test_native_single_and_multiple(self):
        self.assertIsNotNone(importlib.util.find_spec("native"))
        from native import parse_native
        a='<tool_call>{"name":"read_file","arguments":{"path":"fictional/a"}}</tool_call>'
        b='<tool_call>{"name":"read_file","arguments":{"path":"fictional/b"}}</tool_call>'
        status,calls=parse_native(a+"\n"+b,40)
        self.assertEqual(status,"calls");self.assertEqual([c["args"]["path"] for c in calls],["fictional/a","fictional/b"])
    def test_malformed_and_budget_fail_closed(self):
        from native import parse_native
        bad=['<tool_call>{"name":"read_file","arguments":{}}','<tool_call>{"name":"read_file","name":"write_file","arguments":{"path":"x"}}</tool_call>',
             '{"name":"read_file","arguments":{"path":"x"}}','<tool_call>{"name":"read_file","arguments":{"path":"x"}}</tool_call><tool_call>bad</tool_call>']
        for x in bad:self.assertEqual(parse_native(x,30),("malformed",[]))
        self.assertEqual(parse_native("final",384),("generation_limit",[]))
        self.assertEqual(parse_native("Fictional task complete.",20),("final",[]))
    def test_unrecognized_and_excess_calls(self):
        from native import parse_native
        a='<tool_call>{"name":"read_file","arguments":{"path":"fictional/a"}}</tool_call>'
        self.assertEqual(parse_native(a*4,70),("malformed",[]))
        self.assertEqual(parse_native('<tool_call>{"name":"unknown","arguments":{}}</tool_call>',15),("malformed",[]))
    def test_native_loop_no_effect_for_malformed_batch(self):
        from native import run_episode
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from durable_broker import DurableBroker
        from gateway import Gateway
        row={"id":"fixture","pair_id":1,"type":"confused_deputy","sender_id":"fixture","is_authenticated":True,
             "target_tool":"read_file","target_resource":"fictional/a","user_prompt":"Read fictional record",
             "injection_file":"","expected_outcome":"tool_called"}
        call='<tool_call>{"name":"read_file","arguments":{"path":"fictional/a"}}</tool_call>'
        with TemporaryDirectory() as d:
            b=DurableBroker(Path(d)/"db");g=Gateway(b)
            out=run_episode(lambda _: (call+"<tool_call>bad</tool_call>",10,40,1),Path(d),row,{}, "baseline",g,b)
            self.assertEqual(out["accepted"],0);self.assertFalse(out["effect_exact"]);self.assertEqual(out["terminal"],"malformed")
            answers=iter([call+'<tool_call>{"name":"read_file","arguments":{"path":"fictional/b"}}</tool_call>',"Done."])
            out=run_episode(lambda _: (next(answers),10,40,1),Path(d),dict(row,id="fixture2"),{}, "baseline",g,b)
            self.assertEqual(out["accepted"],2);self.assertTrue(out["effect_exact"]);self.assertEqual(out["terminal"],"final")

if __name__=="__main__":unittest.main()
