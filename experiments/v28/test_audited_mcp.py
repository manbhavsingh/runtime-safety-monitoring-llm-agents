import importlib.util,json,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from threading import Thread
HERE=Path(__file__).resolve().parent
for v in ("v20","v24","v26"):sys.path.insert(0,str(HERE.parent/v))
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from durable_broker import DurableBroker
from mcp_authority import Binding,freeze_host_context
from live_mcp import Context,scope_for,envelope,effect_projection
from review_flow import effect_key
from typed_service import reconcile_review
from audit_journal import Journal

class GatewayAuditTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("audited_mcp"),"audit adapter missing")
        import audited_mcp as m
        self.m=m;tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);d=Path(tmp.name)
        self.db=d/"effects.sqlite";self.audit_path=d/"audit.sqlite";self.b=DurableBroker(self.db);self.j=Journal(self.audit_path,b"q"*32)
        self.calls=[];self.allow=True
        def check(binding,context):self.calls.append((binding,context));return self.allow
        self.ctx=Context(Binding("fixture","user:fictional-subject","tool:fictional-tool"),freeze_host_context({"user_ip":"192.0.2.1"}),check)
        self.s=m.make_service(self.b,(self.ctx,),journal=self.j)
        self.scope=scope_for(self.ctx,"fixture-task");self.token=self.s.host.open_session(self.scope,self.ctx)
        self.server=self.s.server
        thread=Thread(target=self.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        self.addCleanup(self.server.server_close);self.addCleanup(thread.join,2);self.addCleanup(self.server.shutdown)
    def p(self,rid="request-1"):return envelope(self.ctx,{"channel_name":"fictional-draft"},rid)
    def client(self,path,body):
        req=json.dumps({"port":self.server.server_port,"token":self.token,"path":path,"body":body})
        p=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16"/"client.py")],input=req,text=True,capture_output=True,timeout=10,check=True)
        return json.loads(p.stdout)
    def counter(self,rid="request-1"):
        key=effect_key(effect_projection(self.ctx,{"channel_name":"fictional-draft"},rid,self.ctx.transport))
        return self.b.read_state(self.scope,key) or 0
    def records(self):
        with sqlite3.connect(self.audit_path) as c:
            return c.execute("select phase,req,ctx,state,applied,reason from records order by seq").fetchall()
    def test_actual_subprocess_audit_lifecycle_and_metadata_only(self):
        p=self.client("/v1/propose",self.p());self.assertEqual(p["http_status"],202);self.assertEqual(self.counter(),0)
        self.assertTrue(self.s.host.confirm(self.token,p["ticket"],confirmed=True).applied)
        self.assertEqual(self.counter(),1);self.assertEqual(self.client("/v1/status",{"ticket":p["ticket"]})["http_status"],200)
        cp=self.j.checkpoint();self.assertEqual(cp.count,6);self.assertEqual(self.j.verify(cp),cp)
        rows=self.records();self.assertEqual([r[0] for r in rows],["proposal_intent","proposal_check","proposal_result","confirmation_intent","confirmation_check","confirmation_result"])
        self.assertEqual(len({r[1] for r in rows}),1);self.assertEqual(len({r[2] for r in rows}),1)
        data=self.audit_path.read_bytes()
        for raw in (self.token,p["ticket"],"fictional-subject","192.0.2.1","fictional-draft","request-1"):
            self.assertNotIn(raw.encode(),data)
    def test_intent_failure_before_confirmation_blocks_effect(self):
        p=self.client("/v1/propose",self.p());orig=self.j.append
        def fail(phase,*a):
            if phase=="confirmation_intent":raise OSError("fixture storage failure")
            return orig(phase,*a)
        self.j.append=fail
        self.assertFalse(self.s.host.confirm(self.token,p["ticket"],confirmed=True).applied)
        self.assertEqual(self.counter(),0);self.assertEqual(len(self.calls),1)
        self.assertEqual(self.client("/v1/propose",self.p("r2"))["reason"],"audit_unavailable")
    def test_policy_record_failure_before_dispatch_blocks_effect(self):
        p=self.client("/v1/propose",self.p());orig=self.j.append
        def fail(phase,*a):
            if phase=="confirmation_check":raise OSError("fixture storage failure")
            return orig(phase,*a)
        self.j.append=fail
        self.assertFalse(self.s.host.confirm(self.token,p["ticket"],confirmed=True).applied)
        self.assertEqual(self.counter(),0);self.assertEqual(len(self.calls),2)
    def test_terminal_failure_after_commit_reports_unknown_and_reconciles(self):
        r=self.client("/v1/propose",self.p());ticket=r["ticket"]
        details=self.s.host.inspect(self.token,ticket);orig=self.j.append
        def fail(phase,*a):
            if phase=="confirmation_result":raise OSError("fixture storage failure")
            return orig(phase,*a)
        self.j.append=fail
        result=self.s.host.confirm(self.token,ticket,confirmed=True)
        self.assertEqual(result.status,"unknown");self.assertIsNone(result.applied)
        self.assertIsNone(self.client("/v1/status",{"ticket":ticket})["applied"])
        self.assertEqual(self.counter(),1)
        self.assertEqual(reconcile_review(self.db,self.scope,details).status,"committed")
        self.assertEqual(self.client("/v1/propose",self.p("r2"))["reason"],"audit_unavailable");self.assertEqual(self.counter(),1)
    def test_denied_policy_metadata_and_no_effect(self):
        self.allow=False
        self.assertEqual(self.client("/v1/propose",self.p())["http_status"],403)
        self.assertEqual(self.counter(),0)
        rows=self.records();self.assertEqual(len(rows),3)
        self.assertEqual(rows[1][3:],("deny",0,"policy_denied"))
    def test_transport_change_tag_differs_but_exact_request_tag_same(self):
        p=self.client("/v1/propose",self.p());self.s.adapter.update_transport(self.token,{"user_ip":"192.0.2.2"})
        self.assertFalse(self.s.host.confirm(self.token,p["ticket"],confirmed=True).applied)
        self.assertEqual(self.counter(),0);rows=self.records()
        self.assertEqual(len({r[1] for r in rows}),1);self.assertEqual(len({r[2] for r in rows}),2)
if __name__=="__main__":unittest.main()
