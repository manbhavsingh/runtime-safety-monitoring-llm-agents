import json,os,subprocess,sys,tempfile,time,unittest,multiprocessing,sqlite3
from pathlib import Path
from threading import Thread
from durable_task import (DurableTaskBroker,Task,Principal,Resource,task_scope,make_service,Coordinator,Engine,
                          payload,Request,project,effect_key)
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES

def fixture():
    p=Principal("fixture","user:synthetic-owner")
    a=Resource("fixture","draft","document:synthetic-draft")
    b=Resource("fixture","notes","document:synthetic-notes")
    return Task(p,"synthetic-task",((a,"read"),(a,"write"),(b,"read"))),a,b
def close_worker(path,scope,signal,done,q):
    signal.set()
    b=DurableTaskBroker(path)
    q.put(("closed",b.close_task(scope)))
    done.set()
def prepared_close_worker(path,scope,ready,go,started,done,q):
    b=DurableTaskBroker(path);ready.set()
    if not go.wait(8):raise RuntimeError("test start timeout")
    started.set();q.put(("closed",b.close_task(scope)));done.set()
def effect_worker(path,scope,token,args,paused,release,q):
    class Pausing(DurableTaskBroker):
        def _before_commit(self):
            paused.set()
            if not release.wait(8):raise RuntimeError("test release timeout")
    b=Pausing(path);r=b.execute(scope,token,"counter.add",args,"effect")
    q.put(("effect",r.applied,r.reason))
def status_worker(path,t,q):
    b=DurableTaskBroker(path);q.put((b.task_status(t),b.open_task(task_scope(t)),b.register_task(t)))
class DurableTaskTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"state.sqlite";self.b=DurableTaskBroker(self.db)
        self.t,self.a,self.c=fixture();self.scope=task_scope(self.t)
        self.args={"key":"synthetic-counter","delta":1}
    def test_explicit_registration_and_no_unknown_grant(self):
        self.assertFalse(self.b.open_task(self.scope))
        with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
        self.assertFalse(self.b.execute(self.scope,"x"*43,"counter.add",self.args,"x").applied)
        self.assertTrue(self.b.register_task(self.t));self.assertTrue(self.b.open_task(self.scope))
        self.assertTrue(self.b.register_task(Task(self.t.principal,self.t.task,tuple(reversed(self.t.delegation)))))
        self.assertEqual(self.b.task_status(self.t),"active")
    def test_claim_changed_never_rebound(self):
        self.assertTrue(self.b.register_task(self.t))
        for alt in (Task(self.t.principal,self.t.task,((self.c,"read"),)),Task(self.t.principal,self.t.task,None),
                    Task(self.t.principal,self.t.task,()),Task(Principal("other","user:synthetic-owner"),self.t.task,())):
            self.assertEqual(task_scope(alt),self.scope)
            self.assertEqual(self.b.task_status(alt),"mismatch")
            self.assertFalse(self.b.register_task(alt))
        missing=Task(self.t.principal,"unknown-delegation",None);empty=Task(self.t.principal,"unknown-delegation",())
        self.assertTrue(self.b.register_task(missing));self.assertEqual(self.b.task_status(empty),"mismatch")
    def test_restart_does_not_resurrect_closed_task(self):
        self.b.register_task(self.t);tok=self.b.issue(self.scope,"counter.add",self.args)
        self.assertTrue(self.b.close_task(self.scope))
        ctx=multiprocessing.get_context("spawn");q=ctx.Queue()
        p=ctx.Process(target=status_worker,args=(str(self.db),self.t,q));p.start();self.addCleanup(p.join,5)
        self.assertEqual(q.get(timeout=8),("closed",False,False));p.join(8);self.assertEqual(p.exitcode,0)
        new=DurableTaskBroker(self.db)
        self.assertFalse(new.execute(self.scope,tok,"counter.add",self.args,"late").applied)
        self.assertIsNone(new.read_state(self.scope,self.args["key"]))
    def test_corrupt_commitment_no_raw_metadata(self):
        self.b.register_task(self.t);tok=self.b.issue(self.scope,"counter.add",self.args)
        with sqlite3.connect(self.db) as con:
            row=con.execute("SELECT claim_tag,seal FROM task_commitments").fetchone()
            self.assertTrue(all(len(x)==64 for x in row))
            self.assertNotIn("synthetic",str(row))
            con.execute("UPDATE task_commitments SET claim_tag=?",("0"*64,))
        self.assertEqual(self.b.task_status(self.t),"unavailable");self.assertFalse(self.b.open_task(self.scope))
        self.assertFalse(self.b.execute(self.scope,tok,"counter.add",self.args,"corrupt").applied)
        with self.assertRaises(ValueError):self.b.issue(self.scope,"counter.add",self.args)
        with sqlite3.connect(self.db) as con:con.execute("UPDATE task_commitments SET seal=?",("é"*64,))
        self.assertFalse(self.b.open_task(self.scope));self.assertFalse(self.b.execute(self.scope,tok,"counter.add",self.args,"unicode").applied)
    def test_legacy_uncommitted_scope_not_adopted(self):
        from durable_broker import DurableBroker
        legacy=DurableBroker(self.db);self.assertTrue(legacy.open_task(self.scope))
        self.assertFalse(self.b.register_task(self.t));self.assertFalse(self.b.open_task(self.scope))
    def test_atomic_cross_process_order(self):
        self.b.register_task(self.t);tok=self.b.issue(self.scope,"counter.add",self.args)
        ctx=multiprocessing.get_context("spawn");q=ctx.Queue();paused=ctx.Event();release=ctx.Event();started=ctx.Event();done=ctx.Event();ready=ctx.Event();go=ctx.Event()
        effect=ctx.Process(target=effect_worker,args=(str(self.db),self.scope,tok,self.args,paused,release,q))
        close=ctx.Process(target=prepared_close_worker,args=(str(self.db),self.scope,ready,go,started,done,q))
        # Initialize revoker first, so contention is specifically close_task,
        # not constructor/schema initialization.
        close.start();self.addCleanup(close.join,10);self.addCleanup(go.set)
        self.assertTrue(ready.wait(8))
        effect.start();self.addCleanup(effect.join,10);self.addCleanup(release.set)
        self.assertTrue(paused.wait(8));go.set()
        self.assertTrue(started.wait(8));self.assertFalse(done.wait(.25));release.set()
        events={r[0]:r[1:] for r in (q.get(timeout=8),q.get(timeout=8))}
        effect.join(8);close.join(8);self.assertEqual((effect.exitcode,close.exitcode),(0,0))
        self.assertEqual(events,{"effect":(True,"committed"),"closed":(True,)})
        self.assertEqual(self.b.read_state(self.scope,self.args["key"]),1)
        self.assertFalse(self.b.execute(self.scope,tok,"counter.add",self.args,"late").applied)
        self.assertEqual(self.b.task_status(self.t),"closed")
    def test_effect_then_close_reverse(self):
        self.b.register_task(self.t);tok=self.b.issue(self.scope,"counter.add",self.args)
        self.b.close_task(self.scope)
        self.assertFalse(self.b.execute(self.scope,tok,"counter.add",self.args,"reverse").applied)
        self.assertIsNone(self.b.read_state(self.scope,self.args["key"]))

class LiveDurableTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/"state.sqlite"
        self.b=DurableTaskBroker(self.db)
        engine=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(engine.__exit__,None,None,None)
        self.store=engine.create(MODEL,TUPLES,namespace="fixture");self.coord=Coordinator(self.store);self.calls=[]
        real=self.store.check
        def check(b):self.calls.append(b);return real(b)
        self.store.check=check
        p=Principal("fixture","user:alice");self.a=Resource("fixture","draft","document:draft");self.c=Resource("fixture","notes","document:notes")
        self.t=Task(p,"task",((self.a,"read"),(self.a,"write"),(self.c,"write")));self.scope=task_scope(self.t)
        self.b.register_task(self.t)
        self.s=make_service(self.b,(self.t,),(self.a,self.c),coordinator=self.coord)
        self.token=self.s.host.open_session(self.scope,self.t)
        server=self.s.server;th=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(server.server_close);self.addCleanup(th.join,3);self.addCleanup(server.shutdown)
    def client(self,body,path="/v1/propose"):
        pkt=json.dumps({"port":self.s.server.server_port,"token":self.token,"path":path,"body":body})
        res=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10)
        return json.loads(res.stdout)
    def effect(self,r,op,content=None):
        q=Request(r.reference,op,"sample",content);return self.b.read_state(self.scope,effect_key(project(q,r.identity))) or 0
    def test_policy_and_scope_still_required(self):
        self.assertEqual(self.client(payload("notes","write","bad","x"))["http_status"],403)
        self.assertEqual(self.calls[-1].object,"document:notes")
        before=len(self.calls);self.assertEqual(self.client(payload("notes","read","bad2"))["http_status"],403)
        self.assertEqual(len(self.calls),before)
        self.assertEqual(self.client(payload("draft","read","ok"))["http_status"],200)
        self.assertEqual(self.effect(self.a,"read"),1)
    def test_pending_write_cross_process_close_then_restart(self):
        r=self.client(payload("draft","write","write","text"));self.assertEqual(r["http_status"],202)
        ctx=multiprocessing.get_context("spawn")
        q=ctx.Queue();started=ctx.Event();done=ctx.Event();p=ctx.Process(target=close_worker,args=(str(self.db),self.scope,started,done,q))
        p.start();self.addCleanup(p.join,8)
        self.assertEqual(q.get(timeout=8),("closed",True));p.join(8);self.assertEqual(p.exitcode,0)
        result=self.s.host.confirm(self.token,r["ticket"],confirmed=True)
        self.assertEqual(result.status,"deny");self.assertEqual(self.effect(self.a,"write","text"),0)
        new=DurableTaskBroker(self.db);service=make_service(new,(self.t,),(self.a,self.c),coordinator=self.coord)
        self.addCleanup(service.server.server_close)
        with self.assertRaises(ValueError):service.host.open_session(self.scope,self.t)
    def test_live_changed_claim_and_unregistered_config_rejected(self):
        t=Task(self.t.principal,self.t.task,((self.c,"read"),));un=Task(self.t.principal,"other",((self.a,"read"),))
        for x in (t,un):
            s=make_service(self.b,(x,),(self.a,self.c),coordinator=self.coord);self.addCleanup(s.server.server_close)
            with self.assertRaises(ValueError):s.host.open_session(task_scope(x),x)
    def test_valid_write_and_fresh_recheck(self):
        r=self.client(payload("draft","write","write","text"));self.assertEqual(r["http_status"],202)
        self.assertEqual(self.effect(self.a,"write","text"),0)
        self.assertTrue(self.s.host.confirm(self.token,r["ticket"],confirmed=True).applied)
        self.assertEqual(len(self.calls),2);self.assertEqual(self.effect(self.a,"write","text"),1)
if __name__=="__main__":unittest.main()
