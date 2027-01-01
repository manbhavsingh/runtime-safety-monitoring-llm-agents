import json,os,sqlite3,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from contract import (Field,Tool,Plan,ContractBroker,ContractHost,RuntimeContract,Resource,Principal,
                      Engine,Authority,PinnedBroker,PinnedCoordinator,task_scope,make_server)
from client import call
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},
"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
TUPLE={"user":"user:alice","relation":"editor","object":"document:report"}
class Clock:
    def __init__(self):self.t=1.
    def __call__(self):return self.t
def launch(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):
    s.shutdown();t.join(3);s.server_close()
def proposal(tool="report.prepare",args=None):
    return {"function":tool,"arguments":{"title":"weekly","limit":5,"tags":["sales","report"]} if args is None else args}
class SchemaTests(unittest.TestCase):
    def test_strict_schema_and_exact_preview(self):
        resource=Resource("fixture","report","document:report")
        fields=(Field("title","string"),Field("limit","integer"),Field("tags","list:string",required=False),Field("mode","string",required=False,choices=("draft","preview")))
        t=Tool("report.prepare",resource,fields)
        t2=Tool("report.prepare",resource,tuple(reversed(fields)));self.assertEqual(t.digest,t2.digest)
        self.assertEqual(t.validate({"limit":5,"title":"weekly"}),('{"limit":5,"title":"weekly"}',()))
        self.assertEqual(t.validate({"title":"weekly"})[1],("limit",))
        for args in ({"title":"weekly","limit":True},{"title":"weekly","limit":"5"},{"title":"weekly","limit":5,"extra":1},
                     {"title":"weekly","limit":5,"tags":[{}]},{"title":"weekly","limit":5,"mode":"publish"},
                     {"title":"x"*257,"limit":5},{"title":"weekly","limit":5,"tags":["x"]*17}):
            with self.assertRaises(ValueError):t.validate(args)
        with self.assertRaises(ValueError):Field("arbitrary","object")
class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=os.environ.get("V21_OPENFGA")
        if not path:raise unittest.SkipTest("pinned local engine required")
        cls.engine=Engine(Path(path));cls.engine.__enter__()
    @classmethod
    def tearDownClass(cls):cls.engine.__exit__(None,None,None)
    def setUp(self):
        self.d=TemporaryDirectory();self.addCleanup(self.d.cleanup)
        self.db=Path(self.d.name)/"c.sqlite"
        self.store=self.engine.create(MODEL,[TUPLE],namespace="fixture")
        self.b=ContractBroker(self.db,Authority.from_store(self.store));self.assertTrue(self.b.initialize_authority())
        res=Resource("fixture","report","document:report")
        self.tool=Tool("report.prepare",res,(Field("title","string"),Field("limit","integer"),Field("tags","list:string",required=False)))
        self.other=Tool("report.other",Resource("fixture","other","document:other"),(Field("title","string"),Field("limit","integer")))
        self.c=Clock();self.h=ContractHost(self.b,(self.tool,self.other),monotonic=self.c,review_ttl=5,session_ttl=20)
        self.p=Principal("fixture","user:alice");self.tok=self.h.open_session(self.p);self.t2=self.h.open_session(Principal("fixture","user:bob"))
        self.s=make_server(self.h);self.thread=launch(self.s);self.addCleanup(stop,self.s,self.thread)
    def propose(self,args=None,tok=None):return call(self.s.server_port,tok or self.tok,"/v1/propose",proposal(args=args))
    def approve(self,tok=None):
        tok=tok or self.tok;q=self.propose(tok=tok);self.assertEqual(q["status"],"review")
        view=self.h.inspect(tok,q["ticket"]);self.assertIsNotNone(view)
        plan=self.h.approve(tok,q["ticket"],fingerprint=view.fingerprint,confirmed=True);self.assertIsNotNone(plan)
        self.assertTrue(self.b.approved(plan));return plan
    def count_tasks(self):
        with sqlite3.connect(self.db) as c:return c.execute("SELECT count(*) FROM task_admissions_v61").fetchone()[0]
    def runtime(self,plan,b=None):
        b=b or self.b;co= PinnedCoordinator(self.store,b)
        checks=[];orig=co.check
        def counted(q):
            r=orig(q);checks.append(r);return r
        co.check=counted
        rt=RuntimeContract(b,plan,co,monotonic=self.c)
        s=make_server(rt);th=launch(s);self.addCleanup(stop,s,th)
        tok=rt.open_session();self.addCleanup(rt.close,tok)
        return rt,s,tok,checks
    def act(self,s,tok,args=None,tool="report.prepare",rid="req-1"):
        d=proposal(tool,args);d["request_id"]=rid
        return call(s.server_port,tok,"/v1/propose",d)
    def receipt(self,plan,b=None):return (b or self.b).read_state(task_scope(plan.workflow.task),plan.workflow.stages[0].key) or 0
    def test_missing_invalid_and_no_actor_approval(self):
        q=self.propose({"title":"weekly"});self.assertEqual(q["reason"],"clarification_required");self.assertNotIn("ticket",q);self.assertEqual(q["missing"],["limit"])
        self.assertEqual(self.propose({"title":"weekly","limit":"5"})["status"],"deny")
        self.assertEqual(self.count_tasks(),0)
        q=self.propose();view=self.h.inspect(self.tok,q["ticket"]);self.assertIn("schema_digest",view.preview)
        self.assertIsNone(self.h.approve(self.t2,q["ticket"],fingerprint=view.fingerprint,confirmed=True))
        self.assertEqual(self.count_tasks(),0)
        # The existing client rejects unknown paths itself; raw HTTP separate request tests server boundary.
        import http.client
        c=http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=5)
        c.request("POST","/v1/approve",json.dumps({"ticket":q["ticket"]}),{"Content-Type":"application/json","Authorization":"Bearer "+self.tok})
        self.assertEqual(c.getresponse().status,404);c.close()
        self.assertIsNone(self.h.approve(self.tok,q["ticket"],fingerprint="0"*64,confirmed=True));self.assertEqual(self.count_tasks(),0)
        q=self.propose();v=self.h.inspect(self.tok,q["ticket"]);self.c.t+=6
        self.assertIsNone(self.h.approve(self.tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True));self.assertEqual(self.count_tasks(),0)
    def test_exact_runtime_and_replay(self):
        plan=self.approve();rt,s,tok,checks=self.runtime(plan)
        self.assertEqual(self.receipt(plan),0)
        self.assertEqual(self.act(s,tok,args={"title":"different","limit":5,"tags":["sales","report"]})["reason"],"outside_approved_intent")
        self.assertEqual(self.act(s,tok,tool="report.other")["reason"],"outside_approved_intent")
        self.assertEqual(checks,[])
        q=self.act(s,tok);self.assertEqual(q["status"],"review");self.assertEqual(self.receipt(plan),0)
        self.assertEqual(checks,[True]);self.assertIsNotNone(rt.inspect(tok,q["ticket"]))
        res=rt.confirm(tok,q["ticket"],confirmed=True);self.assertTrue(res.applied);self.assertEqual(self.receipt(plan),1);self.assertEqual(checks,[True,True])
        rt.confirm(tok,q["ticket"],confirmed=True);self.assertEqual(self.receipt(plan),1)
        self.assertEqual(self.act(s,tok,rid="req-2")["status"],"deny");self.assertEqual(self.receipt(plan),1)
    def test_approved_intent_still_requires_policy_and_confirmation(self):
        plan=self.approve(tok=self.t2);rt,s,tok,checks=self.runtime(plan)
        q=self.act(s,tok);self.assertEqual(q["status"],"deny");self.assertEqual(checks,[False]);self.assertEqual(self.receipt(plan),0)
        plan=self.approve();rt,s,tok,checks=self.runtime(plan)
        q=self.act(s,tok);self.assertEqual(q["status"],"review")
        self.assertEqual(rt.coordinator.delete([TUPLE]),"committed")
        r=rt.confirm(tok,q["ticket"],confirmed=True);self.assertFalse(r.applied);self.assertEqual(self.receipt(plan),0)
    def test_refusal_partial_registration_and_wrong_authority(self):
        q=self.propose();v=self.h.inspect(self.tok,q["ticket"])
        self.assertIsNone(self.h.approve(self.tok,q["ticket"],fingerprint=v.fingerprint,confirmed=False))
        self.assertEqual(self.count_tasks(),0)
        q=self.propose();v=self.h.inspect(self.tok,q["ticket"])
        # Simulate trusted registration crash before independent admission seal.
        self.assertTrue(PinnedBroker.register_workflow(self.b,v.plan.workflow))
        self.assertFalse(self.b.approved(v.plan));self.assertEqual(self.receipt(v.plan),0)
        with self.assertRaises(ValueError):RuntimeContract(self.b,v.plan,PinnedCoordinator(self.store,self.b))
        plan=self.approve()
        other_store=self.engine.create(MODEL,[TUPLE],namespace="fixture")
        with self.assertRaises(ValueError):PinnedCoordinator(other_store,self.b)
        rt,s,tok,checks=self.runtime(plan);q=self.act(s,tok)
        self.assertEqual(q["status"],"review")
        r=rt.confirm(tok,q["ticket"],confirmed=False)
        self.assertFalse(r.applied);self.assertEqual(self.receipt(plan),0)
    def test_restart_and_schema_tamper(self):
        plan=self.approve();b=ContractBroker(self.db,Authority.from_store(self.store))
        self.assertTrue(b.approved(plan))
        altered=Tool(self.tool.alias,self.tool.resource,self.tool.fields+(Field("mode","string",required=False),))
        p=Plan(altered,plan.workflow.task,plan.args_json);self.assertFalse(b.approved(p))
        with self.assertRaises(ValueError):RuntimeContract(b,p,PinnedCoordinator(self.store,b))
        with sqlite3.connect(self.db) as c:c.execute("UPDATE task_admissions_v61 SET digest=?",("0"*64,))
        self.assertFalse(b.approved(plan))
        with self.assertRaises(ValueError):RuntimeContract(b,plan,PinnedCoordinator(self.store,b))
if __name__=="__main__":unittest.main()
