import os,sys,threading,unittest,sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from observation83 import Broker,Host,Runtime,Provider,serve,fetch,worker,reconcile
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server
from client import call
SCHEMA={"type":"object","required":["target","value","expected_version"],"additionalProperties":False,"properties":{"target":{"type":"string"},"value":{"type":"string"},"expected_version":{"type":"integer","minimum":1}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},"can_view":{"computedUserset":{"relation":"viewer"}},"can_edit":{"computedUserset":{"relation":"editor"}}},"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
KEY=b"fictional-provider-observation-fixture-only"
def start(s):
    t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
class ObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=os.environ.get("V21_OPENFGA")
        if not path:raise unittest.SkipTest("actual pinned policy required")
        cls.e=Engine(Path(path));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000]
        self.store=self.e.create(MODEL,[{"user":"user:alice","relation":"viewer","object":"document:a"},{"user":"user:alice","relation":"editor","object":"document:a"},{"user":"user:alice","relation":"editor","object":"document:b"}],namespace="fixture")
        self.b=Broker(self.d/"broker.sqlite",Authority.from_store(self.store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a","document:b":"doc-b"},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
        self.assertTrue(self.b.initialize_authority())
        self.a=Resource("fixture","a","document:a");self.bb=Resource("fixture","b","document:b")
        r=Resolver.from_schema("document.update",SCHEMA,(("alpha",self.a),("beta",self.bb)));self.assertEqual(self.b.initialize_registry(r),1)
        self.h=Host(self.b,(ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("value","value","user_input","user.form"),FieldBinding("expected_version","revision","observed_state","provider.read"))),))
        self.p=Principal("fixture","user:alice");self.co=PinnedCoordinator(self.store,self.b);self.t=self.h.open_session(self.p)
        self.s=make_server(self.h);th=start(self.s);self.addCleanup(stop,self.s,th)
        self.prov=Provider(self.d/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0]);self.assertTrue(self.prov.seed("doc-a","initial"));self.assertTrue(self.prov.seed("doc-b","initial"))
        self.ps=serve(self.prov);th=start(self.ps);self.addCleanup(stop,self.ps,th)
    def read(self,r=None,n=0):return fetch(self.b,self.co,self.p,r or self.a,self.ps.server_port,expected_version=n)
    def test_read_permission_and_authentic_import(self):
        self.assertIsNone(self.b.publish_fact(self.p,"revision",1,source="observed_state",source_id="provider.read",expected_version=0))
        self.assertIsNone(self.read(self.bb))
        self.assertEqual(self.prov.observation_count,0)
        x=self.read();self.assertIsNotNone(x)
        self.assertEqual(self.prov.observation_count,1);self.assertEqual(x["fact"].value,1)
        self.assertIsNone(self.b.import_observation(self.p,self.a,x["request"],x["receipt"],expected_version=1))
        self.assertIsNone(self.b.import_observation(self.p,self.bb,x["request"],x["receipt"],expected_version=1))
        bad=dict(x["receipt"],version=9);self.assertIsNone(self.b.import_observation(self.p,self.a,x["request"],bad,expected_version=1))
    def test_expiry_and_fresh_same_value(self):
        x=self.read();self.assertEqual(x["fact"].ref.expires_ms,1100)
        self.clock[0]=1100
        self.assertIsNone(self.b.current_ref(self.p,"revision"))
        self.assertIsNone(self.b.import_observation(self.p,self.a,x["request"],x["receipt"],expected_version=1))
        y=self.read(n=1);self.assertEqual(y["fact"].ref.version,2);self.assertEqual(y["fact"].ref.expires_ms,1200)
    def plan(self,target):
        for k,v in (("target",target),("value","fictional observed edit")):
            f=self.b.publish_fact(self.p,k,v,source="user_input",source_id="user.form",expected_version=0);self.assertTrue(self.h.attach_fact(f))
        x=self.read();self.assertTrue(self.h.attach_fact(x["fact"]))
        q=call(self.s.server_port,self.t,"/v1/propose",{"function":"document.update"});v=self.h.inspect(self.t,q.get("ticket"))
        if target=="beta":
            if v:self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True))
            return None
        self.assertEqual(v.preview["provider_observation"]["resource"],"doc-a")
        return self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True)
    def test_cross_target_observation_cannot_approve(self):
        self.assertIsNone(self.plan("beta"));self.assertEqual(self.prov.state("doc-b"),(1,"initial"))
    def test_full_write_from_verified_observation(self):
        p=self.plan("alpha");self.assertIsNotNone(p)
        co=PinnedCoordinator(self.store,self.b);rt=Runtime(self.b,p,co);s=make_server(rt);th=start(s);self.addCleanup(stop,s,th);t=rt.open_session();self.addCleanup(rt.close,t)
        q=call(s.server_port,t,"/v1/propose",{"function":"document.update","arguments":p.preview["arguments"],"request_id":"one"});v=rt.inspect(t,q["ticket"])
        self.assertTrue(rt.confirm(t,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional observed edit")["status"],"committed")
        self.assertEqual(self.prov.state("doc-a"),(2,"fictional observed edit"))

    def test_delayed_import_does_not_extend_source_lease(self):
        from observation83 import read_request,observe_http,digest,Binding
        self.assertTrue(self.co.check(Binding("fixture","user:alice","document:a","can_view","read")))
        self.b.clear_observation()
        t=read_request(KEY,"fictional-docs","doc-a",digest(["fixture","user:alice"]),self.b.active_epoch(),1100)
        x=observe_http(self.ps.server_port,t);self.assertEqual(x["status"],"observed")
        self.clock[0]=1050;f=self.b.import_observation(self.p,self.a,t,x["receipt"],expected_version=0)
        self.assertIsNotNone(f);self.assertEqual(f.ref.issued_ms,1050);self.assertEqual(f.ref.expires_ms,1100)
        self.clock[0]=1100;self.assertIsNone(self.b.current_ref(self.p,"revision"))
    def test_provider_conflict_after_observation(self):
        from provider74 import issue,submit
        p=self.plan("alpha");self.assertIsNotNone(p)
        t=issue(KEY,"fictional-docs","doc-a","independent-fixture-change",1,"new source revision",1100)
        self.assertEqual(submit(self.ps.server_port,t,"new source revision")["status"],"committed")
        co=PinnedCoordinator(self.store,self.b);rt=Runtime(self.b,p,co);s=make_server(rt);th=start(s);self.addCleanup(stop,s,th);tok=rt.open_session();self.addCleanup(rt.close,tok)
        q=call(s.server_port,tok,"/v1/propose",{"function":"document.update","arguments":p.preview["arguments"],"request_id":"one"});v=rt.inspect(tok,q["ticket"])
        self.assertTrue(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        self.assertEqual(worker(self.b,p,co,self.ps.server_port,"fictional observed edit")["status"],"deny")
        self.assertEqual(self.prov.state("doc-a"),(2,"new source revision"))
    def test_revoked_read_and_source_proof_tamper(self):
        p=self.plan("alpha");self.assertIsNotNone(p)
        self.store.delete([{"user":"user:alice","relation":"viewer","object":"document:a"}])
        self.assertIsNone(self.read(n=1));self.assertEqual(self.prov.observation_count,1)
        with sqlite3.connect(self.d/"broker.sqlite") as c:c.execute("UPDATE observation_v83 SET receipt_digest='invalid'")
        self.assertIsNone(self.b.current_ref(self.p,"revision"));self.assertFalse(self.b.approved_context(p))
if __name__=="__main__":unittest.main()
