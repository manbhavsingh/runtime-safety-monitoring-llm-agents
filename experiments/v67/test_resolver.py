import json,os,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from resolver import Resolver,ResolvedHost,ResolvedRuntime,ResolvedPlan,Resource,Principal,ContractBroker,Authority,Engine,PinnedCoordinator,make_server,task_scope
from client import call
SCHEMA={"type":"object","required":["target","content"],"additionalProperties":False,
"properties":{"target":{"type":"string"},"content":{"type":"string"}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},
"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
def start(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
class ResolverTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("actual pinned engine required")
        cls.e=Engine(Path(p));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"x.sqlite"
        self.store=self.e.create(MODEL,[{"user":"user:alice","relation":"editor","object":"document:a"},
                                         {"user":"user:bob","relation":"editor","object":"document:b"}],namespace="fixture")
        self.b=ContractBroker(self.db,Authority.from_store(self.store));self.assertTrue(self.b.initialize_authority())
        self.a=Resource("fixture","resource-a","document:a");self.bb=Resource("fixture","resource-b","document:b")
        self.resolver=Resolver.from_schema("document.update",SCHEMA,(("alpha",self.a),("beta",self.bb)))
        self.h=ResolvedHost(self.b,(self.resolver,));self.t=self.h.open_session(Principal("fixture","user:alice"))
        self.s=make_server(self.h);th=start(self.s);self.addCleanup(stop,self.s,th)
    def propose(self,args):return call(self.s.server_port,self.t,"/v1/propose",{"function":"document.update","arguments":args})
    def approve(self,target):
        q=self.propose({"target":target,"content":"fictional content"});self.assertEqual(q["status"],"review")
        v=self.h.inspect(self.t,q["ticket"]);self.assertEqual(v.preview["function"],"document.update");self.assertEqual(v.preview["target_selector"],target)
        p=self.h.approve(self.t,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertIsNotNone(p);return p
    def runtime(self,p):
        co=PinnedCoordinator(self.store,self.b);orig=co.check;checks=[]
        def check(q):v=orig(q);checks.append((q.object,v));return v
        co.check=check;rt=ResolvedRuntime(self.b,p,co);s=make_server(rt);th=start(s);self.addCleanup(stop,s,th)
        tok=rt.open_session();self.addCleanup(rt.close,tok);return rt,s,tok,checks
    def action(self,s,tok,target,rid="r1"):
        return call(s.server_port,tok,"/v1/propose",{"function":"document.update","arguments":{"target":target,"content":"fictional content"},"request_id":rid})
    def receipt(self,p):return self.b.read_state(task_scope(p.nested.inner.task),p.nested.inner.workflow.stages[0].key) or 0
    def test_invalid_target_schema_and_no_actor_approval_route(self):
        for target in (False,{"type":"integer"}):
            schema={"type":"object","required":["target"],"additionalProperties":False,"properties":{"target":target}}
            with self.assertRaises(ValueError):Resolver.from_schema("document.update",schema,(("alpha",self.a),))
        q=self.propose({"target":"alpha","content":"fictional content"})
        import http.client
        conn=http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=5)
        conn.request("POST","/v1/approve",json.dumps({"ticket":q["ticket"]}),{"Authorization":"Bearer "+self.t,"Content-Type":"application/json"})
        self.assertEqual(conn.getresponse().status,404);conn.close()
    def test_target_resolution_and_exact_approval(self):
        q=self.propose({"content":"fictional content"});self.assertEqual(q["missing"],["/target"]);self.assertNotIn("ticket",q)
        q=self.propose({"target":"unknown","content":"fictional content"});self.assertEqual(q["status"],"deny");self.assertNotIn("ticket",q)
        q=self.propose({"target":"alpha","content":"fictional content"});v=self.h.inspect(self.t,q["ticket"])
        self.assertEqual(v.preview["resolved_resource_object"],"document:a")
        self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.nested.fingerprint,confirmed=True))
        p=self.approve("alpha");rt,s,tok,checks=self.runtime(p)
        self.assertEqual(self.action(s,tok,"beta")["status"],"deny");self.assertEqual(checks,[])
        q=self.action(s,tok,"alpha");self.assertEqual(q["status"],"review")
        v=rt.inspect(tok,q["ticket"]);self.assertEqual(v.preview["resolved_resource_object"],"document:a")
        result=rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertTrue(result.applied)
        self.assertEqual(checks,[("document:a",True),("document:a",True)]);self.assertEqual(self.receipt(p),1)
    def test_approved_denied_target_and_rebinding(self):
        p=self.approve("beta");rt,s,tok,checks=self.runtime(p)
        self.assertEqual(self.action(s,tok,"alpha")["status"],"deny");self.assertEqual(checks,[])
        self.assertEqual(self.action(s,tok,"beta")["status"],"deny");self.assertEqual(checks,[("document:b",False)]);self.assertEqual(self.receipt(p),0)
        other=Resolver.from_schema("document.update",SCHEMA,(("alpha",self.bb),("beta",self.a)))
        with self.assertRaises(ValueError):ResolvedPlan(other,p.selector,p.nested)
if __name__=="__main__":unittest.main()
