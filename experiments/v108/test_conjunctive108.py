import os,sys,unittest,secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from conjunctive108 import *
from transfer105 import load,transform
from demo79 import SCHEMA,KEY,VALUE,actor,start as ss,stop as se
from test_observation83 import MODEL
from operator98 import Operator,new_intent
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=full.Engine(Path(os.environ["V21_OPENFGA"]));cls.e.__enter__()
        cls.g=load(Path(os.environ["V21_UPSTREAM"]))[0]
        cls.conditional=cls.e.create(transform(Path(os.environ["V21_FGA_CLI"]),cls.g["model"]),cls.g["tuples"],namespace=cls.g["family"])
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000];self.provider="fictional-v108"
        self.issuer,self.canceller,self.receipt,self.admin,self.publisher=[Ed25519PrivateKey.generate() for _ in range(5)]
        self.key=secrets.token_bytes(32)
        self.scope=sealed.scope(self.conditional,self.g["user"],self.g["object"],self.g["relation"])
        self.pos=next(c["context"] for c in self.g["rows"] if c["label"]);self.neg=next(c["context"] for c in self.g["rows"] if not c["label"])
        self.viewer={"user":"user:alice","relation":"viewer","object":"document:a"};self.editor={"user":"user:alice","relation":"editor","object":"document:a"}
        self.store=self.e.create(MODEL,[self.viewer,self.editor],namespace="fixture")
        self.b=full.Broker(self.d/"broker.sqlite",full.Authority.from_store(self.store),provider=self.provider,provider_key=KEY,provider_resources={"document:a":sealed.RESOURCE},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt.public_key())
        self.assertTrue(self.b.initialize_authority());res=full.Resource("fixture","a","document:a")
        r=full.Resolver.from_schema("document.update",SCHEMA,(("alpha",res),));self.assertEqual(self.b.initialize_registry(r),1)
        h=full.Host(self.b,(full.ContextContract(r,tuple(full.FieldBinding(*v) for v in (("target","target","user_input","user.form"),("value","value","user_input","user.form"),("expected_version","revision","observed_state","provider.read")))),))
        self.p=full.Principal("fixture","user:alice");token=h.open_session(self.p);s=full.make_server(h);t=ss(s);self.addCleanup(se,s,t);self.addCleanup(h.close_session,token)
        self.kw=dict(store=self.store,policy_resources={sealed.RESOURCE:"document:a"},condition_store=self.conditional,condition_scope=self.scope,publisher=self.publisher.public_key(),provider=self.provider,issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt,administrator=self.admin.public_key(),clock_ms=lambda:self.clock[0])
        self.prov=Provider(self.d/"provider.sqlite",witness_key=self.key,**self.kw);self.assertTrue(self.prov.seed(sealed.RESOURCE,"initial"))
        ps,pt=start(self.prov);self.addCleanup(stop,ps,pt);self.port=ps.server_port
        co=full.PinnedCoordinator(self.store,self.b)
        for k,v in (("target","alpha"),("value",VALUE)):self.assertTrue(h.attach_fact(self.b.publish_fact(self.p,k,v,source="user_input",source_id="user.form",expected_version=0)))
        x=full.fetch_native(self.b,co,self.p,res,self.port,self.issuer,expected_version=0);self.assertTrue(h.attach_fact(x["fact"]))
        q=actor(s.server_port,token,{"function":"document.update"});v=h.inspect_compound(token,q["ticket"]);self.plan=h.approve_compound(token,q["ticket"],fingerprint=v["fingerprint"],confirmed=True)
        rt=full.Runtime(self.b,self.plan,co);rs=full.make_server(rt);tt=ss(rs);tok=rt.open_session();self.addCleanup(se,rs,tt);self.addCleanup(rt.close,tok)
        req=actor(rs.server_port,tok,{"function":"document.update","arguments":dict(self.plan.preview["arguments"]),"request_id":"one"})
        self.assertTrue(rt.commit_and_handoff(tok,req["ticket"])["handoff"])
        self.base=full.issue_epoch(self.b,self.plan,co,self.issuer,self.port);self.assertIsNotNone(self.base)
    def pub(self,ctx,previous=0):return sealed.publish_http(self.port,sealed.publish_request(self.publisher,self.provider,self.scope,previous,ctx,1100))
    def obs(self):
        q=sealed.observe_request(self.issuer,self.provider,self.scope,1100)
        return q,sealed.observe_http(self.port,q)
    def prep(self,q,r):return prepare(self.conditional,self.key,self.issuer.public_key(),self.receipt.public_key(),self.scope,self.base,q,r,self.clock[0])
    def approve(self,q,r,preview,confirmed=True):
        return confirm(self.conditional,self.key,self.issuer,self.receipt.public_key(),self.scope,self.base,q,r,self.clock[0],fingerprint=preview["fingerprint"],confirmed=confirmed)
    def pair(self):
        self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs()
        pr=self.prep(q,r);self.assertIsNotNone(pr);pair=self.approve(q,r,pr);self.assertIsNotNone(pair)
        return pair
    def version(self):return self.prov.state(sealed.RESOURCE)[0]
    def effect(self,pair):return full.epoch_worker(self.port,pair,VALUE,self.receipt.public_key())
    def test_exact_conjunction_and_history(self):
        pair=self.pair();self.assertEqual(self.effect(pair)["status"],"committed");self.assertEqual(self.version(),2)
        self.assertEqual(self.effect(pair)["status"],"historical");self.assertEqual(full.reconcile_epoch(self.b,self.plan,self.port)["status"],"historical")
        self.assertEqual(self.prov.condition_checks,[True])
    def test_negative_actual_condition_and_bare_guard(self):
        self.assertEqual(self.pub(self.neg)["status"],"published");q,r=self.obs()
        self.assertIsNone(self.prep(q,r));self.assertEqual(self.effect(self.base)["status"],"deny");self.assertEqual(self.version(),1)
    def test_stale_context_restored_same_value_still_refused(self):
        p=self.pair();self.assertEqual(self.pub(self.neg,1)["status"],"published");self.assertEqual(self.pub(self.pos,2)["status"],"published")
        self.assertEqual(self.effect(p)["status"],"deny");self.assertEqual(self.version(),1)
    def test_coordinated_native_revocation_refused(self):
        p=self.pair();op=Operator(self.d/"operator.sqlite",store=self.store,provider=self.provider,port=self.port,administrator=self.admin,receipt_public=self.receipt.public_key())
        i=new_intent(self.store,self.provider,1,"delete",[self.editor],[{"user":"user:alice","object":"document:a","relation":"can_edit","allowed":False}])
        self.assertEqual(op.run(i),"opened");self.assertEqual(self.effect(p)["status"],"deny");self.assertEqual(self.version(),1)
    def test_wrong_preview_decline_and_binding(self):
        self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs();pr=self.prep(q,r)
        self.assertIsNone(self.approve(q,r,pr,False));self.assertIsNone(self.approve(q,r,{"fingerprint":"0"*64}))
        self.assertIsNone(self.prep(q,{**r,"epoch_proof":{**r["epoch_proof"],"epoch":2}}));self.assertEqual(self.version(),1)
    def test_guard_tamper_and_legacy_route(self):
        p=self.pair();self.assertEqual(self.effect(self.base)["status"],"deny")
        self.assertEqual(self.effect({**p,"guard":{**p["guard"],"review_digest":"0"*64}})["status"],"deny")
        self.assertEqual(native.submit(self.port,p["ticket"],VALUE)["status"],"deny");self.assertEqual(self.version(),1)
    def test_restart_key_pin(self):
        with self.assertRaises(ValueError):Provider(self.d/"provider.sqlite",witness_key=secrets.token_bytes(32),**self.kw)
        p=Provider(self.d/"provider.sqlite",witness_key=self.key,**self.kw);self.assertEqual(p.state(sealed.RESOURCE)[0],1)
