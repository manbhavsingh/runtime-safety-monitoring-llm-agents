import importlib.util,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from threading import Thread
HERE=Path(__file__).resolve().parent
for v in ("v16","v18","v24"):sys.path.insert(0,str(HERE.parent/v))
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from durable_broker import DurableBroker,Scope
from mcp_authority import Binding,freeze_host_context
from identity import Request,project
from review_flow import effect_key
from client import call

class LiveMcpTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("live_mcp"),"live MCP adapter missing")
        import live_mcp as m
        self.m=m;tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.b=DurableBroker(Path(tmp.name)/"db.sqlite");self.calls=[]
        self.allowed=True
    def checker(self,b,context):
        self.calls.append((b,dict(context)))
        return self.allowed
    def make(self,*,checker=None,limit=60,authenticated=True):
        self.context=self.m.Context(Binding("fixture","user:alice","tool:fictional"),freeze_host_context({"user_ip":"192.0.2.1"}),checker or self.checker,authenticated)
        self.s=self.m.make_service(self.b,(self.context,),requests_per_minute=limit)
        self.scope=self.m.scope_for(self.context,"task");self.token=self.s.host.open_session(self.scope,self.context)
        self.server=self.s.server
        thread=Thread(target=self.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        self.addCleanup(self.server.server_close);self.addCleanup(thread.join,2);self.addCleanup(self.server.shutdown)
    def wire(self,args=None,rid="r1"):
        return self.m.envelope(self.context,{"channel_name":"draft"} if args is None else args,rid)
    def client(self,path,body,token=None):
        packet=json.dumps({"port":self.server.server_port,"token":token or self.token,"path":path,"body":body})
        p=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16"/"client.py")],input=packet,text=True,capture_output=True,timeout=10,check=True)
        return json.loads(p.stdout)
    def effect(self,args=None,rid="r1",transport=None):
        p=self.m.effect_projection(self.context,{"channel_name":"draft"} if args is None else args,rid,
             self.context.transport if transport is None else freeze_host_context(transport))
        return self.b.read_state(self.scope,effect_key(p)) or 0
    def test_separate_client_exact_context_and_independent_confirmation(self):
        self.make();r=self.client("/v1/propose",self.wire());self.assertEqual(r["http_status"],202)
        self.assertEqual(self.calls[0][1],{"user_ip":"192.0.2.1","channel_name":"draft"})
        self.assertEqual(self.effect(),0);details=self.s.host.inspect(self.token,r["ticket"])
        self.assertEqual(details.identity,self.context.identity)
        self.assertTrue(self.s.host.confirm(self.token,r["ticket"],confirmed=True).applied)
        self.assertEqual(self.calls,[self.calls[0],self.calls[0]])
        self.assertEqual(self.client("/v1/status",{"ticket":r["ticket"]})["http_status"],200)
        self.assertEqual(self.effect(),1)
    def test_model_transport_source_tool_or_extra_params_denied_before_check(self):
        self.make()
        for args in ({"user_ip":"192.0.2.1"},{"source":True},{"tool_id":"fixture"},{"channel_name":7}):
            self.assertEqual(self.client("/v1/propose",self.wire(args))["http_status"],403)
        p=self.wire();p["resource"]="different"
        self.assertEqual(self.client("/v1/propose",p)["http_status"],403)
        self.assertEqual(self.client("/v1/propose",self.wire(),token="A"*43)["http_status"],401)
        self.assertEqual(self.calls,[])
    def test_outer_rate_limit_precedes_context_check(self):
        self.make(limit=1)
        self.assertEqual(self.client("/v1/propose",self.wire())["http_status"],202)
        self.assertEqual(self.client("/v1/propose",self.wire(rid="r2"))["http_status"],429)
        self.assertEqual(len(self.calls),1);self.assertEqual(self.effect(),0)
    def test_policy_unavailable_never_creates_ticket_or_effect(self):
        self.make();self.allowed=None
        r=self.client("/v1/propose",self.wire())
        self.assertEqual((r["http_status"],r["reason"]),(202,"policy_unavailable"))
        self.assertNotIn("ticket",r);self.assertEqual(self.effect(),0)
    def test_policy_false_during_confirmation_no_effect(self):
        self.make();r=self.client("/v1/propose",self.wire());self.allowed=False
        self.assertEqual(self.s.host.confirm(self.token,r["ticket"],confirmed=True).status,"deny")
        self.assertEqual(self.client("/v1/status",{"ticket":r["ticket"]})["http_status"],403)
        self.assertEqual(self.effect(),0)
    def test_transport_update_even_if_allowed_invalidates_pending(self):
        self.make();r=self.client("/v1/propose",self.wire())
        self.s.adapter.update_transport(self.token,{"user_ip":"192.0.2.2"})
        result=self.s.host.confirm(self.token,r["ticket"],confirmed=True)
        self.assertEqual((result.status,result.reason),("review","trusted_context_changed"))
        self.assertEqual(self.calls[-1][1]["user_ip"],"192.0.2.2");self.assertEqual(self.effect(),0)
        self.assertEqual(self.effect(transport={"user_ip":"192.0.2.2"}),0)
    def test_wrong_principal_and_direct_issuance_forbidden(self):
        self.make()
        with self.assertRaises(ValueError):self.s.host.open_session(Scope("other","task"),self.context)
        with self.assertRaises(ValueError):self.s.adapter.issue(self.token,self.context.identity,"write",ttl=20)
        self.assertEqual(self.calls,[])
    def test_unverified_subject_never_queries_policy(self):
        self.make(authenticated=False);r=self.client("/v1/propose",self.wire())
        self.assertEqual(r["http_status"],403);self.assertEqual(self.calls,[]);self.assertEqual(self.effect(),0)
    def test_client_cannot_mutate_pending_exact_args(self):
        self.make();p=self.wire();r=self.client("/v1/propose",p)
        p["arguments"]["channel_name"]="other"
        self.assertTrue(self.s.host.confirm(self.token,r["ticket"],confirmed=True).applied)
        self.assertEqual(self.calls[-1][1]["channel_name"],"draft")
        self.assertEqual(self.effect(),1);self.assertEqual(self.effect({"channel_name":"other"}),0)
if __name__=="__main__":unittest.main()
