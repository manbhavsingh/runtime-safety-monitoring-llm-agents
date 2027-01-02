import json,sqlite3,threading,unittest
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
        restart=make_server(q);th=threading.Thread(target=restart.serve_forever,kwargs={"poll_interval":.01},daemon=True);th.start()
        try:
            z=submit(restart.server_port,t,"new");self.assertEqual(z["status"],"historical")
            self.assertTrue(verify_receipt(KEY,t,z["receipt"]));self.assertEqual(q.state("doc-a"),(2,"new"))
        finally:restart.shutdown();th.join(2);restart.server_close()
    def test_state_and_receipt_tamper(self):
        t=self.ticket("a");x=self.send(t);self.assertEqual(x["status"],"committed")
        with sqlite3.connect(self.db) as c:c.execute("UPDATE operations SET receipt=? WHERE operation_id='a'",(json.dumps(dict(x["receipt"],version=99)),))
        self.assertEqual(self.send(t)["status"],"deny")
        with sqlite3.connect(self.db) as c:c.execute("UPDATE docs SET version=1 WHERE resource='doc-a'")
        self.assertIsNone(self.p.state("doc-a"));self.assertEqual(self.send(self.ticket("b"))["status"],"deny")
    def test_provider_identity_and_watermark_deletion(self):
        wrong=Provider(self.db,KEY,"different-provider",clock_ms=lambda:self.clock[0])
        self.assertIsNone(wrong.state("doc-a"))
        with sqlite3.connect(self.db) as c:c.execute("DELETE FROM meta")
        restart=Provider(self.db,KEY,"fictional-docs",clock_ms=lambda:self.clock[0])
        self.assertEqual(restart.apply(self.ticket("a"),"new")["status"],"deny")
if __name__=="__main__":unittest.main()
