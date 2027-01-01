"""Trusted task-scope engineering tests against actual local policy."""
import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from threading import Thread
from delegation import Task,make_service,task_scope,Principal,Resource,Coordinator,Engine,DurableBroker,payload,Request,project,effect_key
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v30"))
from test_multi_policy import MODEL,TUPLES
class DelegationTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.b=DurableBroker(Path(d.name)/"fixture.sqlite")
        engine=Engine(Path(os.environ["V21_OPENFGA"])).__enter__();self.addCleanup(engine.__exit__,None,None,None)
        self.store=engine.create(MODEL,TUPLES,namespace="fixture");self.coord=Coordinator(self.store);self.calls=[]
        real=self.store.check
        def check(b):self.calls.append(b);return real(b)
        self.store.check=check
        p=Principal("fixture","user:alice")
        self.draft=Resource("fixture","draft","document:draft");self.notes=Resource("fixture","notes","document:notes")
        self.tasks={k:Task(p,k,s) for k,s in {
         "draft":((self.draft,"read"),(self.draft,"write")),
         "notes":((self.notes,"read"),(self.notes,"write")),
         "broad":((self.draft,"read"),(self.notes,"read")),
         "missing":None,"empty":()}.items()}
        self.service=make_service(self.b,tuple(self.tasks.values()),(self.draft,self.notes),coordinator=self.coord)
        self.tokens={k:self.service.host.open_session(task_scope(t),t) for k,t in self.tasks.items()}
        s=self.service.server;th=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        self.addCleanup(s.server_close);self.addCleanup(th.join,2);self.addCleanup(s.shutdown)
    def client(self,task,body,path="/v1/propose"):
        pkt=json.dumps({"port":self.service.server.server_port,"token":self.tokens[task],"path":path,"body":body})
        pr=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=pkt,text=True,capture_output=True,check=True,timeout=10)
        return json.loads(pr.stdout)
    def effect(self,task,r,op,content=None):
        q=Request(r.reference,op,"sample",content);return self.b.read_state(task_scope(self.tasks[task]),effect_key(project(q,r.identity))) or 0
    def test_same_principal_different_delegated_tasks(self):
        a=payload("notes","read","a")
        self.assertEqual(self.client("draft",a)["http_status"],403);self.assertEqual(len(self.calls),0)
        self.assertEqual(self.client("notes",a)["http_status"],200);self.assertEqual(len(self.calls),1)
        self.assertEqual(self.effect("draft",self.notes,"read"),0);self.assertEqual(self.effect("notes",self.notes,"read"),1)
    def test_missing_and_empty_scope(self):
        a=payload("draft","read","r")
        self.assertEqual(self.client("missing",a)["http_status"],202)
        self.assertEqual(self.client("empty",a)["http_status"],403)
        self.assertEqual(self.calls,[])
    def test_delegation_does_not_override_policy(self):
        a=payload("notes","write","r","text")
        self.assertEqual(self.client("notes",a)["http_status"],403)
        self.assertEqual(self.calls[-1].object,"document:notes");self.assertEqual(self.effect("notes",self.notes,"write","text"),0)
    def test_write_consent_and_scope_revoke(self):
        a=payload("draft","write","r","text")
        r=self.client("draft",a);t=r["ticket"];self.assertEqual(self.effect("draft",self.draft,"write","text"),0)
        self.assertEqual(self.service.host.confirm(self.tokens["notes"],t,confirmed=True).status,"deny")
        with self.assertRaises(ValueError):self.service.host.open_session(task_scope(self.tasks["draft"]),self.tasks["draft"])
        self.service.adapter.revoke_task(self.tokens["draft"])
        self.assertEqual(self.client("draft",payload("draft","read","new"))["http_status"],403)
        self.assertEqual(self.service.host.confirm(self.tokens["draft"],t,confirmed=True).status,"deny")
        self.assertEqual(self.effect("draft",self.draft,"write","text"),0)
        self.assertEqual(len(self.calls),1)
        self.service.host.close(self.tokens["draft"])
        with self.assertRaises(ValueError):self.service.host.open_session(task_scope(self.tasks["draft"]),self.tasks["draft"])
    def test_exact_write_and_no_replay(self):
        p=payload("draft","write","r","text")
        r=self.client("draft",p);t=r["ticket"]
        self.assertTrue(self.service.host.confirm(self.tokens["draft"],t,confirmed=True).applied)
        self.service.host.confirm(self.tokens["draft"],t,confirmed=True)
        self.assertEqual(self.effect("draft",self.draft,"write","text"),1);self.assertEqual(len(self.calls),2)
    def test_broad_task_remaining_intent_limit(self):
        self.assertEqual(self.client("broad",payload("notes","read","a"))["http_status"],200)
        self.assertEqual(self.effect("broad",self.notes,"read"),1);self.assertEqual(self.effect("broad",self.draft,"read"),0)
        self.assertEqual(self.client("broad",payload("draft","write","b","x"))["http_status"],403)
    def test_client_scope_forgery_and_wrong_task_binding(self):
        p=payload("notes","read","r");p["arguments"]={"task_scope":"all"}
        self.assertEqual(self.client("draft",p)["http_status"],403);self.assertEqual(self.calls,[])
        with self.assertRaises(ValueError):self.service.host.open_session(task_scope(self.tasks["draft"]),self.tasks["notes"])
        fake=Task(self.tasks["draft"].principal,"draft",((self.notes,"read"),))
        with self.assertRaises(ValueError):self.service.host.open_session(task_scope(fake),fake)
        with self.assertRaises(ValueError):self.service.adapter.issue(self.tokens["draft"],self.notes.identity,"read",ttl=60)
if __name__=="__main__":unittest.main()
