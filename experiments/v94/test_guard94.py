import os,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from guard94 import *
from test_observation83 import MODEL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        e=os.environ.get("V21_OPENFGA")
        if not e:raise unittest.SkipTest("pinned actual policy required")
        cls.e=Engine(Path(e));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name);self.now=[1000]
        self.issuer,self.canceller,self.receipt=[Ed25519PrivateKey.generate() for _ in range(3)]
        self.viewer={"user":"user:alice","relation":"viewer","object":"document:a"};self.editor={"user":"user:alice","relation":"editor","object":"document:a"};self.store=self.e.create(MODEL,[self.viewer,self.editor],namespace="fixture")
        self.p=self.reopen();self.assertTrue(self.p.seed("doc-a","initial"));self.assertTrue(self.p.seed("doc-b","initial"));self.s,self.th=start(self.p);self.addCleanup(stop,self.s,self.th);self.port=self.s.server_port
    def reopen(self):
        return Provider(self.root/"db",provider="fictional-v94",issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt,clock_ms=lambda:self.now[0],store=self.store,policy_resources={"doc-a":"document:a","doc-b":"document:b"})
    def capability(self,op="op-1",dest="doc-a",target="document:a",subject="user:alice"):
        t=native.issue(self.issuer,"fictional-v94",dest,op,1,"fictional update",1100)
        g=guard(self.issuer,t,Authority.from_store(self.store),subject,target);return t,g
    def send(self,t,g):return submit(self.port,t,g,"fictional update")
    def unchanged(self):self.assertEqual(self.p.state("doc-a"),(1,"initial"))
    def test_stable_guard_and_no_unguarded_route(self):
        t,g=self.capability();self.assertEqual(native.submit(self.port,t,"fictional update")["status"],"deny")
        x=self.send(t,g);self.assertTrue(native.verify_terminal(self.receipt.public_key(),t,x,"committed"));self.assertEqual(self.p.state("doc-a"),(2,"fictional update"));self.assertEqual(self.p.checks,2)
        self.assertEqual(self.send(t,g)["status"],"historical");self.assertEqual(self.p.checks,2)
    def test_actual_policy_revocation_before_provider_blocks_preissued_effect(self):
        for i,q in enumerate((self.editor,self.viewer)):
            t,g=self.capability(op="op-"+str(i));self.store.delete([q]);self.assertEqual(self.send(t,g)["status"],"deny");self.unchanged();self.store.write([q])
    def test_wrong_guard_scope_or_role_refused(self):
        t,g=self.capability();x=dict(g,subject="user:bob");self.assertEqual(self.send(t,x)["status"],"deny")
        y=guard(self.canceller,t,Authority.from_store(self.store),"user:alice","document:a");self.assertEqual(self.send(t,y)["status"],"deny")
        u,v=self.capability(op="op-2",dest="doc-b",target="document:a");self.assertEqual(self.send(u,v)["status"],"deny")
        z=guard(self.issuer,t,Authority.from_store(self.store),"user:bob","document:a");self.assertEqual(self.send(t,z)["status"],"deny");self.unchanged();self.assertEqual(self.p.state("doc-b"),(1,"initial"))
    def test_authority_mismatch(self):
        t,g=self.capability();other=self.e.create(MODEL,[self.viewer,self.editor],namespace="fixture");h=guard(self.issuer,t,Authority.from_store(other),"user:alice","document:a")
        self.assertEqual(self.send(t,h)["status"],"deny");self.unchanged()
    def test_unavailable_policy_is_never_commit(self):
        t,g=self.capability();self.p.policy_check=lambda x:None;self.assertEqual(self.send(t,g)["status"],"unknown");self.unchanged()
        def fail(x):raise RuntimeError("fixture error")
        self.p.policy_check=fail;self.assertEqual(self.send(t,g)["status"],"unknown");self.unchanged()
    def test_expired_or_cancelled(self):
        t,g=self.capability();self.now[0]=1100;self.assertEqual(self.send(t,g)["status"],"deny");self.unchanged()
        self.now[0]=1000;u,h=self.capability("op-2");x=native.cancel_http(self.port,u,native.cancel_request(self.canceller,u));self.assertEqual(x["status"],"cancelled");self.assertEqual(self.send(u,h),x);self.unchanged()
    def test_lost_commit_history_after_revocation(self):
        t,g=self.capability();self.p.drop_next="committed";self.assertEqual(self.send(t,g)["status"],"unknown");self.store.delete([self.viewer,self.editor]);self.now[0]=1200
        x=self.reopen().lookup(t);self.assertTrue(native.verify_terminal(self.receipt.public_key(),t,x,"historical"));self.assertEqual(self.p.state("doc-a"),(2,"fictional update"))
    def test_residual_cross_system_race_counterexample(self):
        t,g=self.capability();self.p.before_commit=lambda:self.store.delete([self.editor])
        x=self.send(t,g);self.assertEqual(x["status"],"committed");self.assertEqual(self.p.state("doc-a"),(2,"fictional update"))
        self.assertFalse(self.store.check(Binding("fixture","user:alice","document:a","can_edit","write")))
    def test_legacy_provider_downgrade_and_guard_record_tamper(self):
        import sqlite3
        t,g=self.capability();self.assertEqual(self.send(t,g)["status"],"committed")
        with self.assertRaises(ValueError):
            native.Provider(self.root/"db",provider="fictional-v94",issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt,clock_ms=lambda:self.now[0])
        with sqlite3.connect(self.root/"db") as c:c.execute("UPDATE policy_guard_v94 SET seal=?",("0"*128,))
        self.assertEqual(native.lookup(self.port,t)["status"],"unknown");self.assertEqual(self.send(t,g)["status"],"unknown");self.assertEqual(self.p.state("doc-a"),(2,"fictional update"))
    def test_capability_expires_during_provider_check(self):
        t,g=self.capability();self.p.before_commit=lambda:self.now.__setitem__(0,1100)
        self.assertEqual(self.send(t,g)["status"],"deny");self.unchanged()
    def test_provider_pin_mutation_reopen_refused(self):
        with self.assertRaises(ValueError):
            Provider(self.root/"db",provider="fictional-v94",issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt,clock_ms=lambda:self.now[0],store=self.store,policy_resources={"doc-a":"document:b"})
if __name__=="__main__":unittest.main()
