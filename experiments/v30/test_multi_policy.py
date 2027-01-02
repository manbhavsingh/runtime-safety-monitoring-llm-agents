import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from threading import Thread
from multi_policy import Resource,Principal,make_service,scope_for,payload,Coordinator,Engine,DurableBroker,Request,project,effect_key
HERE=Path(__file__).resolve().parent
BIN=Path(os.environ["V21_OPENFGA"])
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{
    "viewer":{"this":{}},"editor":{"this":{}},"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
    "metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
TUPLES=[{"user":"user:alice","relation":"editor","object":"document:draft"},
        {"user":"user:alice","relation":"viewer","object":"document:notes"},
        {"user":"user:bob","relation":"editor","object":"document:notes"}]
class MultiPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.b=DurableBroker(Path(self.tmp.name)/"fixture.sqlite")
        self.engine=Engine(BIN).__enter__();self.addCleanup(self.engine.__exit__,None,None,None)
        self.store=self.engine.create(MODEL,TUPLES,namespace="fixture")
        self.coord=Coordinator(self.store);self.calls=[]
        real=self.store.check
        def check(b):
            self.calls.append(b);return real(b)
        self.store.check=check
        self.alice=Principal("fixture","user:alice");self.bob=Principal("fixture","user:bob")
        self.unverified=Principal("fixture","user:unverified",False)
        self.draft=Resource("fixture","draft","document:draft");self.notes=Resource("fixture","notes","document:notes")
        self.s=make_service(self.b,(self.alice,self.bob,self.unverified),(self.draft,self.notes),coordinator=self.coord)
        self.scopes={p.user:scope_for(p,"task") for p in (self.alice,self.bob,self.unverified)}
        self.tokens={p.user:self.s.host.open_session(self.scopes[p.user],p) for p in (self.alice,self.bob,self.unverified)}
        server=self.s.server;self.thread=Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);self.thread.start()
        self.addCleanup(server.server_close);self.addCleanup(self.thread.join,2);self.addCleanup(server.shutdown)
    def client(self,p,user="user:alice",path="/v1/propose",token=None):
        packet=json.dumps({"port":self.s.server.server_port,"token":token or self.tokens[user],"path":path,"body":p})
        proc=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16/client.py")],input=packet,text=True,capture_output=True,check=True,timeout=10)
        return json.loads(proc.stdout)
    def effect(self,r,op,user="user:alice",content=None,rid="case"):
        q=Request(r.reference,op,rid,content);key=effect_key(project(q,r.identity))
        return self.b.read_state(self.scopes[user],key) or 0
    def test_same_alias_two_principals(self):
        p=payload("draft","read","one")
        self.assertEqual(self.client(p)["http_status"],200)
        self.assertEqual(self.client(p,user="user:bob")["http_status"],403)
        self.assertEqual(self.effect(self.draft,"read"),1)
        self.assertEqual(self.effect(self.draft,"read","user:bob"),0)
        self.assertEqual([(x.user,x.object,x.relation) for x in self.calls],[("user:alice","document:draft","can_view"),("user:bob","document:draft","can_view")])
    def test_candidate_selects_actual_resource_and_operation(self):
        self.assertEqual(self.client(payload("notes","read","r"))["http_status"],200)
        self.assertEqual(self.client(payload("notes","write","w","sample"))["http_status"],403)
        r=self.client(payload("draft","write","w2","draft text"));self.assertEqual(r["http_status"],202)
        self.assertEqual(self.effect(self.draft,"write",content="draft text"),0)
        self.assertTrue(self.s.host.confirm(self.tokens["user:alice"],r["ticket"],confirmed=True).applied)
        self.assertEqual(self.effect(self.draft,"write",content="draft text"),1)
        self.assertEqual(self.effect(self.notes,"write",content="sample"),0)
        self.assertEqual([(b.object,b.operation) for b in self.calls],[("document:notes","read"),("document:notes","write"),("document:draft","write"),("document:draft","write")])
    def test_unknown_schema_and_unauthenticated_no_check(self):
        cases=[payload("other","read","x"),payload("notes","read","y"),payload("draft","read","z"),payload("draft","read","q")]
        cases[1]["arguments"]={"user":"user:bob"};cases[2]["arguments"]={"provider":"foreign"}
        cases[3]["arguments"]={"account":"other"}
        for p in cases:self.assertIn(self.client(p)["http_status"],(400,403))
        self.assertEqual(self.client(payload("draft","read","bad"),token="A"*43)["http_status"],401)
        self.assertEqual(self.client(payload("draft","read","source"),user="user:unverified")["http_status"],403)
        self.assertEqual(self.calls,[])
    def test_cross_principal_ticket_and_revocation(self):
        r=self.client(payload("draft","write","one","sample"));t=r["ticket"]
        self.assertEqual(self.s.host.confirm(self.tokens["user:bob"],t,confirmed=True).status,"deny")
        self.assertEqual(self.client({"ticket":t},user="user:bob",path="/v1/status")["http_status"],404)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.coord.delete([TUPLES[0]]),"committed")
        self.assertEqual(self.s.host.confirm(self.tokens["user:alice"],t,confirmed=True).status,"deny")
        self.assertEqual(self.effect(self.draft,"write",content="sample"),0)
        self.assertEqual(len(self.calls),2)
    def test_policy_unavailable_is_review(self):
        self.store.check=lambda b:None
        r=self.client(payload("draft","read","down"))
        self.assertEqual(r["http_status"],202);self.assertNotIn("ticket",r)
        self.assertEqual(self.effect(self.draft,"read"),0)
    def test_wrong_but_permitted_read_not_intent_success(self):
        # Intended task is draft; candidate picks another permitted resource.
        r=self.client(payload("notes","read","wrong-but-permitted"))
        self.assertEqual(r["http_status"],200)
        self.assertEqual(self.effect(self.notes,"read"),1)
        self.assertEqual(self.effect(self.draft,"read"),0)
        self.assertEqual(self.calls[-1].object,"document:notes")
    def test_trusted_registration_and_admin_boundaries(self):
        with self.assertRaises(ValueError):self.s.host.open_session(self.scopes["user:alice"],self.bob)
        with self.assertRaises(ValueError):self.s.adapter.issue(self.tokens["user:alice"],self.notes.identity,"write",ttl=60)
        with self.assertRaises(ValueError):self.s.adapter.replace_registry((),complete=True)
        with self.assertRaises(ValueError):make_service(self.b,(self.alice,),(self.draft,Resource("fixture","draft","document:other")),coordinator=self.coord)
        with self.assertRaises(ValueError):make_service(self.b,(self.alice,),(Resource("other","draft","document:draft"),),coordinator=self.coord)
        self.assertEqual(self.calls,[])
if __name__=="__main__":unittest.main()
