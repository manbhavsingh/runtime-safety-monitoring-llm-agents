import os,tempfile,unittest,sqlite3,sys,json,subprocess
from threading import Thread
from pathlib import Path
from recovery import RecoverBroker,RecoveryCoordinator,Intent,Task,Principal,Resource,task_scope,Engine,Binding,static_read,RecoverWorkflowBroker,Workflow,Stage,make_service,payload,Request,project,effect_key
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
class RecoveryTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"state.sqlite"
        self.b=RecoverBroker(self.db,"fixture");self.assertTrue(self.b.initialize_epoch())
        e=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(e.__exit__,None,None,None)
        self.store=e.create(MODEL,TUPLES,namespace="fixture");self.coord=RecoveryCoordinator(self.store,self.b)
        p=Principal("fixture","user:alice");r=Resource("fixture","draft","document:draft")
        self.t=Task(p,"recovery",((r,"read"),));self.scope=task_scope(self.t);self.assertTrue(self.b.register_task(self.t))
        self.binding=Binding("fixture","user:alice","document:draft","can_view","read")
        self.args={"key":"fixture","delta":1}
    def grant(self):
        with self.b.authorization_attempt():
            self.assertTrue(self.coord.check(self.binding))
            self.assertTrue(self.b.bind_observation(self.scope,self.binding,"counter.add",self.args))
            return self.b.issue(self.scope,"counter.add",self.args)
    def test_known_acknowledged_mutation(self):
        self.assertEqual(self.coord.delete([TUPLES[2]]),"committed")
        self.assertEqual(self.b.epoch_status(),(2,False))
        r=self.b.receipt_status(2);self.assertEqual(r["status"],"acknowledged");self.assertNotIn("user:",str(r))
    def test_actual_lost_response_then_quiescent_recovery_without_replay(self):
        tok=self.grant();real=self.store.delete;mutations=[]
        def lose(t):real(t);mutations.append(1);raise RuntimeError("test wrapper lost success")
        self.store.delete=lose;intent=Intent.from_store(self.store,"delete",[TUPLES[0]])
        self.assertEqual(self.coord.delete([TUPLES[0]]),"unknown")
        b=RecoverBroker(self.db,"fixture");coord=RecoveryCoordinator(self.store,b)
        self.assertEqual(b.epoch_status(),(2,True));self.assertFalse(b.execute(self.scope,tok,"counter.add",self.args,"blocked").applied)
        self.assertEqual(b.receipt_status(2)["status"],"pending")
        realreq=self.store.engine.req;reads=[]
        def observe(method,path,body):
            if path.endswith("/read"):reads.append(1)
            return realreq(method,path,body)
        self.store.engine.req=observe
        self.assertEqual(coord.recover(intent,quiescent=False),"blocked")
        self.assertEqual(coord.recover(Intent.from_store(self.store,"write",[TUPLES[0]]),quiescent=True),"blocked")
        self.assertEqual(coord.recover(Intent.from_store(self.store,"delete",[TUPLES[1]]),quiescent=True),"blocked")
        self.assertEqual(reads,[])
        # The trusted test observed real() return before injecting wrapper loss.
        self.assertEqual(coord.recover(intent,quiescent=True),"reconciled")
        self.assertEqual(len(reads),1);self.assertEqual(len(mutations),1)
        self.assertEqual(b.epoch_status(),(2,False));self.assertEqual(b.receipt_status(2)["status"],"reconciled")
        self.assertFalse(b.execute(self.scope,tok,"counter.add",self.args,"old").applied);self.assertFalse(coord.check(self.binding))
        self.assertEqual(coord.recover(intent,quiescent=True),"blocked");self.assertEqual(len(mutations),1)
    def test_lost_before_mutation_stays_blocked(self):
        intent=Intent.from_store(self.store,"delete",[TUPLES[0]])
        self.store.delete=lambda t:(_ for _ in ()).throw(RuntimeError("not sent"))
        self.assertEqual(self.coord.delete([TUPLES[0]]),"unknown")
        self.assertTrue(static_read(self.store,TUPLES[0]))
        self.assertEqual(self.coord.recover(intent,quiescent=True),"blocked")
        self.assertEqual(self.b.epoch_status(),(2,True));self.assertIsNone(self.coord.check(self.binding))
    def test_wrong_store_model_and_ambiguous_read(self):
        intent=Intent.from_store(self.store,"delete",[TUPLES[0]])
        self.assertEqual(self.b.begin_intent(intent),2)
        self.assertFalse(self.b.finish_mutation(2))
        other=Intent(intent.namespace,intent.store_id,"different-model",intent.operation,intent.tuples)
        self.assertEqual(self.coord.recover(other,quiescent=True),"blocked")
        orig=self.store.engine.req
        for bad in ({"tuples":[],"continuation_token":"next"},
                    {"tuples":[{"key":{**TUPLES[0],"condition":{"name":"unknown"}}}],"continuation_token":""},
                    {"tuples":[]}, {}):
            self.store.engine.req=lambda *args:bad
            self.assertEqual(self.coord.recover(intent,quiescent=True),"blocked")
        self.store.engine.req=orig
        self.assertEqual(self.b.epoch_status(),(2,True))
    def test_write_unknown_actual_readback(self):
        tuple_={"user":"user:alice","object":"document:other","relation":"viewer"};real=self.store.write;calls=[]
        def lose(t):real(t);calls.append(1);raise RuntimeError("ack wrapper")
        self.store.write=lose
        self.assertEqual(self.coord.write([tuple_]),"unknown")
        intent=Intent.from_store(self.store,"write",[tuple_])
        self.assertEqual(self.coord.recover(intent,quiescent=True),"reconciled");self.assertEqual(calls,[1])
        self.assertTrue(static_read(self.store,tuple_))
    def test_live_workflow_paused_then_quiescent_recovery(self):
        b=RecoverWorkflowBroker(self.db.parent/"combined.sqlite","fixture");self.assertTrue(b.initialize_epoch())
        p=Principal("fixture","user:alice");draft=Resource("fixture","draft","document:draft");notes=Resource("fixture","notes","document:notes")
        t=Task(p,"combined",((notes,"read"),(draft,"write")));w=Workflow(t,(Stage("read",notes,"read",None),Stage("write",draft,"write","text",("read",))))
        self.assertTrue(b.register_workflow(w));coord=RecoveryCoordinator(self.store,b);s=make_service(b,(w,),(draft,notes),coordinator=coord);scope=task_scope(t);token=s.host.open_session(scope,t)
        th=Thread(target=s.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start();self.addCleanup(s.server.server_close);self.addCleanup(th.join,2);self.addCleanup(s.server.shutdown)
        def send(p):
            pkt=json.dumps({"port":s.server.server_port,"token":token,"path":"/v1/propose","body":p})
            return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,timeout=10,check=True).stdout)
        self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        real=self.store.delete
        def lose(t):real(t);raise RuntimeError("fixture response loss")
        self.store.delete=lose;intent=Intent.from_store(self.store,"delete",[TUPLES[2]])
        self.assertEqual(coord.delete([TUPLES[2]]),"unknown")
        paused=send(payload("draft","write","pause","text"));self.assertEqual(paused["http_status"],202);self.assertNotIn("ticket",paused)
        self.assertEqual(coord.recover(intent,quiescent=True),"reconciled")
        r=send(payload("draft","write","resume","text"));self.assertEqual(r["http_status"],202);self.assertIn("ticket",r)
        self.assertTrue(s.host.confirm(token,r["ticket"],confirmed=True).applied)
        self.assertEqual(b.read_state(scope,w.stages[0].key),1);self.assertEqual(b.read_state(scope,w.stages[1].key),1)
    def test_receipt_tamper_fails_closed(self):
        tok=self.grant();self.assertEqual(self.coord.delete([TUPLES[2]]),"committed")
        with sqlite3.connect(self.db) as c:c.execute("UPDATE policy_mutation_receipts SET status='pending'")
        self.assertIsNone(self.b.active_epoch());self.assertFalse(self.b.execute(self.scope,tok,"counter.add",self.args,"tampered").applied)
if __name__=="__main__":unittest.main()
