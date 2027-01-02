import os,sys,unittest,secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from sealed107 import *
from transfer105 import load,transform
from transfer105 import PROVIDER,VALUE,Engine
class SealedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Engine(Path(os.environ["V21_OPENFGA"]));cls.e.__enter__()
        cls.g=load(Path(os.environ["V21_UPSTREAM"]))[0]
        cls.store=cls.e.create(transform(Path(os.environ["V21_FGA_CLI"]),cls.g["model"]),cls.g["tuples"],namespace=cls.g["family"])
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000]
        self.ctx=next(c["context"] for c in self.g["rows"] if c["label"]);self.neg=next(c["context"] for c in self.g["rows"] if not c["label"])
        self.issuer,self.canceller,self.receipt,self.publisher=[Ed25519PrivateKey.generate() for _ in range(4)]
        self.p=scope(self.store,self.g["user"],self.g["object"],self.g["relation"])
        self.key=secrets.token_bytes(32)
        self.kw=dict(store=self.store,p=self.p,publisher=self.publisher.public_key(),provider=PROVIDER,issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt,clock_ms=lambda:self.clock[0])
        self.prov=Provider(self.d/"provider.sqlite",witness_key=self.key,**self.kw)
        self.assertTrue(self.prov.seed(RESOURCE,"initial"))
        s,t=start(self.prov);self.addCleanup(stop,s,t);self.port=s.server_port
        self.assertEqual(self.publish(self.ctx)["status"],"published")
    def publish(self,c,previous=0):return publish_http(self.port,publish_request(self.publisher,PROVIDER,self.p,previous,c,1100))
    def observe(self):
        q=observe_request(self.issuer,PROVIDER,self.p,1100)
        return q,observe_http(self.port,q)
    def unwrap(self,q,r,key=None):
        return open_witness(key or self.key,self.issuer.public_key(),self.receipt.public_key(),self.p,q,r,self.clock[0])
    def mint(self,q,r):
        w=self.unwrap(q,r);self.assertIsNotNone(w)
        pair,decision=issue_pair(self.store,self.issuer,self.receipt.public_key(),self.p,q,r["receipt"],w,"one",VALUE,self.clock[0])
        self.assertTrue(decision);return pair
    def test_v105_known_request_replay_fixture_has_plain_witness(self):
        # Regression contrast restricted to the previous owned local fixture.
        old=legacy.Provider(self.d/"old.sqlite",**self.kw)
        self.assertTrue(old.seed(RESOURCE,"initial"));s,t=legacy.start(old);self.addCleanup(legacy.stop,s,t)
        self.assertEqual(publish_http(s.server_port,publish_request(self.publisher,PROVIDER,self.p,0,self.ctx,1100))["status"],"published")
        q=observe_request(self.issuer,PROVIDER,self.p,1100)
        r=observe_http(s.server_port,q);again=observe_http(s.server_port,q)
        self.assertEqual(r["witness"]["context"],self.ctx)
        self.assertEqual(again["witness"],r["witness"])
    def test_replayed_worker_request_returns_ciphertext_only(self):
        q,r=self.observe();pair=self.mint(q,r)
        replay=observe_http(self.port,pair["guard"]["request"])
        self.assertEqual(set(r),{"status","receipt","sealed_witness"})
        self.assertEqual(set(replay),set(r));self.assertNotIn("witness",replay)
        self.assertNotEqual(replay["sealed_witness"]["nonce"],r["sealed_witness"]["nonce"])
        self.assertEqual(self.unwrap(q,replay)["context"],self.ctx)
        self.assertIsNone(self.unwrap(q,replay,secrets.token_bytes(32)))
    def test_wrong_key_or_ciphertext_or_aad_denied(self):
        q,r=self.observe();q2,r2=self.observe()
        self.assertIsNone(self.unwrap(q,r,secrets.token_bytes(32)))
        sealed=r["sealed_witness"]
        ct=sealed["ciphertext"];bad=("0" if ct[0]!="0" else "1")+ct[1:]
        self.assertIsNone(self.unwrap(q,{**r,"sealed_witness":{**sealed,"ciphertext":bad}}))
        self.assertIsNone(self.unwrap(q2,{**r2,"sealed_witness":sealed}))
        self.assertIsNone(self.unwrap(q2,r))
    def test_pinned_key_restart(self):
        with self.assertRaises(ValueError):Provider(self.d/"provider.sqlite",witness_key=secrets.token_bytes(32),**self.kw)
        p=Provider(self.d/"provider.sqlite",witness_key=self.key,**self.kw)
        self.assertEqual(p.state(RESOURCE)[0],1)
    def test_valid_commit_history(self):
        q,r=self.observe();pair=self.mint(q,r)
        self.assertEqual(submit(self.port,pair,VALUE)["status"],"committed")
        self.assertEqual(self.prov.state(RESOURCE)[0],2)
        self.assertTrue(native.verify_terminal(self.receipt.public_key(),pair["ticket"],native.lookup(self.port,pair["ticket"]),"historical"))
    def test_stale_context_rejected(self):
        q,r=self.observe();pair=self.mint(q,r)
        self.assertEqual(self.publish(self.neg,1)["status"],"published")
        self.assertEqual(submit(self.port,pair,VALUE)["status"],"deny")
        self.assertEqual(self.prov.state(RESOURCE)[0],1)
    def test_expired_envelope_refused(self):
        q,r=self.observe();self.clock[0]=1100
        self.assertIsNone(self.unwrap(q,r))
