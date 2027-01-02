import unittest,sqlite3,threading
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/"v108"))
import test_conjunctive108 as old
from durable110 import *
class Tests(unittest.TestCase):
    setUpClass=classmethod(old.Tests.setUpClass.__func__)
    tearDownClass=classmethod(old.Tests.tearDownClass.__func__)
    setUp=old.Tests.setUp
    pub=old.Tests.pub
    obs=old.Tests.obs
    prep=old.Tests.prep
    approve=old.Tests.approve
    version=old.Tests.version
    effect=old.Tests.effect
    def store110(self,initialize=False):return Journal(self.b,self.scope,initialize=initialize)
    def restart(self):
        b=full.Broker(self.d/"broker.sqlite",full.Authority.from_store(self.store),provider=self.provider,provider_key=old.KEY,provider_resources={"document:a":x.sealed.RESOURCE},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt.public_key())
        return Journal(b,self.scope)
    def seal(self,j):
        self.assertEqual(self.pub(self.pos)["status"],"published")
        q,r=self.obs();preview=self.prep(q,r);self.assertIsNotNone(preview)
        pair=j.persist(self.plan,self.conditional,self.key,self.issuer,q,r,fingerprint=preview["fingerprint"],confirmed=True)
        self.assertIsNotNone(pair);return pair
    def test_exact_commit_history_and_restart(self):
        j=self.store110(True);p=self.seal(j);self.assertEqual(self.store110().get(self.plan)["pair"],p)
        self.assertEqual(j.dispatch(self.plan,self.port,old.VALUE)["status"],"committed");self.assertEqual(self.version(),2)
        fresh=self.restart();self.assertEqual(fresh.reconcile(self.plan,self.port)["status"],"historical")
        self.assertEqual(fresh.dispatch(self.plan,self.port,old.VALUE)["status"],"deny");self.assertEqual(self.version(),2)
    def test_lost_response_reconcile_readonly(self):
        j=self.store110(True);self.seal(j);self.prov.drop_next="committed"
        self.assertEqual(j.dispatch(self.plan,self.port,old.VALUE)["status"],"unknown");self.assertEqual(self.version(),2)
        fresh=self.restart()
        self.assertEqual(fresh.reconcile(self.plan,self.port)["status"],"historical");self.assertEqual(fresh.dispatch(self.plan,self.port,old.VALUE)["status"],"deny")
    def test_crash_after_claim_blocks_blind_retry(self):
        j=self.store110(True);p=self.seal(j);self.assertEqual(j.claim(self.plan),p)
        fresh=self.restart();self.assertEqual(fresh.reconcile(self.plan,self.port)["status"],"unknown");self.assertEqual(fresh.dispatch(self.plan,self.port,old.VALUE)["status"],"deny");self.assertEqual(self.version(),1)
    def test_concurrent_dispatch_once(self):
        j=self.store110(True);self.seal(j);bar=threading.Barrier(2);results=[]
        def act():
            local=self.store110();bar.wait();results.append(local.dispatch(self.plan,self.port,old.VALUE)["status"])
        ts=[threading.Thread(target=act) for _ in range(2)]
        for t in ts:t.start()
        for t in ts:t.join(10);self.assertFalse(t.is_alive())
        self.assertCountEqual(results,["deny","committed"]);self.assertEqual(self.version(),2)
    def test_decline_wrong_preview_then_exact(self):
        j=self.store110(True);self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs();v=self.prep(q,r)
        self.assertIsNone(j.persist(self.plan,self.conditional,self.key,self.issuer,q,r,fingerprint=v["fingerprint"],confirmed=False))
        self.assertIsNone(j.persist(self.plan,self.conditional,self.key,self.issuer,q,r,fingerprint="0"*64,confirmed=True))
        self.assertIsNone(j.get(self.plan));self.assertEqual(j.dispatch(self.plan,self.port,old.VALUE)["status"],"deny")
        self.assertIsNotNone(j.persist(self.plan,self.conditional,self.key,self.issuer,q,r,fingerprint=v["fingerprint"],confirmed=True))
    def test_context_change_refuses_no_replacement(self):
        j=self.store110(True);self.seal(j)
        self.assertEqual(self.pub(self.neg,1)["status"],"published");self.assertEqual(j.dispatch(self.plan,self.port,old.VALUE)["status"],"deny")
        self.assertEqual(self.pub(self.pos,2)["status"],"published");q,r=self.obs();v=self.prep(q,r)
        self.assertIsNone(j.persist(self.plan,self.conditional,self.key,self.issuer,q,r,fingerprint=v["fingerprint"],confirmed=True))
        self.assertEqual(self.version(),1)
    def test_bad_seal_blocks_and_cannot_replace(self):
        j=self.store110(True);self.seal(j)
        with sqlite3.connect(self.d/"broker.sqlite") as c:c.execute("UPDATE conjunctive_delivery_v110 SET seal='bad'")
        fresh=self.store110();self.assertIsNone(fresh.get(self.plan));self.assertEqual(fresh.dispatch(self.plan,self.port,old.VALUE)["status"],"deny")
        q,r=self.obs();v=self.prep(q,r);self.assertIsNone(fresh.persist(self.plan,self.conditional,self.key,self.issuer,q,r,fingerprint=v["fingerprint"],confirmed=True));self.assertEqual(self.version(),1)
    def test_no_implicit_initialization_or_wrong_pin(self):
        with self.assertRaises(ValueError):self.store110()
        j=self.store110(True)
        with self.assertRaises(ValueError):self.store110(True)
        with self.assertRaises(ValueError):Journal(self.b,{**self.scope,"relation":"other"})
        with sqlite3.connect(self.d/"broker.sqlite") as c:c.execute("DROP TABLE conjunctive_delivery_v110")
        with self.assertRaises(ValueError):self.store110()

    def test_wrong_payload_does_not_claim(self):
        j=self.store110(True);self.seal(j)
        self.assertEqual(j.dispatch(self.plan,self.port,"different fictional value")["status"],"deny")
        self.assertEqual(j.get(self.plan)["state"],"ready")
        self.assertEqual(j.dispatch(self.plan,self.port,old.VALUE)["status"],"committed")
        self.assertEqual(self.version(),2)
