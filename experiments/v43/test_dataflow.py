import os,sys,json,sqlite3,tempfile,unittest,subprocess
from pathlib import Path
from threading import Thread
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v42"))
from pinned import Authority,PinnedCoordinator,make_service,Engine,Binding,Task,Resource,task_scope
sys.path.insert(0,str(HERE.parent/"v38"))
from recovery import Principal,Request,project,effect_key,payload
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
try:
    from dataflow import DataflowBroker,FlowSpec
except ModuleNotFoundError as e:
    if e.name!="dataflow":raise
    DataflowBroker=None

class DataflowTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(DataflowBroker,"runtime lineage implementation required")
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"flow.sqlite"
        self.engine=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(self.engine.__exit__,None,None,None)
        self.store=self.engine.create(MODEL,TUPLES+[{"user":"user:alice","relation":"editor","object":"document:other"}],namespace="fixture")
        self.auth=Authority.from_store(self.store);self.b=DataflowBroker(self.db,self.auth)
        self.assertTrue(self.b.initialize_authority());self.coord=PinnedCoordinator(self.store,self.b)
        self.src=Resource("fixture","notes","document:notes");self.dst=Resource("fixture","draft","document:draft")
        self.alt=Resource("fixture","other","document:other")
        self.t=Task(Principal("fixture","user:alice"),"flow",((self.src,"read"),(self.dst,"write")))
        self.f=FlowSpec(self.t,self.src,self.dst);self.scope=task_scope(self.t)
        self.assertTrue(self.b.register_flow(self.f))
    def write_key(self,value):
        return effect_key(project(Request(self.dst.reference,"write","test",value),self.dst.identity))
    def live(self,b=None,coord=None,f=None):
        b=b or self.b;coord=coord or self.coord;f=f or self.f
        s=make_service(b,(f.workflow(),),(self.src,self.dst,self.alt),coordinator=coord)
        tok=s.host.open_session(task_scope(f.task),f.task)
        th=Thread(target=s.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(s.server.server_close);self.addCleanup(th.join,2);self.addCleanup(s.server.shutdown)
        def send(p):
            pkt=json.dumps({"port":s.server.server_port,"token":tok,"path":"/v1/propose","body":p})
            return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
        return s,tok,send
    def test_read_materializes_exact_runtime_value_and_write_requires_consent(self):
        s,t,send=self.live()
        self.assertIsNone(self.b.read_result(self.scope))
        self.assertEqual(send(payload("draft","write","early","initial"))["http_status"],403)
        self.assertEqual(send(payload("notes","read","missing"))["http_status"],202)
        self.assertIsNone(self.b.read_state(self.scope,self.f.read_key))
        self.assertTrue(self.b.seed_source(self.f,"initial"))
        self.assertTrue(self.b.seed_source(self.f,"observed"))
        self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        value=self.b.read_result(self.scope);self.assertEqual(value,"observed")
        self.assertTrue(self.b.seed_source(self.f,"later"))
        self.assertEqual(self.b.read_result(self.scope),"observed")
        self.assertEqual(send(payload("draft","write","wrong","later"))["http_status"],403)
        self.assertEqual(send(payload("other","write","wrong-target",value))["http_status"],403)
        r=send(payload("draft","write","write",value));self.assertEqual(r["http_status"],202)
        self.assertIsNone(self.b.read_state(self.scope,self.write_key(value)))
        self.assertTrue(s.host.confirm(t,r["ticket"],confirmed=True).applied)
        self.assertEqual(self.b.read_state(self.scope,self.write_key(value)),1)
        self.assertIsNone(self.b.read_state(self.scope,self.write_key("later")))
        self.assertEqual(send(payload("draft","write","duplicate",value))["http_status"],403)
    def test_durable_snapshot_on_reconstruct_and_immutable_scope(self):
        self.assertTrue(self.b.seed_source(self.f,"snapshot"))
        _,_,send=self.live();self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        b=DataflowBroker(self.db,self.auth);coord=PinnedCoordinator(self.store,b)
        self.assertTrue(b.register_flow(self.f))
        with self.assertRaises(ValueError):FlowSpec(self.t,self.src,self.alt)
        self.assertTrue(b.seed_source(self.f,"changed"))
        self.assertEqual(b.read_result(self.scope),"snapshot")
        s,t,send2=self.live(b,coord)
        r=send2(payload("draft","write","copy","snapshot"));self.assertEqual(r["http_status"],202)
        self.assertTrue(s.host.confirm(t,r["ticket"],confirmed=True).applied)
        self.assertEqual(b.read_state(self.scope,self.write_key("snapshot")),1)
    def test_denied_source_separately_allowed_destination(self):
        p=Principal("fixture","user:bob")
        t=Task(p,"denied",((self.dst,"read"),(self.src,"write")))
        f=FlowSpec(t,self.dst,self.src);self.assertTrue(self.b.register_flow(f));self.assertTrue(self.b.seed_source(f,"fictional"))
        s,tok,send=self.live(f=f)
        self.assertEqual(send(payload("draft","read","deny"))["http_status"],403)
        self.assertIsNone(self.b.read_result(task_scope(t)))
        self.assertEqual(send(payload("notes","write","blocked","fictional"))["http_status"],403)
        key=effect_key(project(Request(self.src.reference,"write","id","fictional"),self.src.identity))
        self.assertIsNone(self.b.read_state(task_scope(t),key))
    def test_snapshot_corruption_fails_closed(self):
        self.assertTrue(self.b.seed_source(self.f,"snapshot"))
        _,_,send=self.live();self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        with sqlite3.connect(self.db) as c:c.execute("UPDATE dataflow_snapshots SET value=? WHERE task=?",("damaged",self.scope.task))
        self.assertIsNone(self.b.read_result(self.scope))
        self.assertEqual(send(payload("draft","write","bad","snapshot"))["http_status"],202)
        self.assertIsNone(self.b.read_state(self.scope,self.write_key("snapshot")))
    def test_policy_epoch_change_invalidates_pending_copy(self):
        self.assertTrue(self.b.seed_source(self.f,"snapshot"))
        s,t,send=self.live();self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        r=send(payload("draft","write","write","snapshot"));self.assertEqual(r["http_status"],202)
        self.assertEqual(self.coord.delete([TUPLES[2]]),"committed") # unrelated cooperative change
        self.assertIsNone(self.b.read_result(self.scope))
        self.assertFalse(s.host.confirm(t,r["ticket"],confirmed=True).applied)
        self.assertIsNone(self.b.read_state(self.scope,self.write_key("snapshot")))
        self.assertEqual(send(payload("draft","write","try-new","snapshot"))["http_status"],403)
    def raw_grant(self,resource,op,key):
        bind=Binding("fixture","user:alice",resource.object,"can_view" if op=="read" else "can_edit",op)
        args={"key":key,"delta":1}
        with self.b.authorization_attempt():
            self.assertTrue(self.coord.check(bind))
            self.assertTrue(self.b.bind_observation(self.scope,bind,"counter.add",args))
            return self.b.issue(self.scope,"counter.add",args)
    def test_final_boundary_rejects_direct_wrong_grant(self):
        self.assertTrue(self.b.seed_source(self.f,"snapshot"))
        _,_,send=self.live();self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        key=self.write_key("different")
        tok=self.raw_grant(self.dst,"write",key)
        r=self.b.execute(self.scope,tok,"counter.add",{"key":key,"delta":1},"incorrect")
        self.assertFalse(r.applied);self.assertIsNone(self.b.read_state(self.scope,key))
    def test_read_snapshot_rolls_back_with_counter(self):
        self.assertTrue(self.b.seed_source(self.f,"snapshot"))
        key=self.f.read_key;args={"key":key,"delta":1};tok=self.raw_grant(self.src,"read",key)
        self.b._before_commit=lambda:(_ for _ in ()).throw(RuntimeError("fixture failure"))
        r=self.b.execute(self.scope,tok,"counter.add",args,"read")
        self.assertFalse(r.applied);self.assertEqual(r.reason,"simulation_failed")
        self.assertIsNone(self.b.read_result(self.scope));self.assertIsNone(self.b.read_state(self.scope,key))
        self.b._before_commit=lambda:None
        self.assertTrue(self.b.execute(self.scope,tok,"counter.add",args,"read").applied)
        self.assertEqual(self.b.read_result(self.scope),"snapshot")
if __name__=="__main__":unittest.main()
