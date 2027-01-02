import os,sys,unittest,threading,sqlite3,json
from pathlib import Path
from tempfile import TemporaryDirectory
from provider88 import Provider,serve,request_cancel,cancel_http,submit,lookup,verify_cancellation
from provider74 import issue,verify_receipt,Provider as OldProvider
KEY=b"fictional-provider-cooperative-cancel-key"
def start(s):
    t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
class CancellationTests(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name);self.clock=[1000]
        self.p=Provider(self.root/"db.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0]);self.assertTrue(self.p.seed("doc-a","initial"))
        self.s=serve(self.p);t=start(self.s);self.addCleanup(stop,self.s,t)
    def ticket(self,name="fixture-op",version=1,value="candidate",expiry=1100):return issue(KEY,"fictional-docs","doc-a",name,version,value,expiry)
    def cancel(self,t):return cancel_http(self.s.server_port,t,request_cancel(KEY,t))
    def check_cancelled(self,t,x):
        self.assertEqual(x["status"],"cancelled");self.assertTrue(verify_cancellation(KEY,t,x["receipt"]))
    def test_cancel_first_and_restart(self):
        t=self.ticket();x=self.cancel(t);self.check_cancelled(t,x)
        self.check_cancelled(t,submit(self.s.server_port,t,"candidate"))
        self.assertEqual(self.p.state("doc-a"),(1,"initial"))
        q=Provider(self.root/"db.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0])
        self.assertEqual(q.lookup(t),x);self.assertEqual(q.cancel(t,request_cancel(KEY,t)),x)
        self.assertEqual(q.state("doc-a"),(1,"initial"))
    def test_commit_first_no_false_cancellation(self):
        t=self.ticket();x=submit(self.s.server_port,t,"candidate");self.assertEqual(x["status"],"committed")
        y=self.cancel(t);self.assertEqual(y["status"],"historical");self.assertTrue(verify_receipt(KEY,t,y["receipt"]))
        self.assertFalse(verify_cancellation(KEY,t,y["receipt"]));self.assertEqual(self.p.state("doc-a"),(2,"candidate"))
    def test_lost_response_lookup_and_expiry(self):
        t=self.ticket();self.p.drop_next_cancel_response=True
        self.assertEqual(self.cancel(t)["status"],"unknown")
        self.clock[0]=1200;self.check_cancelled(t,lookup(self.s.server_port,t))
        self.check_cancelled(t,self.cancel(t));self.assertEqual(self.p.state("doc-a"),(1,"initial"))
        self.assertEqual(lookup(self.s.server_port,self.ticket("absent"))["status"],"unknown")
    def test_cancellation_is_safe_despite_clock_rollback(self):
        t=self.ticket();self.clock[0]=999
        self.check_cancelled(t,self.cancel(t));self.clock[0]=1001
        self.check_cancelled(t,submit(self.s.server_port,t,"candidate"));self.assertEqual(self.p.state("doc-a"),(1,"initial"))
    def test_bad_signature_and_conflict(self):
        t=self.ticket();wrong=dict(request_cancel(KEY,t),ticket_digest="0"*64)
        self.assertNotEqual(cancel_http(self.s.server_port,t,wrong)["status"],"cancelled")
        self.check_cancelled(t,self.cancel(t));other=self.ticket(value="different")
        self.assertNotEqual(self.cancel(other)["status"],"cancelled");self.assertNotEqual(submit(self.s.server_port,other,"different")["status"],"committed")
        self.assertEqual(self.p.state("doc-a"),(1,"initial"))
    def test_tampered_tombstone_and_legacy(self):
        t=self.ticket();self.check_cancelled(t,self.cancel(t))
        with sqlite3.connect(self.root/"db.sqlite") as c:c.execute("UPDATE cancellations_v88 SET receipt='{}'")
        self.assertNotIn(submit(self.s.server_port,t,"candidate")["status"],("committed","historical"))
        self.assertEqual(self.p.state("doc-a"),(1,"initial"))
        old=OldProvider(self.root/"db.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0])
        self.assertNotEqual(old.apply(t,"candidate")["status"],"committed")
        other=OldProvider(self.root/"old.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0]);self.assertTrue(other.seed("doc-a","initial"))
        new=Provider(self.root/"old.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0])
        self.assertNotEqual(new.apply(t,"candidate")["status"],"committed")
    def test_concurrent_commit_cancel_serializable(self):
        version=1
        for i in range(12):
            t=self.ticket("race-"+str(i),version,"candidate-"+str(i))
            gate=threading.Barrier(3);out={}
            def go(k,fn):gate.wait();out[k]=fn()
            a=threading.Thread(target=go,args=("write",lambda:submit(self.s.server_port,t,"candidate-"+str(i))))
            b=threading.Thread(target=go,args=("cancel",lambda:self.cancel(t)))
            a.start();b.start();gate.wait();a.join(5);b.join(5);self.assertFalse(a.is_alive() or b.is_alive())
            x=lookup(self.s.server_port,t)
            if x["status"]=="historical":
                version+=1;self.assertTrue(verify_receipt(KEY,t,x["receipt"]));self.assertEqual(out["write"]["status"],"committed");self.assertEqual(out["cancel"]["status"],"historical")
            else:
                self.check_cancelled(t,x);self.check_cancelled(t,out["write"]);self.check_cancelled(t,out["cancel"])
            self.assertEqual(self.p.state("doc-a")[0],version)
if __name__=="__main__":unittest.main()
