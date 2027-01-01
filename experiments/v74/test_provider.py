import json,threading,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from provider74 import Provider,issue,verify_receipt,make_server,submit
KEY=b"fictional-key-for-fixtures-only!"*2
class ProviderTests(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"provider.sqlite";self.clock=[1000]
        self.p=Provider(self.db,KEY,"fictional-docs",clock_ms=lambda:self.clock[0])
        self.assertTrue(self.p.seed("doc-a","initial"))
        self.s=make_server(self.p);self.t=threading.Thread(target=self.s.serve_forever,kwargs={"poll_interval":.01},daemon=True);self.t.start()
        self.addCleanup(self.stop)
    def stop(self):self.s.shutdown();self.t.join(2);self.s.server_close()
    def ticket(self,oid,expected=1,value="new",expires=1100,resource="doc-a",provider="fictional-docs"):
        return issue(KEY,provider,resource,oid,expected,value,expires)
    def send(self,ticket,value="new"):
        return submit(self.s.server_port,ticket,value)
    def test_exact_commit_replay_and_conflict(self):
        t=self.ticket("a");x=self.send(t);self.assertEqual(x["status"],"committed")
        self.assertTrue(verify_receipt(KEY,t,x["receipt"]));self.assertEqual(self.p.state("doc-a"),(2,"new"))
        self.clock[0]=1200
        y=self.send(t);self.assertEqual(y["status"],"historical");self.assertEqual(y["receipt"],x["receipt"])
        self.assertEqual(self.p.state("doc-a"),(2,"new"))
        self.assertEqual(self.send(self.ticket("a",2,"other",1300),"other")["status"],"deny")
        bad=dict(x["receipt"],version=99);self.assertFalse(verify_receipt(KEY,t,bad))
    def test_expiry_bad_signature_payload_and_version(self):
        t=self.ticket("a");self.assertEqual(self.send(t,"changed")["status"],"deny")
        bad=dict(t,expires_ms=9999);self.assertEqual(self.send(bad)["status"],"deny")
        self.assertEqual(self.send(self.ticket("b",expected=3))["status"],"deny")
        self.assertEqual(self.send(self.ticket("c",provider="wrong"))["status"],"deny")
        self.clock[0]=1100;self.assertEqual(self.send(t)["status"],"deny")
        self.clock[0]=1099
        self.assertEqual(self.send(t)["status"],"deny");self.assertEqual(self.p.state("doc-a"),(1,"initial"))
    def test_concurrent_writers(self):
        a,b=self.ticket("a",value="x"),self.ticket("b",value="y");results=[];gate=threading.Barrier(3)
        def send(t,v):gate.wait();results.append(self.send(t,v))
        ts=[threading.Thread(target=send,args=(t,v)) for t,v in ((a,"x"),(b,"y"))]
        for th in ts:th.start()
        gate.wait()
        for th in ts:th.join(4)
        self.assertEqual(sorted(x["status"] for x in results),["committed","deny"])
        self.assertEqual(self.p.state("doc-a")[0],2)
    def test_lost_response_recovery_after_restart(self):
        t=self.ticket("a");self.p.drop_next_response=True
        self.assertEqual(self.send(t)["status"],"unknown");self.assertEqual(self.p.state("doc-a"),(2,"new"))
        q=Provider(self.db,KEY,"fictional-docs",clock_ms=lambda:self.clock[0])
        self.assertEqual(q.state("doc-a"),(2,"new"))
        z=q.apply(t,"new");self.assertEqual(z["status"],"historical")
        self.assertTrue(verify_receipt(KEY,t,z["receipt"]));self.assertEqual(q.state("doc-a"),(2,"new"))
if __name__=="__main__":unittest.main()
