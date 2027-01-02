import os,sqlite3,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from compound103 import *
from operator98 import Operator,new_intent
from demo79 import SCHEMA,KEY,VALUE,actor,start as ss,stop as se
from test_observation83 import MODEL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("actual engine required")
        cls.e=Engine(Path(p));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000];self.provider="fictional-v103"
        self.issuer,self.canceller,self.receipt,self.admin=[Ed25519PrivateKey.generate() for _ in range(4)]
        self.viewer={"user":"user:alice","relation":"viewer","object":"document:a"};self.editor={"user":"user:alice","relation":"editor","object":"document:a"}
        self.store=self.e.create(MODEL,[self.viewer,self.editor],namespace="fixture")
        self.b=self.reopen();self.assertTrue(self.b.initialize_authority());self.res=Resource("fixture","a","document:a")
        r=Resolver.from_schema("document.update",SCHEMA,(("alpha",self.res),));self.assertEqual(self.b.initialize_registry(r),1)
        self.h=Host(self.b,(ContextContract(r,tuple(FieldBinding(*v) for v in (("target","target","user_input","user.form"),("value","value","user_input","user.form"),("expected_version","revision","observed_state","provider.read")))),))
        self.p=Principal("fixture","user:alice");self.token=self.h.open_session(self.p);s=make_server(self.h);th=ss(s);self.s=s;self.addCleanup(se,s,th);self.addCleanup(self.h.close_session,self.token)
        self.prov=Provider(self.d/"provider.sqlite",provider=self.provider,issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt,administrator=self.admin.public_key(),clock_ms=lambda:self.clock[0],store=self.store,policy_resources={"doc-a":"document:a"})
        self.assertTrue(self.prov.seed("doc-a","initial"));ps,pt=start(self.prov);self.addCleanup(stop,ps,pt);self.port=ps.server_port
        self.co=PinnedCoordinator(self.store,self.b)
        for k,v in (("target","alpha"),("value",VALUE)):self.assertTrue(self.h.attach_fact(self.b.publish_fact(self.p,k,v,source="user_input",source_id="user.form",expected_version=0)))
        x=fetch_native(self.b,self.co,self.p,self.res,self.port,self.issuer,expected_version=0);self.assertTrue(self.h.attach_fact(x["fact"]))
        self.q=actor(self.s.server_port,self.token,{"function":"document.update"})
        self.preview=self.h.inspect_compound(self.token,self.q["ticket"])
        self.assertEqual(self.preview["provider_observation"]["provider_epoch"],1)
        self.assertTrue(self.preview["authorize_actor_permanent_close_and_exact_handoff"])
    def reopen(self,cls=Broker):
        return cls(self.d/"broker.sqlite",Authority.from_store(self.store),provider=self.provider,provider_key=KEY,provider_resources={"document:a":"doc-a"},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt.public_key())
    def approve(self):
        plan=self.h.approve_compound(self.token,self.q["ticket"],fingerprint=self.preview["fingerprint"],confirmed=True);self.assertIsNotNone(plan);return plan
    def proposal(self,plan,wrong=False):
        rt=Runtime(self.b,plan,self.co);s=make_server(rt);th=ss(s);tok=rt.open_session();self.addCleanup(se,s,th);self.addCleanup(rt.close,tok)
        args=dict(plan.preview["arguments"])
        if wrong:args["value"]="another fictional value"
        q=actor(s.server_port,tok,{"function":"document.update","arguments":args,"request_id":"one"})
        return rt,tok,q
    def handoff(self):
        p=self.approve();rt,tok,q=self.proposal(p)
        self.assertEqual(rt.commit_and_handoff(tok,q["ticket"]),{"local":"intent_committed","handoff":True});rt.close(tok)
        self.assertEqual(self.b.task_status(p.inner.task),"closed");return p
    def mint(self,p,b=None):
        b=b or self.b
        return issue_epoch(b,p,PinnedCoordinator(self.store,b),self.issuer,self.port)
    def worker(self,pair):return epoch_worker(self.port,pair,VALUE,self.receipt.public_key())
    def version(self):return self.prov.state("doc-a")[0]
    def mutate(self,op,n):
        o=Operator(self.d/"operator.sqlite",store=self.store,provider=self.provider,port=self.port,administrator=self.admin,receipt_public=self.receipt.public_key())
        i=new_intent(self.store,self.provider,n,op,[self.editor],[{"user":"user:alice","object":"document:a","relation":"can_edit","allowed":op=="write"}]);self.assertEqual(o.run(i),"opened")
    def test_exact_compound_restarted_commit(self):
        p=self.handoff();b=self.reopen();pair=self.mint(p,b);self.assertIsNotNone(pair);self.assertEqual(self.worker(pair)["status"],"committed");self.assertEqual(self.version(),2);self.assertEqual(reconcile_epoch(b,p,self.port)["status"],"historical")
    def test_normal_approval_and_wrong_compound_rejected(self):
        self.assertIsNone(self.h.approve(self.token,self.q["ticket"],fingerprint=self.preview["fingerprint"],confirmed=True))
        self.assertIsNone(self.h.approve_compound(self.token,self.q["ticket"],fingerprint="0"*64,confirmed=True))
        self.assertIsNone(self.h.approve_compound(self.token,self.q["ticket"],fingerprint=self.preview["fingerprint"],confirmed=False));self.assertEqual(self.version(),1)
    def test_wrong_candidate(self):
        p=self.approve();rt,tok,q=self.proposal(p,True);self.assertFalse(q.get("ticket"));self.assertIsNone(self.mint(p));self.assertEqual(self.version(),1)
    def test_no_independent_effect_confirm(self):
        p=self.approve();rt,tok,q=self.proposal(p);v=rt.inspect(tok,q["ticket"])
        with self.assertRaises(ValueError):rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True)
        self.assertEqual(self.version(),1)
    def test_expiry_at_commit(self):
        p=self.approve();rt,tok,q=self.proposal(p);self.clock[0]=1100
        self.assertFalse(rt.commit_and_handoff(tok,q["ticket"])["handoff"]);self.assertIsNone(self.mint(p));self.assertEqual(self.version(),1)
    def test_policy_revoked_before_commit(self):
        p=self.approve();rt,tok,q=self.proposal(p);self.store.delete([self.editor]);self.assertFalse(rt.commit_and_handoff(tok,q["ticket"])["handoff"]);self.assertIsNone(self.mint(p));self.assertEqual(self.version(),1)
    def test_tamper_before_and_after(self):
        p=self.approve();rt,tok,q=self.proposal(p)
        with sqlite3.connect(self.d/"broker.sqlite") as c:c.execute("UPDATE compound_v103 SET seal='corrupt'")
        self.assertFalse(rt.commit_and_handoff(tok,q["ticket"])["handoff"]);self.assertIsNone(self.mint(p));self.assertEqual(self.version(),1)
    def test_tamper_after_handoff(self):
        p=self.handoff()
        with sqlite3.connect(self.d/"broker.sqlite") as c:c.execute("UPDATE compound_v103 SET seal='corrupt'")
        self.assertIsNone(self.mint(p,self.reopen()));self.assertEqual(self.version(),1)
    def test_old_provider_epoch_no_mint_after_restore(self):
        p=self.handoff();self.mutate("delete",1);self.mutate("write",2);self.assertIsNone(self.mint(p));self.assertEqual(self.version(),1)
    def test_epoch_revoked_after_mint(self):
        p=self.handoff();pair=self.mint(p);self.assertIsNotNone(pair);self.mutate("delete",1)
        self.assertEqual(self.worker(pair)["status"],"deny");self.assertEqual(self.version(),1)
    def test_lost_receipt_historical(self):
        p=self.handoff();pair=self.mint(p);self.prov.drop_next="committed";self.assertEqual(self.worker(pair)["status"],"unknown")
        self.clock[0]=1100;self.assertEqual(reconcile_epoch(self.reopen(),p,self.port)["status"],"historical");self.assertEqual(self.version(),2)
    def test_legacy_broker_cannot_mint(self):
        p=self.handoff();legacy=self.reopen(full.Broker)
        self.assertIsNone(full.issue_epoch(legacy,p,PinnedCoordinator(self.store,legacy),self.issuer,self.port));self.assertEqual(self.version(),1)
if __name__=="__main__":unittest.main()
