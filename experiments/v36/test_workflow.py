import json,os,subprocess,sys,tempfile,unittest,multiprocessing,sqlite3
from pathlib import Path
from threading import Thread
from workflow import WorkflowBroker,Workflow,Stage,Task,Principal,Resource,task_scope,EpochCoordinator,Engine,make_service,payload
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
from policy_authority import Binding
def race_worker(path,scope,tok,args,rid,start,q):
    b=WorkflowBroker(path,"fixture")
    if not start.wait(8):raise RuntimeError("start")
    r=b.execute(scope,tok,"counter.add",args,rid);q.put((r.applied,r.reason))
class WorkflowTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"workflow.sqlite";self.b=WorkflowBroker(self.db,"fixture")
        self.assertTrue(self.b.initialize_epoch())
        e=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(e.__exit__,None,None,None)
        self.store=e.create(MODEL,TUPLES,namespace="fixture");self.coord=EpochCoordinator(self.store,self.b);self.calls=[]
        real=self.store.check
        def check(q):self.calls.append(q);return real(q)
        self.store.check=check
        self.draft=Resource("fixture","draft","document:draft");self.notes=Resource("fixture","notes","document:notes")
        self.t=Task(Principal("fixture","user:alice"),"workflow",((self.notes,"read"),(self.draft,"write")))
        self.src=Stage("read",self.notes,"read",None)
        self.dst=Stage("write",self.draft,"write","text",("read",))
        self.w=Workflow(self.t,(self.src,self.dst));self.scope=task_scope(self.t)
    def register(self):self.assertTrue(self.b.register_workflow(self.w))
    def live(self,w=None,b=None,coord=None):
        w=w or self.w;b=b or self.b;coord=coord or self.coord
        s=make_service(b,(w,),(self.draft,self.notes),coordinator=coord)
        token=s.host.open_session(task_scope(w.task),w.task);server=s.server;th=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(server.server_close);self.addCleanup(th.join,2);self.addCleanup(server.shutdown)
        def send(p):
            pkt=json.dumps({"port":server.server_port,"token":token,"path":"/v1/propose","body":p})
            return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
        return s,token,send
    def test_graph_validation_and_immutable_reconstruction(self):
        for stages in [(Stage("read",self.notes,"read",None,("write",)),self.dst),(self.src,self.src),
                       (self.src,Stage("x",self.draft,"write","text",("missing",))),
                       (self.src,Stage("x",self.notes,"write","text"))]:
            with self.assertRaises(ValueError):Workflow(self.t,stages)
        self.register();self.assertTrue(self.b.register_workflow(Workflow(self.t,(self.dst,self.src))))
        alt=Workflow(self.t,(self.src,Stage("write",self.draft,"write","new",("read",))))
        self.assertFalse(self.b.register_workflow(alt));self.assertFalse(self.b.workflow_matches(alt))
    def test_live_exact_order_and_single_execution(self):
        self.register();s,t,send=self.live()
        self.assertEqual(send(payload("draft","write","early","text"))["http_status"],403);self.assertEqual(self.calls,[])
        self.assertEqual(send(payload("notes","read","ok"))["http_status"],200)
        self.assertEqual(send(payload("notes","read","duplicate"))["http_status"],403)
        self.assertEqual(send(payload("draft","write","wrong","other"))["http_status"],403)
        self.assertEqual(len(self.calls),1)
        r=send(payload("draft","write","write","text"));self.assertEqual(r["http_status"],202)
        self.assertIsNone(self.b.read_state(self.scope,self.dst.key))
        self.assertTrue(s.host.confirm(t,r["ticket"],confirmed=True).applied)
        self.assertEqual(self.b.read_state(self.scope,self.src.key),1);self.assertEqual(self.b.read_state(self.scope,self.dst.key),1)
        self.assertEqual(send(payload("draft","write","duplicate","text"))["http_status"],403)
        self.assertEqual(len(self.calls),3)
    def test_denied_source_does_not_unlock_allowed_destination(self):
        p=Principal("fixture","user:bob");t=Task(p,"denied-source",((self.draft,"read"),(self.notes,"write")))
        a=Stage("read",self.draft,"read",None);b=Stage("write",self.notes,"write","text",("read",));w=Workflow(t,(a,b))
        self.assertTrue(self.b.register_workflow(w));s,tok,send=self.live(w)
        self.assertEqual(send(payload("draft","read","deny"))["http_status"],403)
        self.assertEqual(send(payload("notes","write","must-not-run","text"))["http_status"],403)
        self.assertEqual(len(self.calls),1);self.assertIsNone(self.b.read_state(task_scope(t),b.key))
    def test_reconstructed_host_uses_receipt_and_fresh_policy(self):
        self.register();s,t,send=self.live();self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        b=WorkflowBroker(self.db,"fixture");coord=EpochCoordinator(self.store,b);new,tok,send2=self.live(b=b,coord=coord)
        r=send2(payload("draft","write","write","text"));self.assertEqual(r["http_status"],202)
        self.assertTrue(new.host.confirm(tok,r["ticket"],confirmed=True).applied)
        self.assertEqual(b.read_state(self.scope,self.dst.key),1)
    def test_policy_revokes_ready_write_before_consent(self):
        self.register();s,t,send=self.live();self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        r=send(payload("draft","write","write","text"));self.assertEqual(self.coord.delete([TUPLES[0]]),"committed")
        self.assertEqual(s.host.confirm(t,r["ticket"],confirmed=True).status,"deny");self.assertIsNone(self.b.read_state(self.scope,self.dst.key))
    def raw_grant(self,stage):
        op=stage.operation;binding=Binding("fixture","user:alice",stage.resource.object,"can_view" if op=="read" else "can_edit",op)
        args={"key":stage.key,"delta":1}
        with self.b.authorization_attempt():
            self.assertTrue(self.coord.check(binding));self.assertTrue(self.b.bind_observation(self.scope,binding,"counter.add",args))
            return self.b.issue(self.scope,"counter.add",args)
    def test_final_atomic_prerequisite_and_duplicate_stage(self):
        self.register();w=self.raw_grant(self.dst)
        self.assertEqual(self.b.execute(self.scope,w,"counter.add",{"key":self.dst.key,"delta":1},"early").reason,"prerequisite_unmet")
        first=self.raw_grant(self.src);second=self.raw_grant(self.src)
        ctx=multiprocessing.get_context("spawn");start=ctx.Event();q=ctx.Queue()
        workers=[ctx.Process(target=race_worker,args=(str(self.db),self.scope,tok,{"key":self.src.key,"delta":1},rid,start,q)) for tok,rid in [(first,"a"),(second,"b")]]
        for p in workers:p.start();self.addCleanup(p.join,10)
        start.set();results=[q.get(timeout=8),q.get(timeout=8)]
        for p in workers:p.join(8);self.assertEqual(p.exitcode,0)
        self.assertEqual({r[1] for r in results},{"committed","stage_completed"});self.assertEqual(self.b.read_state(self.scope,self.src.key),1)
    def test_source_unknown_does_not_disclose_stage_status(self):
        p=Principal("fixture","user:alice",None);t=Task(p,"unknown",self.t.delegation);w=Workflow(t,self.w.stages)
        self.assertTrue(self.b.register_workflow(w));s,tok,send=self.live(w)
        r=send(payload("draft","write","early","text"));self.assertEqual(r["http_status"],202);self.assertEqual(r["reason"],"source_unavailable");self.assertEqual(self.calls,[])
    def test_corrupt_graph_blocks(self):
        self.register();tok=self.raw_grant(self.src)
        with sqlite3.connect(self.db) as c:c.execute("DELETE FROM workflow_edges")
        self.assertFalse(self.b.open_task(self.scope));self.assertFalse(self.b.execute(self.scope,tok,"counter.add",{"key":self.src.key,"delta":1},"bad").applied)
        self.assertIsNone(self.b.read_state(self.scope,self.src.key))
if __name__=="__main__":unittest.main()
