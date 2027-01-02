import json,os,sqlite3,threading,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from registry_epoch import (RegistryBroker,RegistryHost,RegistryRuntime,Resolver,RegistryPlan,Resource,Principal,
    Authority,Engine,PinnedCoordinator,make_server,task_scope)
from contract import ContractBroker
from client import call
SCHEMA={"type":"object","required":["target","content"],"additionalProperties":False,
"properties":{"target":{"type":"string"},"content":{"type":"string"}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},
"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
ALIAS="document.update"
def start(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
class RegistryEpochTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("pinned actual policy required")
        cls.e=Engine(Path(p));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"epoch.sqlite"
        self.store=self.e.create(MODEL,[{"user":"user:alice","relation":"editor","object":"document:a"},{"user":"user:alice","relation":"editor","object":"document:b"}],namespace="fixture")
        self.authority=Authority.from_store(self.store);self.b=RegistryBroker(self.db,self.authority);self.assertTrue(self.b.initialize_authority())
        self.a=Resource("fixture","resource-a","document:a");self.z=Resource("fixture","resource-b","document:b")
        self.old=Resolver.from_schema(ALIAS,SCHEMA,(("alpha",self.a),("beta",self.z)))
        self.new=Resolver.from_schema(ALIAS,SCHEMA,(("alpha",self.z),("beta",self.a)))
        self.other=Resolver.from_schema("document.other",SCHEMA,(("alpha",self.a),("beta",self.z)))
        self.assertEqual(self.b.initialize_registry(self.old),1);self.assertEqual(self.b.initialize_registry(self.other),1)
        self.h,self.s,self.t=self.host((self.old,self.other))
    def host(self,rs):
        h=RegistryHost(self.b,rs);s=make_server(h);t=start(s);self.addCleanup(stop,s,t)
        tok=h.open_session(Principal("fixture","user:alice"));self.addCleanup(h.close_session,tok);return h,s,tok
    def propose(self,s,tok,alias=ALIAS,target="alpha"):
        return call(s.server_port,tok,"/v1/propose",{"function":alias,"arguments":{"target":target,"content":"fictional nested update"}})
    def approve(self,h=None,s=None,tok=None,alias=ALIAS,target="alpha"):
        h=h or self.h;s=s or self.s;tok=tok or self.t
        q=self.propose(s,tok,alias,target);self.assertEqual(q["status"],"review")
        v=h.inspect(tok,q["ticket"]);self.assertEqual(v.preview["function"],alias)
        p=h.approve(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertIsNotNone(p);return p
    def runtime(self,p,b=None):
        b=b or self.b;co=PinnedCoordinator(self.store,b);checks=[];orig=co.check
        def counted(q):v=orig(q);checks.append((q.object,v));return v
        co.check=counted;rt=RegistryRuntime(b,p,co);s=make_server(rt);th=start(s);self.addCleanup(stop,s,th)
        tok=rt.open_session();self.addCleanup(rt.close,tok);return rt,s,tok,co,checks
    def act(self,s,tok,alias=ALIAS,target="alpha",rid="one"):
        return call(s.server_port,tok,"/v1/propose",{"function":alias,"arguments":{"target":target,"content":"fictional nested update"},"request_id":rid})
    def count(self,p):
        q=p.resolved.nested.inner
        return self.b.read_state(task_scope(q.task),q.workflow.stages[0].key) or 0
    def rotate(self):return RegistryBroker(self.db,self.authority).rotate_registry(self.old,self.new,expected_generation=1)
    def test_stale_approval_and_fresh_descriptor(self):
        q=self.propose(self.s,self.t);v=self.h.inspect(self.t,q["ticket"]);self.assertEqual(v.preview["registry_generation"],1)
        p=self.approve();rt,s,tok,co,checks=self.runtime(p)
        q2=self.act(s,tok);review=rt.inspect(tok,q2["ticket"]);self.assertEqual(self.count(p),0)
        self.assertIsNone(self.b.initialize_registry(self.old));self.assertIsNone(self.b.rotate_registry(self.old,self.new,expected_generation=99))
        self.assertEqual(self.rotate(),2)
        self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True))
        self.assertFalse(rt.confirm(tok,q2["ticket"],fingerprint=review.fingerprint,confirmed=True).applied)
        self.assertEqual(self.count(p),0);self.assertFalse(self.b.approved_resolved(p))
        self.assertEqual(self.act(s,tok,rid="stale")["status"],"deny")
        with self.assertRaises(ValueError):RegistryRuntime(self.b,p,PinnedCoordinator(self.store,self.b))
        h,n,nt=self.host((self.new,));fresh=self.approve(h,n,nt);newrt,rs,rtok,_,cs=self.runtime(fresh)
        self.assertEqual(fresh.preview["resolved_resource_object"],"document:b")
        self.assertEqual(self.act(rs,rtok,target="beta")["status"],"deny");self.assertEqual(cs,[])
        q=self.act(rs,rtok);v=newrt.inspect(rtok,q["ticket"])
        self.assertTrue(newrt.confirm(rtok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        self.assertEqual(self.count(fresh),1)
        self.assertEqual(self.b.rotate_registry(self.new,self.old,expected_generation=2),3)
        self.assertFalse(self.b.approved_resolved(p));self.assertFalse(self.b.approved_resolved(fresh))
    def test_rotation_between_registration_and_binding_and_stale_status(self):
        from unittest.mock import patch
        from pinned import PinnedBroker
        q=self.propose(self.s,self.t);v=self.h.inspect(self.t,q["ticket"])
        pending=self.propose(self.s,self.t)
        original=PinnedBroker.register_workflow
        def rotate_after_workflow(b,w):
            ok=original(b,w);self.assertTrue(ok);self.assertEqual(self.rotate(),2);return ok
        with patch.object(PinnedBroker,"register_workflow",rotate_after_workflow):
            self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True))
        self.assertFalse(self.b.approved_resolved(v.plan));self.assertEqual(self.count(v.plan),0)
        p=call(self.s.server_port,self.t,"/v1/status",{"ticket":pending["ticket"]})
        self.assertEqual(p["reason"],"registry_stale")
    def test_terminal_admission_status_is_not_current_authority(self):
        q=self.propose(self.s,self.t);v=self.h.inspect(self.t,q["ticket"])
        self.assertIsNotNone(self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True))
        self.assertEqual(call(self.s.server_port,self.t,"/v1/status",{"ticket":q["ticket"]})["status"],"allow")
        self.assertEqual(self.rotate(),2)
        p=call(self.s.server_port,self.t,"/v1/status",{"ticket":q["ticket"]})
        self.assertEqual(p["status"],"deny");self.assertEqual(p["reason"],"admission_stale_or_closed")
    def test_rotation_after_positive_check_before_grant(self):
        p=self.approve();rt,s,tok,co,checks=self.runtime(p);q=self.act(s,tok);v=rt.inspect(tok,q["ticket"])
        arrived=threading.Event();release=threading.Event();old=co.check
        def paused(q):
            val=old(q);arrived.set()
            if not release.wait(5):raise RuntimeError("test timeout")
            return val
        co.check=paused;results=[]
        th=Thread(target=lambda:results.append(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)));th.start()
        try:
            self.assertTrue(arrived.wait(5));self.assertEqual(self.rotate(),2)
        finally:release.set();th.join(5)
        self.assertFalse(th.is_alive());self.assertFalse(results[0].applied);self.assertEqual(self.count(p),0)
        self.assertEqual(checks,[("document:a",True),("document:a",True)])
    def test_effect_commit_serializes_rotation(self):
        p=self.approve();rt,s,tok,co,checks=self.runtime(p);q=self.act(s,tok);v=rt.inspect(tok,q["ticket"])
        other=RegistryBroker(self.db,self.authority)
        inside=threading.Event();release=threading.Event();finished=threading.Event();results=[];rot=[]
        def paused():
            inside.set()
            if not release.wait(5):raise RuntimeError("test timeout")
        self.b._before_commit=paused
        act=Thread(target=lambda:results.append(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)));act.start()
        def change():
            rot.append(other.rotate_registry(self.old,self.new,expected_generation=1));finished.set()
        try:
            self.assertTrue(inside.wait(5));ch=Thread(target=change);ch.start()
            self.assertFalse(finished.wait(.08))
        finally:release.set();act.join(5)
        ch.join(5);self.assertFalse(act.is_alive());self.assertFalse(ch.is_alive())
        self.assertTrue(results[0].applied);self.assertEqual(rot,[2]);self.assertEqual(self.count(p),1)
        self.assertFalse(self.b.approved_resolved(p));self.assertEqual(self.act(s,tok,rid="stale")["status"],"deny")
    def test_tamper_history_and_noninterference(self):
        p=self.approve();other=self.approve(alias="document.other")
        self.assertEqual(self.rotate(),2);self.assertFalse(self.b.approved_resolved(p));self.assertTrue(self.b.approved_resolved(other))
        # Existing older V61 class cannot enroll these new tasks.
        older=ContractBroker(self.db,self.authority);self.assertFalse(older.approved(other.resolved.nested.inner))
        with sqlite3.connect(self.db) as c:c.execute("DELETE FROM registry_history_v68 WHERE alias=? AND generation=2",(ALIAS,))
        self.assertIsNone(self.b.registry_state(ALIAS));self.assertIsNone(self.b.initialize_registry(self.old))
        self.assertIsNone(self.b.rotate_registry(self.new,self.old,expected_generation=2))
        self.assertTrue(self.b.approved_resolved(other))
    def test_actor_cannot_approve_rotate_or_swap_fingerprint(self):
        q=self.propose(self.s,self.t);v=self.h.inspect(self.t,q["ticket"])
        self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.plan.resolved.fingerprint,confirmed=True))
        import http.client
        for path in ("/v1/approve","/v1/rotate"):
            c=http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=5)
            c.request("POST",path,json.dumps({}),{"Authorization":"Bearer "+self.t,"Content-Type":"application/json"})
            self.assertEqual(c.getresponse().status,404);c.close()
if __name__=="__main__":unittest.main()
