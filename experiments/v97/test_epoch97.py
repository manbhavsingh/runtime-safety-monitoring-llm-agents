import os,sys,threading,unittest,sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from epoch97 import *
from test_observation83 import MODEL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        e=os.environ.get("V21_OPENFGA")
        if not e:raise unittest.SkipTest("actual pinned policy required")
        cls.e=Engine(Path(e));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000]
        self.issuer,self.cancelkey,self.receipt,self.admin=[Ed25519PrivateKey.generate() for _ in range(4)]
        self.viewer={"user":"user:alice","relation":"viewer","object":"document:a"};self.editor={"user":"user:alice","relation":"editor","object":"document:a"};self.store=self.e.create(MODEL,[self.viewer,self.editor],namespace="fixture")
        self.p=self.reopen();self.assertTrue(self.p.seed("doc-a","initial"));self.s,self.th=start(self.p);self.addCleanup(stop,self.s,self.th);self.port=self.s.server_port
    def reopen(self):
        return Provider(self.d/"db",provider="fictional-v97",issuer=self.issuer.public_key(),canceller=self.cancelkey.public_key(),receipt=self.receipt,administrator=self.admin.public_key(),clock_ms=lambda:self.clock[0],store=self.store,policy_resources={"doc-a":"document:a"})
    def capability(self,op="op-1",epoch=1,version=1):
        t=native.issue(self.issuer,"fictional-v97","doc-a",op,version,"fictional change",1100)
        x=status_http(self.port);a=x.get("state",{}).get("activation") if x.get("state",{}).get("epoch")==epoch else None
        g=epoch_guard(self.issuer,t,Authority.from_store(self.store),"user:alice","document:a",epoch,a or "0"*64);return t,g
    def request(self,op,epoch):return fence_request(self.admin,"fictional-v97",op,epoch)
    def close(self,epoch=1):return fence_http(self.port,self.request("close",epoch))
    def open(self,epoch=2):return fence_http(self.port,self.request("open",epoch))
    def current(self,epoch,open_):
        x=status_http(self.port);self.assertTrue(verify_status(self.receipt.public_key(),"fictional-v97",x,epoch,open_));return x
    def deliver(self,t,g):return submit(self.port,t,g,"fictional change")
    def check_ack(self,req,x,epoch,open_):self.assertTrue(verify_ack(self.receipt.public_key(),req,x,epoch,open_))
    def test_close_before_actual_revocation_and_reopen(self):
        t,g=self.capability();self.current(1,True);x=self.close();self.check_ack(self.request("close",1),x,2,False);self.current(2,False)
        self.store.delete([self.editor]);self.assertFalse(self.store.check(Binding("fixture","user:alice","document:a","can_edit","write")))
        self.assertEqual(self.deliver(t,g)["status"],"deny");self.assertEqual(self.p.state("doc-a"),(1,"initial"))
        x=self.open();self.check_ack(self.request("open",2),x,2,True);self.current(2,True);self.store.write([self.editor])
        self.assertEqual(self.deliver(t,g)["status"],"deny")
        u,v=self.capability("op-2",2);self.assertEqual(self.deliver(u,v)["status"],"committed")
    def test_commit_before_close_truthful_history(self):
        t,g=self.capability();self.assertEqual(self.deliver(t,g)["status"],"committed");self.close();self.current(2,False)
        self.assertEqual(self.deliver(t,g)["status"],"historical");self.assertEqual(native.lookup(self.port,t)["status"],"historical");self.assertEqual(self.p.state("doc-a"),(2,"fictional change"))
    def test_lost_close_response_restart_and_idempotence(self):
        req=self.request("close",1);self.p.drop_fence=True;self.assertEqual(fence_http(self.port,req)["status"],"unknown")
        p=self.reopen();s,th=start(p);self.addCleanup(stop,s,th)
        x=status_http(s.server_port);self.assertTrue(verify_status(self.receipt.public_key(),"fictional-v97",x,2,False))
        y=fence_http(s.server_port,req);self.check_ack(req,y,2,False)
        t,g=self.capability();self.assertEqual(submit(s.server_port,t,g,"fictional change")["status"],"deny")
        self.open();self.current(2,True);self.check_ack(req,fence_http(self.port,req),2,False);self.current(2,True)
    def test_wrong_admin_role_and_stale(self):
        r=fence_request(self.issuer,"fictional-v97","close",1);self.assertEqual(fence_http(self.port,r)["status"],"deny")
        self.assertEqual(self.open(1)["status"],"deny");self.current(1,True);self.close();self.assertEqual(self.close(2)["status"],"deny");self.assertEqual(self.open(3)["status"],"deny");self.current(2,False)
    def test_closed_epoch_new_ticket_refused(self):
        self.close();t,g=self.capability(epoch=2);self.assertEqual(self.deliver(t,g)["status"],"deny");self.open();self.assertEqual(self.deliver(t,g)["status"],"deny");u,v=self.capability("op-2",2);self.assertEqual(self.deliver(u,v)["status"],"committed")
    def test_tampered_epoch_and_downgrade(self):
        import guard94
        with self.assertRaises(ValueError):guard94.Provider(self.d/"db",provider="fictional-v97",issuer=self.issuer.public_key(),canceller=self.cancelkey.public_key(),receipt=self.receipt,clock_ms=lambda:self.clock[0],store=self.store,policy_resources={"doc-a":"document:a"})
        with sqlite3.connect(self.d/"db") as c:c.execute("UPDATE fence_state SET seal=?",("0"*128,))
        t,g=self.capability();self.assertNotEqual(self.deliver(t,g)["status"],"committed");self.assertEqual(status_http(self.port)["status"],"unknown")
    def test_actual_cross_system_out_of_band_counterexample(self):
        t,g=self.capability();self.p.before_commit=lambda:self.store.delete([self.editor])
        self.assertEqual(self.deliver(t,g)["status"],"committed");self.assertFalse(self.store.check(Binding("fixture","user:alice","document:a","can_edit","write")))
    def test_concurrent_close_vs_commit(self):
        for i in range(8):
            epoch=1+i;self.current(epoch,True);version=self.p.state("doc-a")[0];t,g=self.capability("race-"+str(i),epoch,version)
            gate=threading.Barrier(3);out={}
            def go(k,fn):gate.wait();out[k]=fn()
            a=threading.Thread(target=go,args=("write",lambda:self.deliver(t,g)));b=threading.Thread(target=go,args=("close",lambda:self.close(epoch)))
            a.start();b.start();gate.wait();a.join(5);b.join(5);self.assertFalse(a.is_alive() or b.is_alive())
            self.check_ack(self.request("close",epoch),out["close"],epoch+1,False);self.current(epoch+1,False)
            if out["write"]["status"]=="committed":self.assertEqual(self.p.state("doc-a")[0],version+1);self.assertEqual(self.deliver(t,g)["status"],"historical")
            else:self.assertEqual(out["write"]["status"],"deny");self.assertEqual(self.p.state("doc-a")[0],version);self.assertEqual(self.deliver(t,g)["status"],"deny")
            self.open(epoch+1);self.current(epoch+1,True)
    def test_status_challenge_replay_and_old_guard_protocol(self):
        import guard94
        x=self.current(1,True);y=self.current(1,True)
        self.assertNotEqual(x["request_nonce"],y["request_nonce"])
        self.assertFalse(verify_status(self.receipt.public_key(),"fictional-v97",{**x,"request_nonce":y["request_nonce"]},1,True))
        t,g=self.capability();old=guard94.guard(self.issuer,t,Authority.from_store(self.store),"user:alice","document:a")
        self.assertEqual(guard94.submit(self.port,t,old,"fictional change")["status"],"deny");self.assertEqual(self.deliver(t,old)["status"],"deny")
    def test_bad_admin_role_no_provider_created(self):
        with self.assertRaises(ValueError):
            Provider(self.d/"bad",provider="fictional-v97",issuer=self.issuer.public_key(),canceller=self.cancelkey.public_key(),receipt=self.receipt,administrator=self.issuer.public_key(),clock_ms=lambda:self.clock[0],store=self.store,policy_resources={"doc-a":"document:a"})
        self.assertFalse((self.d/"bad").exists())
if __name__=="__main__":unittest.main()
