import unittest,sqlite3,json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from separated91 import *
HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name);self.now=[1000]
        self.issuer,self.cancelkey,self.receiptkey=[Ed25519PrivateKey.generate() for _ in range(3)]
        self.p=self.reopen();self.assertTrue(self.p.seed("doc-a","initial"))
        self.s,self.th=start(self.p);self.addCleanup(stop,self.s,self.th)
        self.port=self.s.server_port
    def reopen(self):
        return Provider(self.root/"db",provider="fictional-v91",issuer=self.issuer.public_key(),canceller=self.cancelkey.public_key(),receipt=self.receiptkey,clock_ms=lambda:self.now[0])
    def ticket(self,name="op-1",value="fictional change",version=1,expiry=1100):
        return issue(self.issuer,"fictional-v91","doc-a",name,version,value,expiry)
    def request(self,t):return cancel_request(self.cancelkey,t)
    def verify(self,t,x,kind):self.assertTrue(verify_terminal(self.receiptkey.public_key(),t,x,kind))
    def test_worker_public_capability_only(self):
        t=self.ticket();inp={"port":self.port,"ticket":t,"value":"fictional change","provider_public":public_hex(self.receiptkey.public_key())}
        p=subprocess.run([sys.executable,"-B",str(HERE/"worker91.py")],input=json.dumps(inp),text=True,capture_output=True,check=True,timeout=10)
        x=json.loads(p.stdout);self.assertEqual(x["status"],"committed");self.verify(t,x,"committed")
        self.assertEqual(self.p.state("doc-a"),(2,"fictional change"))
        self.assertEqual(submit(self.port,t,"fictional change")["status"],"historical")
        self.assertFalse(any(key in json.dumps(inp) for key in ("private_key","issuer_private","cancel_private")))
    def test_wrong_roles_and_payload(self):
        t=self.ticket()
        wrong=issue(self.cancelkey,"fictional-v91","doc-a","op-2",1,"fictional change",1100)
        self.assertEqual(submit(self.port,wrong,"fictional change")["status"],"deny")
        self.assertEqual(cancel_http(self.port,t,cancel_request(self.issuer,t))["status"],"deny")
        self.assertEqual(submit(self.port,t,"different fictional change")["status"],"deny")
        self.assertEqual(lookup(self.port,t)["status"],"unknown");self.assertEqual(self.p.state("doc-a"),(1,"initial"))
    def test_distinct_role_keys_REQUIRED(self):
        with self.assertRaises(ValueError):
            Provider(self.root/"bad",provider="fictional-v91",issuer=self.issuer.public_key(),canceller=self.issuer.public_key(),receipt=self.receiptkey,clock_ms=lambda:self.now[0])
    def test_cancel_before_and_commit_before(self):
        t=self.ticket();x=cancel_http(self.port,t,self.request(t));self.assertEqual(x["status"],"cancelled");self.verify(t,x,"cancelled");self.assertEqual(submit(self.port,t,"fictional change"),x)
        u=self.ticket(name="op-2");y=submit(self.port,u,"fictional change");self.verify(u,y,"committed")
        z=cancel_http(self.port,u,self.request(u));self.assertEqual(z["status"],"historical");self.verify(u,z,"historical")
        self.assertFalse(verify_terminal(self.receiptkey.public_key(),u,z,"cancelled"));self.assertEqual(self.p.state("doc-a"),(2,"fictional change"))
    def test_wrong_version_and_expiry(self):
        t=self.ticket(version=2);self.assertEqual(submit(self.port,t,"fictional change")["status"],"deny")
        u=self.ticket(name="op-2");self.now[0]=1100;self.assertEqual(submit(self.port,u,"fictional change")["status"],"deny")
        self.assertEqual(lookup(self.port,u)["status"],"unknown")
        x=cancel_http(self.port,u,self.request(u));self.verify(u,x,"cancelled");self.assertEqual(self.p.state("doc-a"),(1,"initial"))
    def test_lost_response_and_reopen(self):
        t=self.ticket();self.p.drop_next="cancelled";self.assertEqual(cancel_http(self.port,t,self.request(t))["status"],"unknown");self.now[0]=1100
        p2=self.reopen();x=p2.lookup(t);self.verify(t,x,"cancelled");self.assertEqual(p2.apply(t,"fictional change"),x)
        self.assertEqual(p2.state("doc-a"),(1,"initial"))
    def test_forged_receipt_and_tampered_provider_record(self):
        t=self.ticket();x=submit(self.port,t,"fictional change");self.verify(t,x,"committed")
        self.assertFalse(verify_terminal(self.issuer.public_key(),t,x,"committed"))
        bad=json.loads(json.dumps(x));bad["receipt"]["signature"]="00"*64;self.assertFalse(verify_terminal(self.receiptkey.public_key(),t,bad,"committed"))
        with sqlite3.connect(self.root/"db") as c:c.execute("UPDATE terminal SET receipt='{}'")
        self.assertEqual(lookup(self.port,t)["status"],"unknown");self.assertNotIn(submit(self.port,t,"fictional change")["status"],("committed","historical"));self.assertEqual(self.p.state("doc-a"),(2,"fictional change"))
    def test_key_and_clock_pins(self):
        t=self.ticket();self.now[0]=999;self.assertEqual(submit(self.port,t,"fictional change")["status"],"deny")
        with self.assertRaises(ValueError):Provider(self.root/"db",provider="fictional-v91",issuer=Ed25519PrivateKey.generate().public_key(),canceller=self.cancelkey.public_key(),receipt=self.receiptkey,clock_ms=lambda:self.now[0])
        self.assertEqual(self.p.state("doc-a"),(1,"initial"))
    def test_concurrent_cancel_and_commit_one_terminal(self):
        import threading
        version=1
        for i in range(10):
            t=self.ticket(name="race-"+str(i),version=version);gate=threading.Barrier(3);out={}
            def go(k,fn):gate.wait();out[k]=fn()
            a=threading.Thread(target=go,args=("write",lambda:submit(self.port,t,"fictional change")))
            b=threading.Thread(target=go,args=("cancel",lambda:cancel_http(self.port,t,self.request(t))))
            a.start();b.start();gate.wait();a.join(5);b.join(5);self.assertFalse(a.is_alive() or b.is_alive())
            x=lookup(self.port,t)
            if x["status"]=="historical":
                version+=1;self.verify(t,x,"historical");self.assertEqual(out["write"]["status"],"committed");self.assertEqual(out["cancel"]["status"],"historical")
            else:
                self.verify(t,x,"cancelled");self.assertEqual(out["write"],x);self.assertEqual(out["cancel"],x)
            self.assertEqual(self.p.state("doc-a")[0],version)
    def test_same_operation_different_ticket_and_cross_resource(self):
        t=self.ticket();x=cancel_http(self.port,t,self.request(t));self.verify(t,x,"cancelled")
        u=self.ticket(value="different fictional change");self.assertEqual(submit(self.port,u,"different fictional change")["status"],"deny")
        v=issue(self.issuer,"fictional-v91","doc-other","op-1",1,"fictional change",1100)
        self.assertEqual(cancel_http(self.port,v,self.request(t))["status"],"deny");self.assertEqual(self.p.state("doc-a"),(1,"initial"))
    def test_lost_commit_and_expired_historical_receipt(self):
        t=self.ticket();self.p.drop_next="committed";self.assertEqual(submit(self.port,t,"fictional change")["status"],"unknown")
        self.now[0]=1100;self.verify(t,self.reopen().lookup(t),"historical")
        self.assertEqual(cancel_http(self.port,t,self.request(t))["status"],"historical");self.assertEqual(self.p.state("doc-a"),(2,"fictional change"))
if __name__=="__main__":unittest.main()
