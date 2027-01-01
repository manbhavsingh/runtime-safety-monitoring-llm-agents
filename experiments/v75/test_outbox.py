import os,sys,threading,unittest,sqlite3,json
from tempfile import TemporaryDirectory
from pathlib import Path
from outbox75 import Broker,Host,Runtime,Provider,serve,worker,reconcile
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope
from client import call
SCHEMA={"type":"object","required":["target","value","expected_version"],"additionalProperties":False,
"properties":{"target":{"type":"string"},"value":{"type":"string"},"expected_version":{"type":"integer","minimum":1}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"editor":{"this":{}},"can_edit":{"computedUserset":{"relation":"editor"}},"can_view":{"computedUserset":{"relation":"editor"}}},"metadata":{"relations":{"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
KEY=b"fictional-provider-key-for-tests-only-75"
def start(s):
    t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
class OutboxTests(unittest.TestCase):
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
        self.b=Broker(self.db,Authority.from_store(self.store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a","document:b":"doc-b"},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
        self.assertTrue(self.b.initialize_authority())
        r=Resolver.from_schema("document.update",SCHEMA,(("alpha",Resource("fixture","a","document:a")),("beta",Resource("fixture","b","document:b"))))
        self.assertEqual(self.b.initialize_registry(r),1)
        self.h=Host(self.b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","app.read"))),))
        self.p=Principal("fixture","user:alice");self.t=self.h.open_session(self.p)
        self.s=make_server(self.h);th=start(self.s);self.addCleanup(stop,self.s,th)
        self.prov=Provider(Path(d.name)/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0])
        self.assertTrue(self.prov.seed("doc-a","initial"));self.assertTrue(self.prov.seed("doc-b","initial"))
        self.ps=serve(self.prov);th=start(self.ps);self.addCleanup(stop,self.ps,th)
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
        return co
    def test_authorized_outbox_dispatch_and_wrong_value(self):
        p=self.plan();self.assertIsNone(self.b.outbox(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
        with sqlite3.connect(self.db) as c:self.assertNotIn("signature",json.loads(c.execute("SELECT envelope FROM provider_binding_v75").fetchone()[0]))
        co=self.local(p);self.assertIsNotNone(self.b.outbox(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"different")["status"],"deny")
        a=worker(self.b,p,co,self.ps.server_port,"fictional edit");self.assertEqual(a["status"],"committed")
        self.assertEqual(self.prov.state("doc-a"),(2,"fictional edit"))
        self.assertEqual(reconcile(self.b,p,self.ps.server_port)["status"],"historical")
    def test_denied_policy_never_creates_outbox(self):
        p=self.plan("beta");co=self.local(p);self.assertIsNone(self.b.outbox(p))
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny");self.assertEqual(self.prov.state("doc-b"),(1,"initial"))
    def test_expired_intent_and_no_historical_receipt(self):
        p=self.plan();co=self.local(p);self.clock[0]=1100
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(reconcile(self.b,p,self.ps.server_port)["status"],"unknown");self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_lost_response_reconcile_after_expiry(self):
        p=self.plan();co=self.local(p);self.prov.drop_next_response=True
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"unknown");self.assertEqual(self.prov.state("doc-a"),(2,"fictional edit"))
        self.clock[0]=1100
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(reconcile(self.b,p,self.ps.server_port)["status"],"historical");self.assertEqual(self.prov.state("doc-a"),(2,"fictional edit"))
    def test_provider_version_conflict(self):
        p=self.plan(expected=2);co=self.local(p)
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_policy_revoked_and_outbox_tamper(self):
        p=self.plan();co=self.local(p)
        self.store.delete([{"user":"user:alice","relation":"editor","object":"document:a"}])
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
        with sqlite3.connect(self.db) as c:c.execute("UPDATE provider_outbox_v75 SET seal='incorrect'")
        self.assertIsNone(self.b.outbox(p));self.assertEqual(reconcile(self.b,p,self.ps.server_port)["status"],"unknown")
    def test_local_transaction_rollback_preserves_no_outbox(self):
        p=self.plan()
        def failure():raise RuntimeError("controlled rollback")
        self.b._before_commit=failure
        co=self.local(p,expected=False)
        self.assertIsNone(self.b.outbox(p))
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional edit")["status"],"deny")
        self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
if __name__=="__main__":unittest.main()
