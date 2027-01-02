import os,sys,unittest,sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from operator98 import *
from test_observation83 import MODEL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=os.environ.get("V21_OPENFGA")
        if not path:raise unittest.SkipTest("actual pinned policy required")
        cls.engine=Engine(Path(path));cls.engine.__enter__()
    @classmethod
    def tearDownClass(cls):cls.engine.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000]
        self.issuer,self.cancelkey,self.receipt,self.admin=[Ed25519PrivateKey.generate() for _ in range(4)]
        self.viewer={"user":"user:alice","relation":"viewer","object":"document:a"};self.editor={"user":"user:alice","relation":"editor","object":"document:a"}
        self.store=self.engine.create(MODEL,[self.viewer,self.editor],namespace="fixture")
        self.p=epoch.Provider(self.d/"provider",provider="fictional-v98",issuer=self.issuer.public_key(),canceller=self.cancelkey.public_key(),receipt=self.receipt,administrator=self.admin.public_key(),clock_ms=lambda:self.clock[0],store=self.store,policy_resources={"doc-a":"document:a"})
        self.assertTrue(self.p.seed("doc-a","initial"));s,t=epoch.start(self.p);self.addCleanup(epoch.stop,s,t);self.port=s.server_port;self.o=self.reopen()
    def reopen(self):
        return Operator(self.d/"journal",store=self.store,provider="fictional-v98",port=self.port,administrator=self.admin,receipt_public=self.receipt.public_key())
    def intent(self,op="delete",at=1):
        return new_intent(self.store,"fictional-v98",at,op,[self.editor],[{"user":"user:alice","object":"document:a","relation":"can_edit","allowed":op=="write"}])
    def current(self,n,active):
        x=epoch.status_http(self.port);self.assertTrue(epoch.verify_status(self.receipt.public_key(),"fictional-v98",x,n,active));return x
    def ticket(self,name="op-1",n=1):
        s=self.current(n,True)["state"];t=native.issue(self.issuer,"fictional-v98","doc-a",name,1,"fictional change",1100)
        g=epoch.epoch_guard(self.issuer,t,Authority.from_store(self.store),"user:alice","document:a",n,s["activation"]);return t,g
    def deliver(self,t,g):return epoch.submit(self.port,t,g,"fictional change")
    def test_coordinated_revocation_and_second_mutation_restore(self):
        t,g=self.ticket();i=self.intent();self.assertEqual(self.o.run(i),"opened");self.current(2,True);self.assertFalse(static_read(self.store,self.editor))
        self.assertEqual(self.deliver(t,g)["status"],"deny");self.assertEqual(self.reopen().run(i),"opened")
        j=self.intent("write",2);self.assertEqual(self.reopen().run(j),"opened");self.current(3,True);self.assertTrue(static_read(self.store,self.editor))
        self.assertEqual(self.deliver(t,g)["status"],"deny");u,v=self.ticket("op-2",3);self.assertEqual(self.deliver(u,v)["status"],"committed")
    def test_lost_close_response_never_mutates_without_verified_ack(self):
        i=self.intent();self.p.drop_fence=True;self.assertEqual(self.o.run(i),"unknown");self.current(2,False);self.assertTrue(static_read(self.store,self.editor))
        self.assertEqual(self.reopen().run(i),"opened");self.assertFalse(static_read(self.store,self.editor))
    def test_lost_mutation_response_requires_quiescence(self):
        i=self.intent();old=self.store.delete
        def lost(q):old(q);raise RuntimeError("lost response")
        self.store.delete=lost;self.assertEqual(self.o.run(i),"unknown");self.current(2,False);self.assertFalse(static_read(self.store,self.editor))
        self.store.delete=old;self.assertEqual(self.reopen().run(i),"blocked");self.current(2,False)
        self.assertEqual(self.reopen().run(i,quiescent=True),"opened");self.current(2,True)
    def test_failed_before_mutation_remains_closed_even_quiescent(self):
        i=self.intent();old=self.store.delete
        def fail(q):raise RuntimeError("not delivered")
        self.store.delete=fail;self.assertEqual(self.o.run(i),"unknown");self.store.delete=old
        self.assertEqual(self.reopen().run(i,quiescent=True),"blocked");self.current(2,False);self.assertTrue(static_read(self.store,self.editor))
    def test_lost_open_response_after_verified_mutation(self):
        i=self.intent();old=self.store.delete
        def lose_open(q):old(q);self.p.drop_fence=True
        self.store.delete=lose_open;self.assertEqual(self.o.run(i),"unknown");self.current(2,True);self.assertFalse(static_read(self.store,self.editor))
        self.store.delete=old;self.assertEqual(self.reopen().run(i),"opened");self.current(2,True)
    def test_conflicting_intent_and_tampered_journal(self):
        i=self.intent();self.p.drop_fence=True;self.assertEqual(self.o.run(i),"unknown");self.current(2,False)
        self.assertEqual(self.o.run(self.intent("write",1)),"blocked")
        with sqlite3.connect(self.d/"journal") as c:c.execute("UPDATE operations SET seal=?",("0"*128,))
        self.assertEqual(self.reopen().run(i),"blocked");self.current(2,False);self.assertTrue(static_read(self.store,self.editor))
    def test_wrong_expected_check_keeps_provider_closed(self):
        i=new_intent(self.store,"fictional-v98",1,"delete",[self.editor],[{"user":"user:alice","object":"document:a","relation":"can_edit","allowed":True}])
        self.assertEqual(self.o.run(i),"blocked");self.current(2,False);self.assertFalse(static_read(self.store,self.editor))
if __name__=="__main__":unittest.main()
