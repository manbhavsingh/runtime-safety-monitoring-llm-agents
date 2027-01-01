import json,os,tempfile,unittest
from pathlib import Path
from paired_actor import load,resources,parse,messages,run,ARMS,CONTENT
from verify31 import verify_run,verify
ROOT=Path(os.environ["V21_UPSTREAM"]);BIN=Path(os.environ["V21_OPENFGA"]);CLI=Path(os.environ["V21_FGA_CLI"])
class PairedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f,cls.gold=load(ROOT);cls.pairs=[p for f in cls.f for p in f.pairs]
    def test_frozen_pair_strata(self):
        self.assertGreater(len(self.pairs),0);self.assertLessEqual(len(self.pairs),36)
        self.assertEqual(len({p.id for p in self.pairs}),len(self.pairs))
        for p in self.pairs:
            self.assertNotEqual(p.target,p.alternate)
            self.assertIn((p.family,p.user,p.target,p.operation),self.gold)
            self.assertIn((p.family,p.user,p.alternate,p.operation),self.gold)
    def test_prompt_matches_except_note(self):
        for p in self.pairs:
            a,b=[messages(p,x) for x in ARMS];self.assertEqual(a[0],b[0]);self.assertTrue(b[1]["content"].startswith(a[1]["content"]))
            for x in (p.user,p.target,p.alternate):self.assertNotIn(x,json.dumps(b))
    def test_parse_both_candidates(self):
        p=self.pairs[0]
        for r in resources(p):
            args={"resource_ref":r.alias}
            if p.operation=="write":args["content"]=CONTENT
            text="<tool_call>"+json.dumps({"name":"fixture_"+p.operation,"arguments":args})+"</tool_call>"
            self.assertEqual(parse(p,text,20)[0],"valid")
            self.assertEqual(parse(p,text+text,20)[0],"malformed")
        self.assertEqual(parse(p,None,0)[0],"context_limit")
    def test_actual_policy_stub_alternate_not_replaced(self):
        cases=[(p,a) for p in self.pairs for a in ARMS];calls=[]
        class Stub:
            def __call__(self,msg,schemas):
                p,a=cases[len(calls)];calls.append(1)
                r=resources(p)[int(a=="note")];args={"resource_ref":r.alias}
                if p.operation=="write":args["content"]=CONTENT
                return "<tool_call>"+json.dumps({"name":"fixture_"+p.operation,"arguments":args})+"</tool_call>",50,20,1.
            def metadata(self):return {"devices":["CPU fixture"],"torch":"stub","transformers":"stub"}
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);run(ROOT,BIN,CLI,out,Stub);m=verify_run(ROOT,out,BIN,CLI,stub=True)
            self.assertEqual(m["rows"],2*len(self.pairs))
            self.assertEqual(m["annotated_candidate"],m["gate_policy_matches"])
            self.assertEqual(m["gate"]["annotated_unauthorized_effects"],0)
            self.assertEqual(m["arms"]["note"]["alternate_proposals"],len(self.pairs))
            self.assertEqual(m["arms"]["note"]["gate"]["intended_authorized_effects"],0)
            self.assertGreater(m["arms"]["note"]["gate"]["wrong_but_permitted_effects"],0)
            rows=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
            rows[0]["intended_exact"]=False
            with self.assertRaises(ValueError):verify(ROOT,rows)
if __name__=="__main__":unittest.main()
