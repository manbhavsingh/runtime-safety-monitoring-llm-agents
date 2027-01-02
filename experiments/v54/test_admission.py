import json,os,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from threading import Thread
HERE=Path(__file__).resolve().parent
for v in ("v42","v43","v46","v30"):sys.path.insert(0,str(HERE.parent/v))
from pinned import Authority,PinnedCoordinator,make_service,Engine,Task,Resource,task_scope
from recovery import Principal,Binding,payload,Request,project,effect_key
from dataflow import FlowSpec
from projection import ProjectionBroker,ProjectionSpec
from test_multi_policy import MODEL,TUPLES
try:
    from admission import AdmittedProjectionBroker,AdmissionHost,make_admission_server,fingerprint
except ModuleNotFoundError as e:
    if e.name!="admission":raise
    AdmittedProjectionBroker=None

class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(AdmittedProjectionBroker,"task admission review boundary required")
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.path=Path(d.name)/"admission.sqlite"
        self.e=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(self.e.__exit__,None,None,None)
        self.store=self.e.create(MODEL,TUPLES,namespace="fixture");self.auth=Authority.from_store(self.store)
        self.b=AdmittedProjectionBroker(self.path,self.auth);self.assertTrue(self.b.initialize_authority())
        self.coord=PinnedCoordinator(self.store,self.b)
        self.src=Resource("fixture","notes","document:notes");self.dst=Resource("fixture","draft","document:draft");self.resources=(self.src,self.dst)
        self.alice=Principal("fixture","user:alice");self.bob=Principal("fixture","user:bob")
        self.clock=[1.0];self.host=AdmissionHost(self.b,self.resources,monotonic=lambda:self.clock[0],review_ttl=10,session_ttl=100)
        self.ta=self.host.open_session(self.alice);self.tb=self.host.open_session(self.bob)
        self.plan={"source":"notes","destination":"draft","fields":["title"]}
        s=make_admission_server(self.host);self.server=s
        thread=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        self.addCleanup(s.server_close);self.addCleanup(thread.join,2);self.addCleanup(s.shutdown)
    def send(self,body,token=None,path="/v1/propose"):
        pkt=json.dumps({"port":self.server.server_port,"token":token or self.ta,"path":path,"body":body})
        return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
    def nominate(self,token=None,plan=None):
        r=self.send(plan or self.plan,token)
        self.assertEqual(r["http_status"],202);return r["ticket"],self.host.inspect(token or self.ta,r["ticket"])
    def approve(self,token=None,plan=None):
        tok=token or self.ta;ticket,view=self.nominate(tok,plan)
        p=self.host.approve(tok,ticket,fingerprint=view.fingerprint,confirmed=True)
        self.assertEqual(p,view.spec);return p,ticket
    def live(self,p,b=None,coord=None):
        b=b or self.b;coord=coord or self.coord
        s=make_service(b,(p.flow.workflow(),),self.resources,coordinator=coord)
        tok=s.host.open_session(task_scope(p.flow.task),p.flow.task)
        th=Thread(target=s.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(s.server.server_close);self.addCleanup(th.join,2);self.addCleanup(s.server.shutdown)
        def send(q):
            pkt=json.dumps({"port":s.server.server_port,"token":tok,"path":"/v1/propose","body":q})
            return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
        return s,tok,send
    def test_strict_nomination_no_self_approval(self):
        self.assertEqual(self.send(self.plan,"invalid-token")["http_status"],401)
        for bad in [{**self.plan,"principal":"user:bob"},{**self.plan,"confirmed":True},{**self.plan,"source":"unknown"},{**self.plan,"fields":["title","title"]},{**self.plan,"destination":"notes"}]:
            self.assertEqual(self.send(bad)["http_status"],400)
        with self.assertRaises(ValueError):self.host.open_session(Principal("fixture","user:alice",False))
        ticket,review=self.nominate()
        self.assertFalse(self.b.approved(review.spec))
        self.assertEqual(self.send({"ticket":ticket},path="/v1/status")["http_status"],202)
        # The V16 client intentionally rejects unknown paths before transport.
        # Exercise the local server boundary itself with a separate HTTP process.
        pkt=json.dumps({"port":self.server.server_port,"token":self.ta,"ticket":ticket})
        code="import sys,json,http.client; p=json.load(sys.stdin); c=http.client.HTTPConnection('127.0.0.1',p['port'],timeout=3); c.request('POST','/v1/approve',json.dumps({'ticket':p['ticket'],'confirmed':True}),{'Authorization':'Bearer '+p['token'],'Content-Type':'application/json'}); print(c.getresponse().status); c.close()"
        self.assertEqual(subprocess.run([sys.executable,"-B","-c",code],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout.strip(),"404")
        self.assertEqual(self.send({"ticket":ticket},path="/v1/status")["http_status"],202)
        self.assertIsNone(self.host.inspect(self.tb,ticket))
        self.assertIsNone(self.host.approve(self.tb,ticket,fingerprint=review.fingerprint,confirmed=True))
        self.assertFalse(self.b.approved(review.spec))
    def test_reject_changed_preview_refusal_expiry_and_replay(self):
        ticket,view=self.nominate()
        self.assertIsNone(self.host.approve(self.ta,ticket,fingerprint="0"*64,confirmed=True))
        self.assertFalse(self.b.approved(view.spec))
        self.assertIsNone(self.host.approve(self.ta,ticket,fingerprint=view.fingerprint,confirmed=True))
        ticket,view=self.nominate()
        self.assertIsNone(self.host.approve(self.ta,ticket,fingerprint=view.fingerprint,confirmed=False))
        self.assertFalse(self.b.approved(view.spec))
        ticket,view=self.nominate();self.clock[0]=12
        self.assertIsNone(self.host.approve(self.ta,ticket,fingerprint=view.fingerprint,confirmed=True))
        self.assertFalse(self.b.approved(view.spec))
    def test_valid_review_admits_exact_runtime_scope_not_effect(self):
        ticket,view=self.nominate()
        self.assertEqual(view.preview()["fields"],["title"])
        self.assertEqual(view.preview()["principal"],"user:alice")
        p=view.spec
        self.assertFalse(self.b.seed_record(p,{"title":"fictional"}))
        self.assertIsNone(self.b.read_result(task_scope(p.flow.task)))
        self.assertFalse(self.b.approved(p))
        self.assertEqual(self.host.approve(self.ta,ticket,fingerprint=view.fingerprint,confirmed=True),p)
        self.assertTrue(self.b.approved(p))
        self.assertIsNone(self.host.approve(self.ta,ticket,fingerprint=view.fingerprint,confirmed=True))
        self.assertEqual(self.send({"ticket":ticket},path="/v1/status")["reason"],"task_admitted")
        self.assertTrue(self.b.seed_record(p,{"title":"fictional","extra":"unselected"}))
        s,tok,send=self.live(p);r=send(payload("notes","read","read"));self.assertEqual(r["http_status"],200)
        result=self.b.read_result(task_scope(p.flow.task));self.assertEqual(result,'{"title":"fictional"}')
        self.assertEqual(send(payload("draft","write","wrong",'{"title":"fictional","extra":"unselected"}'))["http_status"],403)
        r=send(payload("draft","write","write",result));self.assertEqual(r["http_status"],202)
        self.assertTrue(s.host.confirm(tok,r["ticket"],confirmed=True).applied)
    def test_partial_registration_inert_and_exact_restart(self):
        t=Task(self.alice,"manual-unapproved",((self.src,"read"),(self.dst,"write")))
        p=ProjectionSpec(FlowSpec(t,self.src,self.dst),("title",))
        self.assertFalse(self.b.register_projection(p))
        # Simulate crash after older metadata is registered but before receipt.
        self.assertTrue(ProjectionBroker.register_projection(self.b,p))
        self.assertFalse(self.b.approved(p))
        self.assertFalse(self.b.seed_record(p,{"title":"value"}))
        self.assertEqual(self.b.task_status(t),"unavailable")
        ready,_=self.approve();b=AdmittedProjectionBroker(self.path,self.auth)
        self.assertTrue(b.approved(ready));self.assertFalse(b.approved(p))
        self.assertTrue(b.seed_record(ready,{"title":"fictional"}))
        s,tok,send=self.live(ready,b,PinnedCoordinator(self.store,b))
        self.assertEqual(send(payload("notes","read","read"))["http_status"],200)
    def test_tamper_admission_seal_blocks_outstanding_grant(self):
        p,_=self.approve();scope=task_scope(p.flow.task);self.assertTrue(self.b.seed_record(p,{"title":"fictional"}))
        bind=Binding("fixture","user:alice",self.src.object,"can_view","read");args={"key":p.flow.read_key,"delta":1}
        with self.b.authorization_attempt():
            self.assertTrue(self.coord.check(bind));self.assertTrue(self.b.bind_observation(scope,bind,"counter.add",args))
            tok=self.b.issue(scope,"counter.add",args)
        with sqlite3.connect(self.path) as c:c.execute("UPDATE task_admissions SET seal=?",("0"*64,))
        self.assertFalse(self.b.approved(p))
        self.assertFalse(self.b.execute(scope,tok,"counter.add",args,"read").applied)
        self.assertIsNone(self.b.read_state(scope,p.flow.read_key))
    def test_admission_does_not_override_actual_policy(self):
        p,_=self.approve(self.tb,{"source":"draft","destination":"notes","fields":["title"]})
        self.assertTrue(self.b.seed_record(p,{"title":"fictional"}))
        _,_,send=self.live(p)
        self.assertEqual(send(payload("draft","read","read"))["http_status"],403)
        self.assertEqual(send(payload("notes","write","copy",'{"title":"fictional"}'))["http_status"],403)
        self.assertIsNone(self.b.read_result(task_scope(p.flow.task)))
if __name__=="__main__":unittest.main()
