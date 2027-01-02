import os,sys,unittest,secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from mapped118 import *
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
    def setup_bound(self,subject,mapped,legacy=False):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000];self.provider="fictional-v118";self.subject=subject
        self.issuer,self.canceller,self.receipt,self.admin,self.publisher=[Ed25519PrivateKey.generate() for _ in range(5)]
        self.key=secrets.token_bytes(32)
        self.scope=sealed.scope(self.conditional,self.g["user"],self.g["object"],self.g["relation"])
        self.pos=next(c["context"] for c in self.g["rows"] if c["label"]);self.neg=next(c["context"] for c in self.g["rows"] if not c["label"])
        self.viewer={"user":subject,"relation":"viewer","object":"document:a"};self.editor={"user":subject,"relation":"editor","object":"document:a"}
        tuples=[{"user":u,"relation":r,"object":"document:a"} for u in ("user:alice","user:bob") for r in ("viewer","editor")]
        self.store=self.e.create(MODEL,tuples,namespace="fixture")
        self.b=full.Broker(self.d/"broker.sqlite",full.Authority.from_store(self.store),provider=self.provider,provider_key=KEY,provider_resources={"document:a":sealed.RESOURCE},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt.public_key())
        self.assertTrue(self.b.initialize_authority());res=full.Resource("fixture","a","document:a")
        r=full.Resolver.from_schema("document.update",SCHEMA,(("alpha",res),));self.assertEqual(self.b.initialize_registry(r),1)
        h=full.Host(self.b,(full.ContextContract(r,tuple(full.FieldBinding(*v) for v in (("target","target","user_input","user.form"),("value","value","user_input","user.form"),("expected_version","revision","observed_state","provider.read")))),))
        self.p=full.Principal("fixture",subject);token=h.open_session(self.p);s=full.make_server(h);t=ss(s);self.addCleanup(se,s,t);self.addCleanup(h.close_session,token)
        self.kw=dict(store=self.store,policy_resources={sealed.RESOURCE:"document:a"},condition_store=self.conditional,condition_scope=self.scope,publisher=self.publisher.public_key(),provider=self.provider,issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt,administrator=self.admin.public_key(),clock_ms=lambda:self.clock[0])
        self.mapping=make_mapping(self.store,mapped,"document:a",sealed.RESOURCE,self.scope)
        self.prov=x.Provider(self.d/"provider.sqlite",witness_key=self.key,**self.kw) if legacy else Provider(self.d/"provider.sqlite",witness_key=self.key,mapping=self.mapping,**self.kw)
        self.assertTrue(self.prov.seed(sealed.RESOURCE,"initial"))
        ps,pt=(x.start(self.prov) if legacy else start(self.prov));self.addCleanup(stop,ps,pt);self.port=ps.server_port
        co=full.PinnedCoordinator(self.store,self.b)
        for k,v in (("target","alpha"),("value",VALUE)):self.assertTrue(h.attach_fact(self.b.publish_fact(self.p,k,v,source="user_input",source_id="user.form",expected_version=0)))
        fact=full.fetch_native(self.b,co,self.p,res,self.port,self.issuer,expected_version=0);self.assertTrue(h.attach_fact(fact["fact"]))
        q=actor(s.server_port,token,{"function":"document.update"});v=h.inspect_compound(token,q["ticket"]);self.plan=h.approve_compound(token,q["ticket"],fingerprint=v["fingerprint"],confirmed=True)
        rt=full.Runtime(self.b,self.plan,co);rs=full.make_server(rt);tt=ss(rs);tok=rt.open_session();self.addCleanup(se,rs,tt);self.addCleanup(rt.close,tok)
        req=actor(rs.server_port,tok,{"function":"document.update","arguments":dict(self.plan.preview["arguments"]),"request_id":"one"})
        self.assertTrue(rt.commit_and_handoff(tok,req["ticket"])["handoff"])
        self.base=full.issue_epoch(self.b,self.plan,co,self.issuer,self.port);self.assertIsNotNone(self.base)
    def pub(self,ctx,previous=0):return sealed.publish_http(self.port,sealed.publish_request(self.publisher,self.provider,self.scope,previous,ctx,1100))
    def obs(self):
        q=sealed.observe_request(self.issuer,self.provider,self.scope,1100)
        return q,sealed.observe_http(self.port,q)
    def prep(self,q,r):return prepare_mapped(self.conditional,self.key,self.issuer.public_key(),self.receipt.public_key(),self.scope,self.mapping,self.base,q,r,self.clock[0])
    def approve(self,q,r,preview,confirmed=True):
        return confirm_mapped(self.conditional,self.key,self.issuer,self.receipt.public_key(),self.scope,self.mapping,self.base,q,r,self.clock[0],fingerprint=preview["fingerprint"],confirmed=confirmed)
    def pair(self):
        self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs()
        pr=self.prep(q,r);self.assertIsNotNone(pr);pair=self.approve(q,r,pr);self.assertIsNotNone(pair)
        return pair
    def version(self):return self.prov.state(sealed.RESOURCE)[0]
    def effect(self,pair):return full.epoch_worker(self.port,pair,VALUE,self.receipt.public_key())
    def test_alice_mapping_positive(self):
        self.setup_bound("user:alice","user:alice")
        self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs();preview=self.prep(q,r);self.assertIsNotNone(preview)
        j=MappedJournal(self.b,self.scope,self.mapping,initialize=True)
        p=j.persist(self.plan,self.conditional,self.key,self.issuer,q,r,fingerprint=preview["fingerprint"],confirmed=True);self.assertIsNotNone(p)
        self.assertEqual(j.dispatch(self.plan,self.port,VALUE)["status"],"committed");self.assertEqual(self.version(),2)
        self.assertEqual(full.reconcile_epoch(self.b,self.plan,self.port)["status"],"historical")
    def test_bob_same_native_permission_mismatched_host_and_provider(self):
        self.setup_bound("user:bob","user:alice");self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs()
        self.assertIsNone(self.prep(q,r))
        # Positive source Check and structurally signed V108 wrapper do not
        # imply that Alice-designated conditional authority maps to Bob.
        p=x.prepare(self.conditional,self.key,self.issuer.public_key(),self.receipt.public_key(),self.scope,self.base,q,r,self.clock[0]);self.assertIsNotNone(p)
        j=MappedJournal(self.b,self.scope,self.mapping,initialize=True)
        self.assertIsNone(j.persist(self.plan,self.conditional,self.key,self.issuer,q,r,fingerprint=p["fingerprint"],confirmed=True))
        w=x.confirm(self.conditional,self.key,self.issuer,self.receipt.public_key(),self.scope,self.base,q,r,self.clock[0],fingerprint=p["fingerprint"],confirmed=True);self.assertIsNotNone(w)
        self.assertEqual(self.effect(w)["status"],"deny");self.assertEqual(self.version(),1)
    def test_legacy_scope_alone_does_not_enforce_mapping(self):
        self.setup_bound("user:bob","user:alice",legacy=True);self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs()
        p=x.prepare(self.conditional,self.key,self.issuer.public_key(),self.receipt.public_key(),self.scope,self.base,q,r,self.clock[0]);self.assertIsNotNone(p)
        w=x.confirm(self.conditional,self.key,self.issuer,self.receipt.public_key(),self.scope,self.base,q,r,self.clock[0],fingerprint=p["fingerprint"],confirmed=True)
        self.assertEqual(self.effect(w)["status"],"committed");self.assertEqual(self.version(),2)
    def test_independently_configured_bob_mapping_preserves_utility(self):
        self.setup_bound("user:bob","user:bob");p=self.pair()
        self.assertEqual(self.effect(p)["status"],"committed");self.assertEqual(self.version(),2)
    def test_mapping_pin_restart(self):
        self.setup_bound("user:alice","user:alice")
        bad=make_mapping(self.store,"user:bob","document:a",sealed.RESOURCE,self.scope)
        with self.assertRaises(ValueError):Provider(self.d/"provider.sqlite",witness_key=self.key,mapping=bad,**self.kw)
        p=Provider(self.d/"provider.sqlite",witness_key=self.key,mapping=self.mapping,**self.kw);self.assertEqual(p.state(sealed.RESOURCE)[0],1)
