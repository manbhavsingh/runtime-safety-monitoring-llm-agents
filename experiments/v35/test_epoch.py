import json,multiprocessing,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from threading import Thread
from policy_epoch import EpochBroker,EpochCoordinator,Task,Principal,Resource,task_scope,Engine,Binding,make_service,payload,Request,project,effect_key
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
def prepared_begin(path,ready,go,started,done,q):
    b=EpochBroker(path,"fixture");ready.set()
    if not go.wait(8):raise RuntimeError("start")
    started.set();q.put(("begin",b.begin_mutation()));done.set()
def effect_worker(path,scope,tok,args,paused,release,q):
    class Pausing(EpochBroker):
        def _before_commit(self):
            paused.set()
            if not release.wait(8):raise RuntimeError("release")
    b=Pausing(path,"fixture");r=b.execute(scope,tok,"counter.add",args,"one")
    q.put(("effect",r.applied,r.reason))
class EpochTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"epoch.sqlite"
        self.b=EpochBroker(self.db,"fixture")
        p=Principal("fixture","user:alice");self.a=Resource("fixture","draft","document:draft");self.n=Resource("fixture","notes","document:notes")
        self.t=Task(p,"task",((self.a,"read"),(self.a,"write"),(self.n,"write")));self.scope=task_scope(self.t)
        self.args={"key":"counter","delta":1}
        e=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(e.__exit__,None,None,None)
        self.store=e.create(MODEL,TUPLES,namespace="fixture");self.coord=EpochCoordinator(self.store,self.b)
    def setup_epoch(self):
        self.assertTrue(self.b.initialize_epoch());self.assertTrue(self.b.register_task(self.t))
    def binding(self):return Binding("fixture","user:alice","document:draft","can_view","read")
    def observe(self):return self.coord.check(self.binding())
    def bind(self):return self.b.bind_observation(self.scope,self.binding(),"counter.add",self.args)
    def grant(self):
        with self.b.authorization_attempt():
            self.assertTrue(self.observe());self.assertTrue(self.bind());return self.b.issue(self.scope,"counter.add",self.args)
    def test_explicit_init_namespace_and_single_use(self):
        self.assertFalse(self.b.register_task(self.t));self.setup_epoch()
        self.assertFalse(self.b.initialize_epoch());wrong=EpochBroker(self.db,"other")
        self.assertIsNone(wrong.active_epoch());self.assertFalse(wrong.initialize_epoch())
        with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
        with self.b.authorization_attempt():
            self.assertTrue(self.observe());self.assertTrue(self.bind());self.b.issue(self.scope,"counter.add",self.args)
            with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
    def test_exact_observation_binding(self):
        self.setup_epoch()
        with self.b.authorization_attempt():
            self.assertTrue(self.observe());self.assertTrue(self.bind())
            with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",{"key":"other","delta":1})
            with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
        with self.b.authorization_attempt():
            self.assertTrue(self.observe());self.assertFalse(self.b.bind_observation(self.scope,Binding("fixture","user:alice","document:notes","can_view","read"),"counter.add",self.args))
            with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
    def test_actual_mutation_invalidates_old_grant_and_observation(self):
        self.setup_epoch();tok=self.grant()
        with self.b.authorization_attempt():
            self.assertTrue(self.observe());self.assertEqual(self.coord.delete([TUPLES[0]]),"committed")
            self.assertEqual(self.b.epoch_status(),(2,False))
            with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
        r=self.b.execute(self.scope,tok,"counter.add",self.args,"stale")
        self.assertFalse(r.applied);self.assertEqual(r.reason,"policy_epoch_unavailable_or_stale")
        self.assertFalse(self.observe());self.assertIsNone(self.b.read_state(self.scope,"counter"))
    def test_blocked_persists_after_unknown_response(self):
        self.setup_epoch();tok=self.grant()
        real=self.store.delete
        def lose(t):
            real(t);raise RuntimeError("synthetic response loss")
        self.store.delete=lose
        self.assertEqual(self.coord.delete([TUPLES[0]]),"unknown")
        new=EpochBroker(self.db,"fixture")
        self.assertEqual(new.epoch_status(),(2,True));self.assertFalse(new.initialize_epoch());self.assertIsNone(new.active_epoch())
        self.assertIsNone(self.coord.check(Binding("fixture","user:alice","document:draft","can_view","read")))
        self.assertFalse(new.execute(self.scope,tok,"counter.add",self.args,"later").applied)
        self.assertIsNone(new.read_state(self.scope,"counter"))
        self.assertEqual(self.coord.write([TUPLES[0]]),"unknown") # no retry
    def test_cross_instance_stale_observation(self):
        self.setup_epoch();other=EpochBroker(self.db,"fixture")
        with self.b.authorization_attempt():
            self.assertTrue(self.observe());rev=other.begin_mutation();self.assertEqual(rev,2)
            self.assertFalse(self.b.retain_observation(1,self.binding()))
            with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
        self.assertIsNone(self.coord.check(Binding("fixture","user:alice","document:draft","can_view","read")))
    def test_commit_before_epoch_block_then_late_denial(self):
        self.setup_epoch();tok=self.grant();other=self.grant()
        ctx=multiprocessing.get_context("spawn");q=ctx.Queue();ready=ctx.Event();go=ctx.Event();started=ctx.Event();done=ctx.Event();paused=ctx.Event();release=ctx.Event()
        mut=ctx.Process(target=prepared_begin,args=(str(self.db),ready,go,started,done,q));mut.start();self.addCleanup(mut.join,10);self.addCleanup(go.set)
        self.assertTrue(ready.wait(8))
        effect=ctx.Process(target=effect_worker,args=(str(self.db),self.scope,tok,self.args,paused,release,q));effect.start();self.addCleanup(effect.join,10);self.addCleanup(release.set)
        self.assertTrue(paused.wait(8));go.set();self.assertTrue(started.wait(8));self.assertFalse(done.wait(.25));release.set()
        results={r[0]:r[1:] for r in (q.get(timeout=8),q.get(timeout=8))}
        effect.join(8);mut.join(8);self.assertEqual((effect.exitcode,mut.exitcode),(0,0))
        self.assertEqual(results,{"effect":(True,"committed"),"begin":(2,)})
        self.assertFalse(self.b.execute(self.scope,other,"counter.add",self.args,"two").applied)
        self.assertEqual(self.b.read_state(self.scope,"counter"),1)
    def test_block_first_denies(self):
        self.setup_epoch();tok=self.grant();self.assertEqual(self.b.begin_mutation(),2)
        self.assertFalse(self.b.execute(self.scope,tok,"counter.add",self.args,"before").applied)
        self.assertIsNone(self.b.read_state(self.scope,"counter"))
    def test_actual_unrelated_mutation_stales_old_grant(self):
        self.setup_epoch();tok=self.grant()
        self.assertEqual(self.coord.delete([TUPLES[2]]),"committed")
        self.assertFalse(self.b.execute(self.scope,tok,"counter.add",self.args,"old").applied)
        fresh=self.grant();self.assertTrue(self.b.execute(self.scope,fresh,"counter.add",self.args,"fresh").applied)
    def live(self):
        self.setup_epoch();s=make_service(self.b,(self.t,),(self.a,self.n),coordinator=self.coord)
        token=s.host.open_session(self.scope,self.t);server=s.server;th=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(server.server_close);self.addCleanup(th.join,2);self.addCleanup(server.shutdown)
        def send(body):
            packet=json.dumps({"port":server.server_port,"token":token,"path":"/v1/propose","body":body})
            p=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=packet,text=True,capture_output=True,check=True,timeout=10)
            return json.loads(p.stdout)
        return s,token,send
    def test_live_read_write_fresh_current_policy(self):
        s,t,send=self.live()
        self.assertEqual(send(payload("notes","write","bad","x"))["http_status"],403)
        self.assertEqual(send(payload("draft","read","read"))["http_status"],200)
        r=send(payload("draft","write","write","x"));self.assertEqual(r["http_status"],202)
        self.assertTrue(s.host.confirm(t,r["ticket"],confirmed=True).applied)
        self.assertEqual(self.b.read_state(self.scope,effect_key(project(Request(self.a.reference,"write","w","x"),self.a.identity))),1)
    def test_live_pending_write_revoked(self):
        s,t,send=self.live();r=send(payload("draft","write","write","x"))
        self.assertEqual(self.coord.delete([TUPLES[0]]),"committed")
        self.assertEqual(s.host.confirm(t,r["ticket"],confirmed=True).status,"deny")
        self.assertIsNone(self.b.read_state(self.scope,effect_key(project(Request(self.a.reference,"write","w","x"),self.a.identity))))
if __name__=="__main__":unittest.main()
