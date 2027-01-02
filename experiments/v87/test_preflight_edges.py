"""Fault cases for advisory write preflight: no cached authority."""
import os,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v83"))
from test_observation83 import MODEL,SCHEMA,KEY,start,stop
from preflight87 import PreflightHost
from unify84 import Broker,Runtime,Provider,serve,fetch
from leased_context73 import ContextContract,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server
from client import call

class Edges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("pinned actual policy required")
        cls.e=Engine(Path(p));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);root=Path(d.name);self.clock=[1000]
        self.editor={"user":"user:alice","relation":"editor","object":"document:a"}
        self.store=self.e.create(MODEL,[{"user":"user:alice","relation":"viewer","object":"document:a"},self.editor],namespace="fixture")
        self.b=Broker(root/"broker.sqlite",Authority.from_store(self.store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a"},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
        self.assertTrue(self.b.initialize_authority());self.res=Resource("fixture","a","document:a")
        r=Resolver.from_schema("document.update",SCHEMA,(("alpha",self.res),));self.assertEqual(self.b.initialize_registry(r),1)
        self.co=PinnedCoordinator(self.store,self.b)
        self.h=PreflightHost(self.b,(ContextContract(r,tuple(FieldBinding(*v) for v in (("target","target","user_input","user.form"),("value","value","user_input","user.form"),("expected_version","revision","observed_state","provider.read")))),),self.co)
        self.p=Principal("fixture","user:alice");self.t=self.h.open_session(self.p);self.s=make_server(self.h);th=start(self.s);self.addCleanup(stop,self.s,th)
        self.prov=Provider(root/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0]);self.assertTrue(self.prov.seed("doc-a","initial"));ps=serve(self.prov);pt=start(ps);self.addCleanup(stop,ps,pt)
        for k,v in (("target","alpha"),("value","fictional proposed edit")):
            f=self.b.publish_fact(self.p,k,v,source="user_input",source_id="user.form",expected_version=0);self.assertTrue(self.h.attach_fact(f))
        x=fetch(self.b,PinnedCoordinator(self.store,self.b),self.p,self.res,ps.server_port,expected_version=0);self.assertTrue(self.h.attach_fact(x["fact"]))
    def propose(self):return call(self.s.server_port,self.t,"/v1/propose",{"function":"document.update"})
    def assert_unmodified(self):self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_unknown_or_exception_never_ticket(self):
        for outcome in (None,RuntimeError("fictional unavailable")):
            def injected(q):
                if isinstance(outcome,Exception):raise outcome
                return outcome
            self.co.check=injected
            q=self.propose();self.assertIsNone(q.get("ticket"));self.assertEqual(q["reason"],"preflight_unavailable");self.assert_unmodified()
    def test_context_changed_during_true_preflight_no_ticket(self):
        original=self.co.check
        def mutate(q):
            result=original(q)
            f=self.b.publish_fact(self.p,"value","new fictional proposal",source="user_input",source_id="user.form",expected_version=1)
            self.assertIsNotNone(f);self.assertTrue(self.h.attach_fact(f))
            return result
        self.co.check=mutate
        q=self.propose();self.assertIsNone(q.get("ticket"));self.assertEqual(q["reason"],"preflight_not_permitted");self.assert_unmodified()
    def test_expired_during_true_preflight_no_ticket(self):
        original=self.co.check
        def lapse(q):
            result=original(q);self.clock[0]=1100;return result
        self.co.check=lapse
        q=self.propose();self.assertIsNone(q.get("ticket"));self.assertEqual(q["reason"],"preflight_not_permitted");self.assert_unmodified()
    def test_policy_revoked_after_preflight_no_effect(self):
        q=self.propose();self.assertTrue(q.get("ticket"));v=self.h.inspect(self.t,q["ticket"]);self.assertIsNotNone(v)
        plan=self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertIsNotNone(plan)
        self.store.delete([self.editor])
        co=PinnedCoordinator(self.store,self.b);rt=Runtime(self.b,plan,co);s=make_server(rt);th=start(s);self.addCleanup(stop,s,th);t=rt.open_session();self.addCleanup(rt.close,t)
        out=call(s.server_port,t,"/v1/propose",{"function":"document.update","arguments":plan.preview["arguments"],"request_id":"edge"})
        self.assertFalse(out.get("applied",False));self.assertIsNone(out.get("ticket"));self.assertIsNone(self.b.preview_handoff(plan));self.assert_unmodified()
    def test_fact_changed_after_preflight_refuses_approval(self):
        q=self.propose();v=self.h.inspect(self.t,q["ticket"]);self.assertIsNotNone(v)
        f=self.b.publish_fact(self.p,"value","new fictional proposal",source="user_input",source_id="user.form",expected_version=1);self.assertTrue(self.h.attach_fact(f))
        self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True));self.assert_unmodified()
if __name__=="__main__":unittest.main()
