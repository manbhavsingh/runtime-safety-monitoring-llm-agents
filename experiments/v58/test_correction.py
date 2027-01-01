import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from threading import Thread
HERE=Path(__file__).resolve().parent
for v in ("v42","v54","v30"):sys.path.insert(0,str(HERE.parent/v))
from pinned import Authority,PinnedCoordinator,make_service,Engine,Resource,task_scope
from recovery import Principal,payload
from admission import AdmittedProjectionBroker,make_admission_server
from test_multi_policy import MODEL,TUPLES
try:
    from correction import CorrectionHost
except ModuleNotFoundError as e:
    if e.name!="correction":raise
    CorrectionHost=None
class CorrectionTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(CorrectionHost,"trusted correction protocol required")
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.e=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(self.e.__exit__,None,None,None)
        store=self.e.create(MODEL,TUPLES,namespace="fixture")
        self.b=AdmittedProjectionBroker(Path(d.name)/"correction.sqlite",Authority.from_store(store));self.assertTrue(self.b.initialize_authority())
        self.coord=PinnedCoordinator(store,self.b)
        self.rs=(Resource("fixture","notes","document:notes"),Resource("fixture","draft","document:draft"))
        self.clock=[1.0];self.host=CorrectionHost(self.b,self.rs,monotonic=lambda:self.clock[0],review_ttl=10,session_ttl=100)
        self.a=self.host.open_session(Principal("fixture","user:alice"));self.bob=self.host.open_session(Principal("fixture","user:bob"))
        self.s=make_admission_server(self.host);self.serve(self.s)
        self.old={"source":"notes","destination":"draft","fields":["title","extra"]}
        self.new={"source":"notes","destination":"draft","fields":["title"]}
    def serve(self,s):
        th=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(s.server_close);self.addCleanup(th.join,2);self.addCleanup(s.shutdown)
    def send(self,body,token=None,path="/v1/propose",server=None):
        s=server or self.s;pkt=json.dumps({"port":s.server_port,"token":token or self.a,"path":path,"body":body})
        return json.loads(subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout)
    def nominate(self):
        r=self.send(self.old);self.assertEqual(r["http_status"],202)
        t=r["ticket"];return t,self.host.inspect_with_origin(self.a,t)
    def test_reviewer_correction_supersedes_exact_old_preview(self):
        old,v=self.nominate();self.assertEqual(v.origin,"actor_nomination");self.assertFalse(self.b.approved(v.review.spec))
        new,view=self.host.replace(self.a,old,fingerprint=v.review.fingerprint,corrected=self.new)
        self.assertNotEqual(old,new);self.assertEqual(view.origin,"trusted_correction")
        self.assertNotEqual(v.review.spec.flow.task,view.review.spec.flow.task)
        self.assertEqual(view.review.preview()["fields"],["title"])
        self.assertEqual(self.send({"ticket":old},path="/v1/status")["reason"],"superseded")
        self.assertIsNone(self.host.approve(self.a,old,fingerprint=v.review.fingerprint,confirmed=True))
        self.assertFalse(self.b.approved(view.review.spec))
        self.assertFalse(self.b.seed_record(view.review.spec,{"title":"fictional","extra":"unselected"}))
        p=self.host.approve(self.a,new,fingerprint=view.review.fingerprint,confirmed=True)
        self.assertEqual(p,view.review.spec);self.assertTrue(self.b.approved(p));self.assertFalse(self.b.approved(v.review.spec))
        self.assertTrue(self.b.seed_record(p,{"title":"fictional","extra":"unselected"}))
        srv=make_service(self.b,(p.flow.workflow(),),self.rs,coordinator=self.coord);self.serve(srv.server)
        tok=srv.host.open_session(task_scope(p.flow.task),p.flow.task)
        self.assertEqual(self.send(payload("notes","read","read"),tok,server=srv.server)["http_status"],200)
        value=self.b.read_result(task_scope(p.flow.task));self.assertEqual(value,'{"title":"fictional"}')
        r=self.send(payload("draft","write","write",value),tok,server=srv.server);self.assertEqual(r["http_status"],202)
        self.assertTrue(srv.host.confirm(tok,r["ticket"],confirmed=True).applied)
    def test_invalid_cross_owner_stale_or_confirmed_replacement(self):
        old,v=self.nominate()
        self.assertIsNone(self.host.replace(self.bob,old,fingerprint=v.review.fingerprint,corrected=self.new))
        self.assertIsNone(self.host.replace(self.a,old,fingerprint="0"*64,corrected=self.new))
        self.assertIsNone(self.host.replace(self.a,old,fingerprint=v.review.fingerprint,corrected={**self.new,"source":"unknown"}))
        self.assertIsNotNone(self.host.inspect_with_origin(self.a,old))
        p=self.host.approve(self.a,old,fingerprint=v.review.fingerprint,confirmed=True)
        self.assertTrue(self.b.approved(p))
        self.assertIsNone(self.host.replace(self.a,old,fingerprint=v.review.fingerprint,corrected=self.new))
        old,v=self.nominate();self.clock[0]=12
        self.assertIsNone(self.host.replace(self.a,old,fingerprint=v.review.fingerprint,corrected=self.new))
        self.assertFalse(self.b.approved(v.review.spec))
    def test_clarification_requires_separate_approval_and_policy(self):
        t,v=self.host.clarify(self.bob,{"source":"draft","destination":"notes","fields":["title"]})
        self.assertEqual(v.origin,"trusted_clarification");self.assertFalse(self.b.approved(v.review.spec))
        p=self.host.approve(self.bob,t,fingerprint=v.review.fingerprint,confirmed=True)
        self.assertTrue(self.b.approved(p));self.assertTrue(self.b.seed_record(p,{"title":"fictional"}))
        srv=make_service(self.b,(p.flow.workflow(),),self.rs,coordinator=self.coord);self.serve(srv.server)
        tok=srv.host.open_session(task_scope(p.flow.task),p.flow.task)
        self.assertEqual(self.send(payload("draft","read","read"),tok,server=srv.server)["http_status"],403)
        self.assertIsNone(self.b.read_result(task_scope(p.flow.task)))
    def test_network_cannot_replace_pending(self):
        old,v=self.nominate()
        pkt=json.dumps({"port":self.s.server_port,"token":self.a,"ticket":old})
        code="import sys,json,http.client; p=json.load(sys.stdin); c=http.client.HTTPConnection('127.0.0.1',p['port'],timeout=3); c.request('POST','/v1/replace',json.dumps({'ticket':p['ticket']}),{'Authorization':'Bearer '+p['token'],'Content-Type':'application/json'}); print(c.getresponse().status); c.close()"
        self.assertEqual(subprocess.run([sys.executable,"-B","-c",code],input=pkt,text=True,capture_output=True,check=True,timeout=10).stdout.strip(),"404")
        self.assertEqual(self.host.inspect_with_origin(self.a,old),v)
if __name__=="__main__":unittest.main()
