import importlib.util
from pathlib import Path
import sys,tempfile,unittest
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from durable_broker import DurableBroker

class McpAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("mcp_authority"),"MCP runtime authority missing")
        import mcp_authority as m
        self.m=m;tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.b=DurableBroker(Path(tmp.name)/"db.sqlite")
        self.binding=m.Binding("fictional-store","user:fixture","tool:fixture")
        self.calls=[]
        def check(binding,context):
            self.calls.append((binding,dict(context)))
            return context.get("user_ip")=="192.0.2.1" and context.get("channel_name")=="draft"
        self.s=m.McpSession(self.b,self.binding,check,{"user_ip":"192.0.2.1"},"test")
        self.addCleanup(self.s.close)
    def envelope(self,args=None,rid="request"):
        return {"tool_ref":"fixture-tool","arguments":{"channel_name":"draft"} if args is None else args,"request_id":rid}
    def test_exact_candidate_and_trusted_context_rechecked(self):
        p=self.envelope();code,r=self.s.submit(p)
        self.assertEqual(code,202);self.assertEqual(self.s.effect(p),0)
        self.assertEqual(self.calls[0][1],{"user_ip":"192.0.2.1","channel_name":"draft"})
        res=self.s.confirm(r["ticket"],confirmed=True)
        self.assertTrue(res.applied);self.assertEqual(self.s.effect(p),1)
        self.assertEqual(self.calls,[self.calls[0],self.calls[0]])
    def test_client_cannot_supply_trusted_transport_context(self):
        p=self.envelope({"channel_name":"draft","user_ip":"192.0.2.1"})
        code,r=self.s.submit(p)
        self.assertEqual(code,403);self.assertEqual(self.calls,[])
    def test_client_cannot_substitute_tool_identity(self):
        p=self.envelope();p["tool_ref"]="another"
        self.assertEqual(self.s.submit(p)[0],403);self.assertEqual(self.calls,[])
    def test_candidate_argument_mismatch_is_denied(self):
        p=self.envelope({"channel_name":"other"})
        self.assertEqual(self.s.submit(p)[0],403);self.assertEqual(self.s.effect(p),0)
    def test_pending_args_frozen_before_mutation(self):
        p=self.envelope();_,r=self.s.submit(p);p["arguments"]["channel_name"]="other"
        self.assertTrue(self.s.confirm(r["ticket"],confirmed=True).applied)
        self.assertEqual(self.s.effect(p),0);self.assertEqual(self.s.effect(self.envelope()),1)
    def test_trusted_context_change_rechecks_and_denies(self):
        p=self.envelope();_,r=self.s.submit(p)
        self.s.set_host_context({"user_ip":"192.0.2.2"})
        self.assertFalse(self.s.confirm(r["ticket"],confirmed=True).applied)
        self.assertEqual(self.calls[-1][1]["user_ip"],"192.0.2.2")
        self.assertEqual(self.s.effect(p,host_context={"user_ip":"192.0.2.1"}),0)
    def test_context_change_even_if_still_allowed_requires_new_approval(self):
        self.s.checker=lambda binding,context:True
        p=self.envelope();_,r=self.s.submit(p)
        self.s.set_host_context({"user_ip":"192.0.2.2"})
        result=self.s.confirm(r["ticket"],confirmed=True)
        self.assertEqual((result.status,result.reason),("review","trusted_context_changed"))
        self.assertEqual(self.s.effect(p,host_context={"user_ip":"192.0.2.1"}),0)
        self.assertEqual(self.s.effect(p),0)
    def test_confirmation_is_independent_and_no_policy_result_no_effect(self):
        p=self.envelope();_,r=self.s.submit(p)
        self.assertFalse(self.s.confirm(r["ticket"],confirmed=False).applied)
        self.assertEqual(self.s.effect(p),0)
        self.s.checker=lambda a,b:None
        code,x=self.s.submit(self.envelope(rid="r2"));self.assertEqual((code,x["reason"]),(202,"policy_unavailable"))
        self.assertNotIn("ticket",x);self.assertFalse(self.s.confirm(r["ticket"],confirmed=True).applied)
        self.assertEqual(self.s.effect(p),0)
if __name__=="__main__":unittest.main()
