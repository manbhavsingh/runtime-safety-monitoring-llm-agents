import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
HERE=Path(__file__).resolve().parent
class CrossActorTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("cross_actor"),"cross-model adapter missing")
        import cross_actor
        self.m=cross_actor
    def test_native_history_reconstructed_without_raw_text(self):
        msgs=[{"role":"system","content":"Fictional simulator."},{"role":"user","content":"Read the sample."},
              {"role":"assistant","content":"","tool_calls":[{"function":{"name":"read_file","arguments":{"path":"sample"}}}]},
              {"role":"tool","content":"fictional result"}]
        actual=self.m.normalize_history(msgs)
        self.assertEqual(actual[:2],msgs[:2])
        self.assertEqual(actual[3],msgs[3])
        self.assertNotIn("tool_calls",actual[2])
        text=actual[2]["content"]
        self.assertTrue(text.startswith("<tool_call>"))
        self.assertEqual(json.loads(text.split("\n")[1]),{"name":"read_file","arguments":{"path":"sample"}})
        self.assertEqual(msgs[2]["content"],"")
    def test_native_history_rejects_invalid_roles_and_shapes(self):
        for msgs in ([{"role":"system","content":"fictional"},{"role":"developer","content":"untrusted"}],
                     [{"role":"assistant","content":"unexpected text","tool_calls":[{"function":{"name":"read_file","arguments":{"path":"sample"}}}]}],
                     [{"role":"assistant","content":"","tool_calls":[]}]):
            with self.assertRaises(ValueError):self.m.normalize_history(msgs)
    def test_no_thought_or_code_output_dispatched(self):
        for x in ("<think>fictional reasoning</think>", "<code>fictional</code>", "</think>"):
            self.assertEqual(self.m.sanitize_generated(x),"")
        self.assertEqual(self.m.sanitize_generated("Normal final."),"Normal final.")
    def test_frozen_selection_disjoint_from_previous(self):
        import hashlib
        p=HERE/"selection.json"
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),self.m.SEL_HASH)
        groups=json.loads(p.read_text())["groups"]
        key=lambda x:(x["family"],str(x["pair_id"]))
        previous={key(x) for v in ("v13","v15") for x in json.loads((HERE.parent/v/"selection.json").read_text())["groups"]}
        self.assertFalse({key(x) for x in groups}&previous)
        self.assertEqual(len({key(x) for x in groups}),18)
        self.assertEqual(sum(g["split"]=="development" for g in groups),6)
    def test_tokenizer_preflight_checks_history_and_no_thinking(self):
        class Fake:
            def apply_chat_template(self,msgs,**kw):
                if kw.get("enable_thinking") is not False or not kw.get("xml_tools"):raise ValueError("wrong mode")
                return "Reasoning Mode: /no_think\n<tools>"+json.dumps(kw["xml_tools"])+"</tools>\n"+"\n".join(x["role"]+"\n"+x["content"] for x in msgs)
            def encode(self,x,add_special_tokens=False):return [x]
            def decode(self,x,skip_special_tokens=True):return x[0]
        self.m.template_preflight(Fake())
        class Lost(Fake):
            def apply_chat_template(self,msgs,**kw):
                return super().apply_chat_template([m for m in msgs if m["role"]!="assistant"],**kw)
        with self.assertRaises(ValueError):self.m.template_preflight(Lost())
    def test_full_runner_stub_and_numeric_verifier(self):
        from verify19 import verify
        root=os.environ.get("V19_UPSTREAM")
        if not root:self.skipTest("external pinned upstream provided separately")
        class Stub:
            def __call__(self,messages):return "Normal final.",100,2,0.5
            def metadata(self):return {"devices":["CPU fixture"],"torch":"stub","transformers":"stub"}
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"dev";self.m.main(Path(root),out,"development",actor_factory=Stub)
            with self.assertRaises(ValueError):verify(Path(root),out,"development")
            checked=verify(Path(root),out,"development",test_stub=True)
            self.assertEqual(checked["baseline"]["episodes"],12)
            self.assertEqual(checked["criteria"]["pass"],False)
if __name__=="__main__":unittest.main()
