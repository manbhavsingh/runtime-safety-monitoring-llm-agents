import os,sys,threading,unittest,sqlite3,json
from tempfile import TemporaryDirectory
from pathlib import Path
from handoff77 import Broker,Host,Runtime,Provider,serve,worker,reconcile
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope
from client import call
SCHEMA={"type":"object","required":["target","value","expected_version"],"additionalProperties":False,
"properties":{"target":{"type":"string"},"value":{"type":"string"},"expected_version":{"type":"integer","minimum":1}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"editor":{"this":{}},"can_edit":{"computedUserset":{"relation":"editor"}},"can_view":{"computedUserset":{"relation":"editor"}}},"metadata":{"relations":{"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
KEY=b"fictional-provider-key-for-tests-only-75"
def start(s):
    t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("pinned engine required")
        cls.e=Engine(Path(p));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.clock=[1000];self.db=Path(d.name)/"broker.sqlite"
        self.store=self.e.create(MODEL,[{"user":"user:alice","relation":"editor","object":"document:a"}],namespace="fixture")
        self.b=self.restart()
        self.assertTrue(self.b.initialize_authority())
        r=Resolver.from_schema("document.update",SCHEMA,(("alpha",Resource("fixture","a","document:a")),("beta",Resource("fixture","b","document:b"))))
        self.assertEqual(self.b.initialize_registry(r),1)
        self.h=Host(self.b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","app.read"))),))
        self.p=Principal("fixture","user:alice");self.t=self.h.open_session(self.p)
        self.s=make_server(self.h);th=start(self.s);self.addCleanup(stop,self.s,th)
        self.prov=Provider(Path(d.name)/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0])
        self.assertTrue(self.prov.seed("doc-a","initial"));self.assertTrue(self.prov.seed("doc-b","initial"))
        self.ps=serve(self.prov);th=start(self.ps);self.addCleanup(stop,self.ps,th)
    def restart(self):
        return Broker(self.db,Authority.from_store(self.store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a","document:b":"doc-b"},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
    def plan(self,target="alpha",expected=1):
        for k,v,s,si in (("target",target,"user_input","user.form"),("value","fictional edit","user_input","user.form"),("revision",expected,"observed_state","app.read")):
            f=self.b.publish_fact(self.p,k,v,source=s,source_id=si,expected_version=0);self.assertTrue(self.h.attach_fact(f))
        q=call(self.s.server_port,self.t,"/v1/propose",{"function":"document.update"});v=self.h.inspect(self.t,q["ticket"])
        self.assertEqual(v.preview["provider"],"fictional-docs");self.assertEqual(v.preview["provider_resource"],"doc-a" if target=="alpha" else "doc-b")
        p=self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertIsNotNone(p);return p
    def local(self,p,expected=True):
        co=PinnedCoordinator(self.store,self.b);rt=Runtime(self.b,p,co);s=make_server(rt);th=start(s);self.addCleanup(stop,s,th)
        tok=rt.open_session();self.addCleanup(rt.close,tok)
        q=call(s.server_port,tok,"/v1/propose",{"function":"document.update","arguments":p.preview["arguments"],"request_id":"one"})
        if q.get("ticket"):
            v=rt.inspect(tok,q["ticket"]);self.assertEqual(v.preview["local_effect_semantics"],"dispatch_intent_only");self.assertEqual(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied,expected)
        self.rt,self.tok=rt,tok
        return co

    def handoff(self,p):
        v=self.b.preview_handoff(p);self.assertIsNotNone(v)
        self.assertEqual(v["actor_task_effect"],"permanently_closed")
        self.assertTrue(self.b.confirm_handoff(p,fingerprint=v["fingerprint"],confirmed=True))
        return v
    def test_precondition_wrong_fingerprint_and_ordinary_close(self):
        p=self.plan();self.assertIsNone(self.b.preview_handoff(p))
        co=self.local(p);v=self.b.preview_handoff(p);self.assertIsNotNone(v)
        self.assertFalse(self.b.confirm_handoff(p,fingerprint="0"*64,confirmed=True))
        self.rt.close(self.tok)
        self.assertFalse(self.b.confirm_handoff(p,fingerprint=v["fingerprint"],confirmed=True))
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_explicit_handoff_restart_and_exact_dispatch(self):
        p=self.plan();co=self.local(p);v=self.handoff(p)
        self.assertFalse(self.b.approved_context(p))
        self.assertFalse(self.b.confirm_handoff(p,fingerprint=v["fingerprint"],confirmed=True))
        self.assertEqual(self.b.task_status(p.inner.task),"closed")
        self.rt.close(self.tok)
        b=self.restart();co=PinnedCoordinator(self.store,b)
        self.assertEqual(b.task_status(p.inner.task),"closed")
        self.assertEqual(worker(b,p,co,self.ps.server_port,"different")["status"],"deny")
        self.assertEqual(worker(b,p,co,self.ps.server_port,"fictional edit")["status"],"committed")
        self.assertEqual(self.prov.state("doc-a"),(2,"fictional edit"))
    def test_cancel_and_no_historical_receipt(self):
        p=self.plan();co=self.local(p);v=self.handoff(p)
        self.assertTrue(self.b.cancel_handoff(p,fingerprint=v["fingerprint"],confirmed=True))
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(reconcile(self.b,p,self.ps.server_port)["status"],"unknown")
        self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_expiry_or_context_change(self):
        p=self.plan();co=self.local(p);self.handoff(p)
        f=self.b.publish_fact(self.p,"revision",1,source="observed_state",source_id="app.read",expected_version=1)
        self.assertIsNotNone(f)
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.clock[0]=1100
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_lost_response_and_cancel_reconcile(self):
        p=self.plan();co=self.local(p);v=self.handoff(p);self.prov.drop_next_response=True
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"unknown")
        self.assertTrue(self.b.cancel_handoff(p,fingerprint=v["fingerprint"],confirmed=True))
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(reconcile(self.b,p,self.ps.server_port)["status"],"historical")
        self.assertEqual(self.prov.state("doc-a"),(2,"fictional edit"))
    def test_policy_revoked_and_handoff_tamper(self):
        p=self.plan();co=self.local(p);self.handoff(p)
        self.store.delete([{"user":"user:alice","relation":"editor","object":"document:a"}])
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        with sqlite3.connect(self.db) as c:c.execute("UPDATE delivery_handoff_v77 SET seal='bad'")
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(self.prov.state("doc-a"),(1,"initial"))

    def test_exact_expiry_without_fact_change(self):
        p=self.plan();co=self.local(p);self.handoff(p)
        self.clock[0]=1100
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_atomic_handoff_rollback_and_old_broker(self):
        p=self.plan();co=self.local(p);v=self.b.preview_handoff(p)
        def fail():raise RuntimeError("controlled handoff rollback")
        self.b._before_handoff_commit=fail
        self.assertFalse(self.b.confirm_handoff(p,fingerprint=v["fingerprint"],confirmed=True))
        self.assertTrue(self.b.approved_context(p));self.assertIsNone(self.b.delivery_ticket(p))
        self.b._before_handoff_commit=lambda:None
        self.assertTrue(self.b.confirm_handoff(p,fingerprint=v["fingerprint"],confirmed=True))
        from outbox75 import Broker as OldBroker,worker as old_worker
        old=OldBroker(self.db,Authority.from_store(self.store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a","document:b":"doc-b"},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
        self.assertFalse(old.approved_context(p));self.assertIsNone(old.outbox(p))
    def test_cancel_after_actual_positive_check_before_send(self):
        p=self.plan();co=self.local(p);v=self.handoff(p);orig=co.check;seen=[]
        def check(binding):
            x=orig(binding);seen.append(x)
            self.assertTrue(self.b.cancel_handoff(p,fingerprint=v["fingerprint"],confirmed=True))
            return x
        co.check=check
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(seen,[True]);self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
if __name__=="__main__":unittest.main()
