import json,os,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from threading import Thread
HERE=Path(__file__).resolve().parent
for v in ("v42","v43","v30"):sys.path.insert(0,str(HERE.parent/v))
from pinned import Authority,PinnedCoordinator,make_service,Engine,Binding,Task,Resource,task_scope
from recovery import Principal,Request,project,effect_key,payload
from dataflow import FlowSpec
from test_multi_policy import MODEL,TUPLES
try:
    from projection import ProjectionSpec,ProjectionBroker
except ModuleNotFoundError as e:
    if e.name!="projection":raise
    ProjectionBroker=None

class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(ProjectionBroker,"explicit field projection required")
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"projection.sqlite"
        self.engine=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(self.engine.__exit__,None,None,None)
        self.store=self.engine.create(MODEL,TUPLES,namespace="fixture");self.auth=Authority.from_store(self.store)
        self.b=ProjectionBroker(self.db,self.auth);self.assertTrue(self.b.initialize_authority())
        self.coord=PinnedCoordinator(self.store,self.b)
        self.src=Resource("fixture","notes","document:notes");self.dst=Resource("fixture","draft","document:draft")
        t=Task(Principal("fixture","user:alice"),"project",((self.src,"read"),(self.dst,"write")))
        self.f=FlowSpec(t,self.src,self.dst);self.p=ProjectionSpec(self.f,("title","status"))
        self.scope=task_scope(t);self.assertTrue(self.b.register_projection(self.p))
        self.record={"title":"fictional title","extra":"fictional extra","status":"ready"}
        self.expected='{"status":"ready","title":"fictional title"}'
    def writekey(self,v):return effect_key(project(Request(self.dst.reference,"write","test",v),self.dst.identity))
    def live(self,b=None,coord=None,p=None):
        b=b or self.b;coord=coord or self.coord;p=p or self.p
        s=make_service(b,(p.flow.workflow(),),(self.src,self.dst),coordinator=coord)
        tok=s.host.open_session(task_scope(p.flow.task),p.flow.task)
        th=Thread(target=s.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(s.server.server_close);self.addCleanup(th.join,2);self.addCleanup(s.server.shutdown)
        def send(q):
            pkt=json.dumps({"port":s.server.server_port,"token":tok,"path":"/v1/propose","body":q})
            return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
        return s,tok,send
    def seed_read(self):
        self.assertTrue(self.b.seed_record(self.p,self.record));s,t,send=self.live()
        self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        self.assertEqual(self.b.read_result(self.scope),self.expected);return s,t,send
    def test_exact_projected_snapshot_no_unselected_value_and_approved_copy(self):
        s,t,send=self.seed_read()
        full=json.dumps(self.record,sort_keys=True,separators=(",",":"))
        self.assertNotIn("extra",self.b.read_result(self.scope))
        with sqlite3.connect(self.db) as c:self.assertEqual(c.execute("SELECT value FROM dataflow_snapshots").fetchone()[0],self.expected)
        self.assertEqual(send(payload("draft","write","full",full))["http_status"],403)
        self.assertEqual(send(payload("draft","write","modified",'{"status":"different","title":"fictional title"}'))["http_status"],403)
        r=send(payload("draft","write","exact",self.expected));self.assertEqual(r["http_status"],202)
        self.assertIsNone(self.b.read_state(self.scope,self.writekey(self.expected)))
        self.assertTrue(s.host.confirm(t,r["ticket"],confirmed=True).applied)
        self.assertEqual(self.b.read_state(self.scope,self.writekey(self.expected)),1)
        self.assertIsNone(self.b.read_state(self.scope,self.writekey(full)))
    def test_missing_field_reviews_until_available(self):
        self.assertTrue(self.b.seed_record(self.p,{"title":"fictional title","extra":"fictional extra"}))
        _,_,send=self.live();r=send(payload("notes","read","missing"));self.assertEqual(r["http_status"],202)
        self.assertIsNone(self.b.read_state(self.scope,self.f.read_key));self.assertIsNone(self.b.read_result(self.scope))
        self.assertTrue(self.b.seed_record(self.p,self.record))
        self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        self.assertEqual(self.b.read_result(self.scope),self.expected)
    def test_scope_immutable_and_snapshot_survives_restart(self):
        self.seed_read();b=ProjectionBroker(self.db,self.auth)
        self.assertTrue(b.register_projection(ProjectionSpec(self.f,("status","title"))))
        alt=ProjectionSpec(self.f,("title","status","extra"))
        self.assertFalse(b.register_projection(alt));self.assertFalse(b.seed_record(alt,self.record))
        self.assertTrue(b.seed_record(self.p,{"title":"new","status":"changed","extra":"other"}))
        self.assertEqual(b.read_result(self.scope),self.expected)
        s,t,send=self.live(b,PinnedCoordinator(self.store,b));r=send(payload("draft","write","copy",self.expected))
        self.assertEqual(r["http_status"],202);self.assertTrue(s.host.confirm(t,r["ticket"],confirmed=True).applied)
    def raw_grant(self,key):
        binding=Binding("fixture","user:alice",self.dst.object,"can_edit","write");a={"key":key,"delta":1}
        with self.b.authorization_attempt():
            self.assertTrue(self.coord.check(binding));self.assertTrue(self.b.bind_observation(self.scope,binding,"counter.add",a))
            return self.b.issue(self.scope,"counter.add",a)
    def test_final_boundary_rejects_extra_fields_direct_grant(self):
        self.seed_read();k=self.writekey(json.dumps(self.record,sort_keys=True,separators=(",",":")));tok=self.raw_grant(k)
        self.assertFalse(self.b.execute(self.scope,tok,"counter.add",{"key":k,"delta":1},"extra").applied)
        self.assertIsNone(self.b.read_state(self.scope,k))
    def test_projection_seal_damage_blocks_existing_grant_and_result(self):
        self.seed_read();k=self.writekey(self.expected);tok=self.raw_grant(k)
        with sqlite3.connect(self.db) as c:c.execute("UPDATE projection_meta SET seal=?",("0"*64,))
        self.assertIsNone(self.b.read_result(self.scope))
        self.assertFalse(self.b.execute(self.scope,tok,"counter.add",{"key":k,"delta":1},"write").applied)
        self.assertIsNone(self.b.read_state(self.scope,k))
    def test_schema_rejects_duplicate_fields_and_untyped_source(self):
        for bad in [(),("title","title"),("bad name",),("title",1)]:
            with self.assertRaises(ValueError):ProjectionSpec(self.f,bad)
        for bad in [[],{"title":1},{"title":"x"*1025},{"bad name":"x"}]:
            with self.assertRaises(ValueError):self.b.seed_record(self.p,bad)
        with self.assertRaises(ValueError):self.b.seed_source(self.f,'{"title":"a","title":"b"}')
        self.assertIsNone(self.b.read_result(self.scope))
if __name__=="__main__":unittest.main()
