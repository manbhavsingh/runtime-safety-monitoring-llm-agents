import os,sys,json,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
from threading import Thread
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v38"))
from recovery import (RecoverWorkflowBroker, RecoveryCoordinator, Intent, Task, Principal, Resource,
    Workflow, Stage, task_scope, Engine, Binding, payload)
from policy_authority import Store
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
try:
    from pinned import Authority,PinnedBroker,PinnedCoordinator,make_service
except ModuleNotFoundError as e:
    if e.name!="pinned":raise
    PinnedBroker=None

class PinTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(PinnedBroker,"sealed authority pin implementation required")
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"state.sqlite"
        self.e=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(self.e.__exit__,None,None,None)
        self.store=self.e.create(MODEL,TUPLES,namespace="fixture")
        self.other=self.e.create(MODEL,[],namespace="fixture")
        self.auth=Authority.from_store(self.store)
        self.b=PinnedBroker(self.db,self.auth)
        self.src=Resource("fixture","notes","document:notes")
        self.dst=Resource("fixture","draft","document:draft")
        self.t=Task(Principal("fixture","user:alice"),"pinned",((self.src,"read"),(self.dst,"write")))
        self.w=Workflow(self.t,(Stage("read",self.src,"read",None),Stage("write",self.dst,"write","text",("read",))))
        self.scope=task_scope(self.t);self.binding=Binding("fixture","user:alice","document:notes","can_view","read")
        self.args={"key":self.w.stages[0].key,"delta":1}
    def initialize(self):
        self.assertTrue(self.b.initialize_authority());self.assertFalse(self.b.initialize_authority())
        self.assertTrue(self.b.register_workflow(self.w));return PinnedCoordinator(self.store,self.b)
    def grant(self,coord):
        with self.b.authorization_attempt():
            self.assertTrue(coord.check(self.binding))
            self.assertTrue(self.b.bind_observation(self.scope,self.binding,"counter.add",self.args))
            return self.b.issue(self.scope,"counter.add",self.args)
    def test_actual_legacy_label_ambiguity(self):
        old=RecoverWorkflowBroker(self.db.parent/"legacy.sqlite","fixture")
        self.assertTrue(old.initialize_epoch())
        self.assertTrue(RecoveryCoordinator(self.store,old).check(self.binding))
        self.assertFalse(RecoveryCoordinator(self.other,old).check(self.binding))
    def test_unpinned_bootstrap_and_no_legacy_migration(self):
        self.assertFalse(self.b.register_workflow(self.w))
        self.assertIsNone(self.b.active_epoch())
        self.assertFalse(self.b.initialize_epoch())
        legacy=RecoverWorkflowBroker(self.db.parent/"legacy.sqlite","fixture")
        self.assertTrue(legacy.initialize_epoch())
        self.assertFalse(PinnedBroker(legacy.database,self.auth).initialize_authority())
        self.assertIsNone(PinnedBroker(legacy.database,self.auth).active_epoch())
        self.initialize()
    def test_restart_exact_and_other_store_rejected(self):
        coord=self.initialize();self.assertTrue(coord.check(self.binding))
        b2=PinnedBroker(self.db,self.auth);self.assertEqual(b2.epoch_status(),(1,False))
        self.assertTrue(PinnedCoordinator(self.store,b2).check(self.binding))
        wrong=PinnedBroker(self.db,Authority.from_store(self.other));self.assertIsNone(wrong.active_epoch())
        self.assertFalse(wrong.initialize_authority())
        with self.assertRaises(ValueError):PinnedCoordinator(self.other,self.b)
        with self.assertRaises(ValueError):PinnedCoordinator(self.other,wrong)
        tok=self.grant(coord)
        self.assertFalse(wrong.execute(self.scope,tok,"counter.add",self.args,"bad").applied)
        self.assertTrue(b2.execute(self.scope,tok,"counter.add",self.args,"ok").applied)
        self.assertEqual(b2.read_state(self.scope,self.args["key"]),1)
    def test_same_store_different_model_rejected(self):
        self.initialize()
        mid=self.e.req("POST",f"/stores/{self.store.store}/authorization-models",MODEL)["authorization_model_id"]
        other_model=Store(self.e,self.store.store,mid,self.store.namespace)
        self.assertNotEqual(mid,self.store.model)
        self.assertTrue(other_model.check(self.binding)) # real, but not pinned
        with self.assertRaises(ValueError):PinnedCoordinator(other_model,self.b)
        self.assertIsNone(PinnedBroker(self.db,Authority.from_store(other_model)).active_epoch())
    def test_mutable_original_descriptor_cannot_redirect(self):
        coord=self.initialize()
        self.store.store=self.other.store;self.store.model=self.other.model
        self.assertFalse(self.store.check(self.binding))
        self.assertTrue(coord.check(self.binding))
        with self.assertRaises(ValueError):PinnedCoordinator(self.store,self.b)
    def test_legacy_positive_observation_cannot_issue(self):
        self.initialize()
        with self.b.authorization_attempt():
            self.assertIsNone(RecoveryCoordinator(self.store,self.b).check(self.binding))
            self.assertFalse(self.b.bind_observation(self.scope,self.binding,"counter.add",self.args))
            with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
        self.assertIsNone(self.b.read_state(self.scope,self.args["key"]))
    def test_damaged_pin_blocks_outstanding_grant(self):
        coord=self.initialize();tok=self.grant(coord)
        with sqlite3.connect(self.db) as c:c.execute("UPDATE authority_pin SET seal=?",("0"*64,))
        self.assertIsNone(self.b.active_epoch())
        self.assertFalse(self.b.execute(self.scope,tok,"counter.add",self.args,"attempt").applied)
        self.assertIsNone(self.b.read_state(self.scope,self.args["key"]))
        self.assertFalse(self.b.initialize_authority())
    def test_wrong_mutation_and_live_workflow_with_exact_authority(self):
        coord=self.initialize()
        intent=Intent.from_store(self.other,"write",[TUPLES[0]])
        self.assertIsNone(self.b.begin_intent(intent))
        self.assertEqual(self.b.epoch_status(),(1,False))
        # An actual unrelated policy change on the pinned store still works.
        self.assertEqual(coord.delete([TUPLES[2]]),"committed")
        self.assertEqual(self.b.epoch_status(),(2,False))
        s=make_service(self.b,(self.w,),(self.src,self.dst),coordinator=coord)
        tok=s.host.open_session(self.scope,self.t)
        th=Thread(target=s.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(s.server.server_close);self.addCleanup(th.join,2);self.addCleanup(s.server.shutdown)
        def send(q):
            pkt=json.dumps({"port":s.server.server_port,"token":tok,"path":"/v1/propose","body":q})
            return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
        self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
        r=send(payload("draft","write","write","text"))
        self.assertEqual(r["http_status"],202);self.assertTrue(s.host.confirm(tok,r["ticket"],confirmed=True).applied)
        self.assertEqual(self.b.read_state(self.scope,self.w.stages[0].key),1)
        self.assertEqual(self.b.read_state(self.scope,self.w.stages[1].key),1)

if __name__=="__main__":unittest.main()
