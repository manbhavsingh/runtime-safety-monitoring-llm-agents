import sys,os,unittest,threading,sqlite3,time
from pathlib import Path
from tempfile import TemporaryDirectory
from transfer105 import *
from condition80 import load,transform
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names=("V21_OPENFGA","V21_FGA_CLI","V21_UPSTREAM")
        if not all(os.environ.get(k) for k in names):raise unittest.SkipTest("official pins required")
        cls.root=Path(os.environ["V21_UPSTREAM"]);cls.g=load(cls.root)[0];cls.e=Engine(Path(os.environ["V21_OPENFGA"]));cls.e.__enter__();cls.store=cls.e.create(transform(Path(os.environ["V21_FGA_CLI"]),cls.g["model"]),cls.g["tuples"],namespace=cls.g["family"])
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000]
        self.p,self.prov,self.issuer,self.canceller,self.receipt,self.publisher=fixture(self.store,self.g,self.d,self.clock)
        self.pos=next(c["context"] for c in self.g["rows"] if c["label"]);self.neg=next(c["context"] for c in self.g["rows"] if not c["label"])
        s,t=x.start(self.prov);self.addCleanup(x.stop,s,t);self.port=s.server_port
    def pub(self,ctx,previous=0,expires=1100,k=None):return x.publish_http(self.port,x.publish_request(k or self.publisher,PROVIDER,self.p,previous,ctx,expires))
    def obs(self):
        q=x.observe_request(self.issuer,PROVIDER,self.p,1100);r=x.observe_http(self.port,q);return q,r
    def pair(self):
        q,r=self.obs();n,c=x.issue_pair(self.store,self.issuer,self.receipt.public_key(),self.p,q,r["receipt"],r["witness"],"one",VALUE,self.clock[0]);self.assertTrue(c);self.assertIsNotNone(n);return n
    def test_wrong_context_signing_role(self):
        self.assertEqual(self.pub(self.pos,k=self.issuer)["status"],"deny")
        self.assertEqual(self.obs()[1]["status"],"unknown")
        self.assertEqual(self.pub(self.pos)["status"],"published")
        self.assertEqual(self.pub(self.neg)["status"],"deny")
    def test_exact_receipt_tamper_nonce_and_bare_ticket(self):
        self.assertEqual(self.pub(self.pos)["status"],"published")
        q,r=self.obs();receipt=r["receipt"];self.assertTrue(x.verify_observation(self.issuer.public_key(),self.receipt.public_key(),self.p,q,receipt,self.clock[0]))
        self.assertFalse(x.verify_observation(self.issuer.public_key(),self.receipt.public_key(),self.p,x.observe_request(self.issuer,PROVIDER,self.p,1100),receipt,self.clock[0]))
        self.assertFalse(x.verify_observation(self.issuer.public_key(),self.receipt.public_key(),self.p,q,{**receipt,"context":self.neg},self.clock[0]))
        self.assertFalse(x.verify_witness(receipt,{**r["witness"],"context":self.neg}))
        self.assertFalse(x.verify_witness(receipt,{**r["witness"],"salt":"0"*64}))
        self.assertEqual(x.issue_pair(self.store,self.issuer,self.receipt.public_key(),self.p,q,receipt,{**r["witness"],"salt":"0"*64},"one",VALUE,self.clock[0]),(None,None))
        pair=self.pair();self.assertEqual(native.submit(self.port,pair["ticket"],VALUE)["status"],"deny")
        self.assertEqual(x.submit(self.port,{**pair,"guard":{**pair["guard"],"scope_digest":"0"*64}},VALUE)["status"],"deny")
        self.assertEqual(self.prov.state(x.RESOURCE)[0],1)
    def test_expiry_and_storage_tamper(self):
        self.assertEqual(self.pub(self.pos)["status"],"published");pair=self.pair();self.clock[0]=1100
        self.assertEqual(x.submit(self.port,pair,VALUE)["status"],"deny")
        self.assertEqual(self.pub(self.pos,1,1200)["status"],"published")
        with sqlite3.connect(self.d/"provider.sqlite") as c:c.execute("UPDATE trusted_context SET seal='bad'")
        self.assertEqual(self.obs()[1]["status"],"unknown");self.assertEqual(self.prov.state(x.RESOURCE)[0],1)
    def test_local_publication_commit_serial_order(self):
        self.assertEqual(self.pub(self.pos)["status"],"published");pair=self.pair()
        entered=threading.Event();release=threading.Event();attempt=threading.Event();published=threading.Event();out={}
        def pause():
            entered.set()
            if not release.wait(5):raise RuntimeError("barrier")
        self.prov.before_commit=pause
        def worker():out["commit"]=x.submit(self.port,pair,VALUE)
        def publisher():
            attempt.set();out["pub"]=self.pub(self.neg,1);published.set()
        a=threading.Thread(target=worker);a.start();self.assertTrue(entered.wait(5));b=threading.Thread(target=publisher);b.start()
        try:
            self.assertTrue(attempt.wait(5));self.assertFalse(published.wait(.05))
        finally:release.set();a.join(5);b.join(5)
        self.assertEqual(out["commit"]["status"],"committed");self.assertEqual(out["pub"]["status"],"published");self.assertEqual(self.prov.state(x.RESOURCE)[0],2)
        self.assertEqual(native.lookup(self.port,pair["ticket"])["status"],"historical")
    def test_minimized_worker_and_randomized_same_context(self):
        self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs()
        pair=self.pair();self.assertTrue(clean(pair));self.assertNotIn("witness",pair["guard"]);self.assertNotIn("salt",pair["guard"]["receipt"]);self.assertNotIn("context",pair["guard"]["receipt"])
        self.assertEqual(self.pub(self.pos,1)["status"],"published");q2,r2=self.obs()
        self.assertNotEqual(r["receipt"]["context_commitment"],r2["receipt"]["context_commitment"]);self.assertNotEqual(r["witness"]["salt"],r2["witness"]["salt"])
        self.assertEqual(x.submit(self.port,pair,VALUE)["status"],"deny")
        self.assertFalse(x.verify_witness(r2["receipt"],r["witness"]))
        self.assertEqual(self.prov.state(x.RESOURCE)[0],1)
if __name__=="__main__":unittest.main()
