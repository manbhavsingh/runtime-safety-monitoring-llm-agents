import json,os,sqlite3,threading,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from leased_context73 import (FactBroker,FieldBinding,ContextContract,ContextHost,ContextRuntime,Resolver,Resource,Principal,
    Authority,Engine,PinnedCoordinator,make_server,task_scope)
from registry_epoch import RegistryBroker
from client import call
SCHEMA={"type":"object","required":["target","update"],"additionalProperties":False,
"properties":{"target":{"type":"string"},"update":{"type":"object","required":["label","value"],"additionalProperties":False,
    "properties":{"label":{"type":"string"},"value":{"type":"string"}}}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},
"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
ALIAS="document.update";V={"label":"draft","value":"fictional_context_823"}
def start(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
class LeaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("actual pinned engine required")
        cls.e=Engine(Path(p));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"ctx.sqlite"
        self.store=self.e.create(MODEL,[{"user":"user:alice","relation":"editor","object":"document:a"},{"user":"user:alice","relation":"editor","object":"document:b"}],namespace="fixture")
        self.authority=Authority.from_store(self.store);self.clock=[1000];self.b=FactBroker(self.db,self.authority,clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100});self.assertTrue(self.b.initialize_authority())
        self.p=Principal("fixture","user:alice");self.other=Principal("fixture","user:bob")
        a=Resource("fixture","a","document:a");b=Resource("fixture","b","document:b")
        r=Resolver.from_schema(ALIAS,SCHEMA,(("alpha",a),("beta",b)))
        self.assertEqual(self.b.initialize_registry(r),1)
        self.contract=ContextContract(r,(FieldBinding("target","target","user_input","user.form"),FieldBinding("update","draft","observed_state","app.read")))
        self.h=ContextHost(self.b,(self.contract,));self.s=make_server(self.h);th=start(self.s);self.addCleanup(stop,self.s,th)
        self.t=self.h.open_session(self.p);self.o=self.h.open_session(self.other)
    def fact(self,key,value,source,source_id,n=0,p=None,broker=None,attach=True):
        obj=(broker or self.b).publish_fact(p or self.p,key,value,source=source,source_id=source_id,expected_version=n)
        self.assertIsNotNone(obj)
        if attach:self.assertTrue(self.h.attach_fact(obj))
        return obj
    def seed(self):
        self.fact("target","alpha","user_input","user.form")
        self.fact("draft",V,"observed_state","app.read")
    def propose(self,tok=None,body=None):
        return call(self.s.server_port,tok or self.t,"/v1/propose",body if body is not None else {"function":ALIAS})
    def approved(self):
        q=self.propose();self.assertEqual(q["status"],"review");v=self.h.inspect(self.t,q["ticket"])
        self.assertEqual(v.preview["arguments"],{"target":"alpha","update":V})
        p=self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertIsNotNone(p);return p
    def runtime(self,p,b=None):
        b=b or self.b;co=PinnedCoordinator(self.store,b);orig=co.check;checks=[]
        def counted(q):v=orig(q);checks.append(v);return v
        co.check=counted;rt=ContextRuntime(b,p,co);s=make_server(rt);th=start(s);self.addCleanup(stop,s,th)
        tok=rt.open_session();self.addCleanup(rt.close,tok);return rt,s,tok,co,checks
    def act(self,s,tok,args=None,rid="one"):
        return call(s.server_port,tok,"/v1/propose",{"function":ALIAS,"arguments":args or {"target":"alpha","update":V},"request_id":rid})
    def receipt(self,p):
        return self.b.read_state(task_scope(p.inner.task),p.inner.workflow.stages[0].key) or 0

    def new_broker(self):
        return FactBroker(self.db,self.authority,clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
    def test_deadline_preview_and_refresh(self):
        self.seed();q=self.propose();v=self.h.inspect(self.t,q["ticket"])
        self.assertEqual(v.preview["provenance"]["update"]["issued_ms"],1000)
        self.assertEqual(v.preview["provenance"]["update"]["expires_ms"],1100)
        self.clock[0]=1099;self.assertIsNotNone(self.h.inspect(self.t,q["ticket"]))
        self.clock[0]=1100
        self.assertIsNone(self.h.inspect(self.t,q["ticket"]))
        self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True))
        self.assertEqual(self.propose()["missing"],["/update"])
        self.fact("draft",V,"observed_state","app.read",n=1)
        p=self.approved();rt,s,tok,co,checks=self.runtime(p)
        z=self.act(s,tok);e=rt.inspect(tok,z["ticket"])
        self.assertEqual(e.preview["provenance"]["update"]["expires_ms"],1200)
        self.assertTrue(rt.confirm(tok,z["ticket"],fingerprint=e.fingerprint,confirmed=True).applied)
        self.assertEqual(self.receipt(p),1)
    def test_unrelated_expiration_not_global(self):
        self.fact("unused",7,"observed_state","app.read")
        self.clock[0]=1050;self.seed();p=self.approved();rt,s,tok,co,checks=self.runtime(p)
        self.clock[0]=1100;self.assertIsNone(self.b.current_ref(self.p,"unused"))
        q=self.act(s,tok);v=rt.inspect(tok,q["ticket"])
        self.assertTrue(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        self.assertEqual(self.receipt(p),1)
    def test_pending_effect_expires_and_restart_clock_regression(self):
        self.seed();p=self.approved();rt,s,tok,co,checks=self.runtime(p)
        q=self.act(s,tok);v=rt.inspect(tok,q["ticket"])
        self.clock[0]=1100
        self.assertFalse(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        self.assertEqual(self.receipt(p),0)
        self.clock[0]=1099;b2=self.new_broker()
        self.assertFalse(b2.approved_context(p));self.assertIsNone(b2.current_ref(self.p,"draft"))
        self.assertIsNone(b2.publish_fact(self.p,"draft",V,source="observed_state",source_id="app.read",expected_version=1))
        self.clock[0]=1100
        self.fact("draft",V,"observed_state","app.read",n=1,broker=b2)
        self.assertFalse(self.b.approved_context(p));fresh=self.approved();self.assertTrue(b2.approved_context(fresh))
    def test_expiry_during_positive_check(self):
        self.seed();p=self.approved();rt,s,tok,co,checks=self.runtime(p)
        q=self.act(s,tok);v=rt.inspect(tok,q["ticket"]);old=co.check
        arrived=threading.Event();release=threading.Event();res=[]
        def paused(q):
            ans=old(q);arrived.set()
            if not release.wait(5):raise RuntimeError("fixture timeout")
            return ans
        co.check=paused
        t=Thread(target=lambda:res.append(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)));t.start()
        try:
            self.assertTrue(arrived.wait(5));self.clock[0]=1100
        finally:release.set();t.join(5)
        self.assertFalse(t.is_alive());self.assertFalse(res[0].applied);self.assertEqual(self.receipt(p),0)
        self.assertEqual(checks,[True,True])
    def test_lease_and_watermark_tamper(self):
        self.seed();p=self.approved()
        with sqlite3.connect(self.db) as c:c.execute("UPDATE context_fact_current_v73 SET expires_ms=999999 WHERE key=?",("draft",))
        self.assertFalse(self.b.approved_context(p));self.assertEqual(self.propose()["missing"],["/update"])
        with sqlite3.connect(self.db) as c:c.execute("DELETE FROM context_clock_v73")
        b2=self.new_broker();self.assertIsNone(b2.current_ref(self.p,"target"))
        self.assertFalse(b2.approved_context(p))
    def test_fact_provenance_and_no_actor_args(self):
        q=self.propose();self.assertEqual(q["missing"],["/target","/update"]);self.assertNotIn("ticket",q)
        self.assertEqual(self.propose(body={"function":ALIAS,"arguments":{"target":"alpha","update":V}})["status"],"deny")
        self.fact("target","alpha","user_input","user.form",p=self.other)
        self.fact("draft",V,"user_input","user.form")
        self.fact("target","alpha","user_input","user.form")
        self.assertEqual(self.propose()["missing"],["/update"])
        self.fact("draft",V,"observed_state","app.read",n=1)
        q=self.propose();v=self.h.inspect(self.t,q["ticket"]);self.assertEqual(v.preview["provenance"]["update"]["source_id"],"app.read")
        self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.plan.registry.fingerprint,confirmed=True))
        p=self.approved();rt,s,tok,co,checks=self.runtime(p)
        q=self.act(s,tok,{"target":"beta","update":V});self.assertEqual(q["status"],"deny");self.assertEqual(checks,[])
        q=self.act(s,tok);v=rt.inspect(tok,q["ticket"]);self.assertEqual(v.preview["provenance"]["update"]["version"],2)
        self.assertTrue(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        self.assertEqual(self.receipt(p),1)
        self.assertEqual(self.propose(self.o)["missing"],["/update"])
        for f in self.db.parent.glob("ctx.sqlite*"):self.assertNotIn(V["value"].encode(),f.read_bytes())
        self.assertNotIn(V["value"],json.dumps(self.b.audit_events()))
    def test_selective_invalidation_and_aba(self):
        self.seed();p=self.approved();rt,s,tok,co,checks=self.runtime(p)
        self.fact("unrelated",123,"observed_state","app.read")
        self.assertTrue(self.b.approved_context(p))
        q=self.act(s,tok);rv=rt.inspect(tok,q["ticket"])
        self.fact("draft",{"label":"draft","value":"new fictional context"},"observed_state","app.read",n=1)
        self.assertFalse(rt.confirm(tok,q["ticket"],fingerprint=rv.fingerprint,confirmed=True).applied)
        self.assertEqual(self.receipt(p),0)
        pending=self.propose();v=self.h.inspect(self.t,pending["ticket"])
        self.fact("draft",V,"observed_state","app.read",n=2)
        self.assertIsNone(self.h.approve(self.t,pending["ticket"],fingerprint=v.fingerprint,confirmed=True))
        self.assertFalse(self.b.approved_context(p))
        fresh=self.approved();r,s,t,co,checks=self.runtime(fresh)
        q=self.act(s,t);v=r.inspect(t,q["ticket"])
        self.assertTrue(r.confirm(t,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        self.assertEqual(self.receipt(fresh),1)
        self.assertFalse(RegistryBroker(self.db,self.authority).approved_resolved(fresh.registry))
    def test_revocation_and_malformed_history(self):
        self.seed();p=self.approved()
        self.assertEqual(self.b.revoke_fact(self.p,"draft",expected_version=1),2)
        self.assertFalse(self.b.approved_context(p));self.assertEqual(self.propose()["missing"],["/update"])
        self.assertIsNone(self.b.publish_fact(self.p,"draft",V,source="observed_state",source_id="app.read",expected_version=0))
        self.fact("draft",V,"observed_state","app.read",n=2)
        fresh=self.approved()
        with sqlite3.connect(self.db) as c:c.execute("DELETE FROM context_fact_history_v73 WHERE key=? AND version=3",("draft",))
        self.assertFalse(self.b.approved_context(fresh));self.assertEqual(self.propose()["missing"],["/update"])
    def test_fact_update_in_policy_check_window(self):
        self.seed();p=self.approved();rt,s,tok,co,checks=self.runtime(p);q=self.act(s,tok);v=rt.inspect(tok,q["ticket"])
        old=co.check;arrived=threading.Event();release=threading.Event();res=[]
        def paused(q):
            ans=old(q);arrived.set()
            if not release.wait(5):raise RuntimeError("fixture timeout")
            return ans
        co.check=paused
        t=Thread(target=lambda:res.append(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)));t.start()
        try:
            self.assertTrue(arrived.wait(5))
            b2=self.new_broker();self.fact("draft",{"label":"new","value":"fictional"},"observed_state","app.read",n=1,broker=b2,attach=False)
        finally:release.set();t.join(5)
        self.assertFalse(t.is_alive());self.assertFalse(res[0].applied);self.assertEqual(self.receipt(p),0)
        self.assertEqual(checks,[True,True])

    def test_previous_context_broker_cannot_activate_lease_plan(self):
        self.seed();p=self.approved()
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"v71"))
        from context71 import FactBroker as OldBroker
        old=OldBroker(self.db,self.authority)
        self.assertNotEqual(old.task_status(p.inner.task),"active")
        self.assertFalse(RegistryBroker(self.db,self.authority).approved_resolved(p.registry))
if __name__=="__main__":unittest.main()

