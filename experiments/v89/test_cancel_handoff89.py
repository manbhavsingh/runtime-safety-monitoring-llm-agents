import os,unittest,sys,sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v84"))
from unify84 import Broker as Old
from handoff89 import *
from demo79 import SCHEMA,KEY,VALUE,start,stop,actor
from test_observation83 import MODEL
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("pinned actual policy required")
        cls.engine=Engine(Path(p));cls.engine.__enter__()
    @classmethod
    def tearDownClass(cls):cls.engine.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000]
        self.store=self.engine.create(MODEL,[{"user":"user:alice","relation":"viewer","object":"document:a"},{"user":"user:alice","relation":"editor","object":"document:a"}],namespace="fixture")
        self.b=self.reopen();self.assertTrue(self.b.initialize_authority())
        resource=Resource("fixture","a","document:a");r=Resolver.from_schema("document.update",SCHEMA,(("alpha",resource),));self.assertEqual(self.b.initialize_registry(r),1)
        h=Host(self.b,(ContextContract(r,tuple(FieldBinding(*v) for v in (("target","target","user_input","user.form"),("value","value","user_input","user.form"),("expected_version","revision","observed_state","provider.read")))),))
        p=Principal("fixture","user:alice");t=h.open_session(p);s=make_server(h);th=start(s);self.addCleanup(stop,s,th);self.addCleanup(h.close_session,t)
        self.prov=Provider(self.d/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0]);self.assertTrue(self.prov.seed("doc-a","initial"));ps=serve(self.prov);pt=start(ps);self.addCleanup(stop,ps,pt);self.port=ps.server_port
        for k,v in (("target","alpha"),("value",VALUE)):self.assertTrue(h.attach_fact(self.b.publish_fact(p,k,v,source="user_input",source_id="user.form",expected_version=0)))
        co=PinnedCoordinator(self.store,self.b);x=fetch(self.b,co,p,resource,self.port,expected_version=0);self.assertTrue(h.attach_fact(x["fact"]))
        q=actor(s.server_port,t,{"function":"document.update"});v=h.inspect(t,q["ticket"]);self.plan=h.approve(t,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertIsNotNone(self.plan)
        rt=Runtime(self.b,self.plan,co);rs=make_server(rt);tt=start(rs);self.addCleanup(stop,rs,tt);rtok=rt.open_session();self.addCleanup(rt.close,rtok)
        q=actor(rs.server_port,rtok,{"function":"document.update","arguments":self.plan.preview["arguments"],"request_id":"one"});v=rt.inspect(rtok,q["ticket"])
        self.assertTrue(rt.confirm(rtok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        hv=self.b.preview_handoff(self.plan);self.fp=hv["fingerprint"];self.assertTrue(self.b.confirm_handoff(self.plan,fingerprint=self.fp,confirmed=True));rt.close(rtok)
        self.ticket=self.b.delivery_ticket(self.plan);self.assertIsNotNone(self.ticket);self.assertEqual(self.b.task_status(self.plan.inner.task),"closed")
    def reopen(self,cls=Broker):
        return cls(self.d/"broker.sqlite",Authority.from_store(self.store),provider="fictional-docs",provider_key=KEY,provider_resources={"document:a":"doc-a"},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100})
    def cancel(self):
        return cancel_remote(self.b,self.plan,self.port,fingerprint=self.fp,confirmed=True)
    def unchanged(self):self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_cancel_first_fences_inflight_exact_ticket(self):
        x=self.cancel();self.assertEqual(x["status"],"cancelled");self.assertTrue(verify_cancellation(KEY,self.ticket,x["receipt"]));self.assertEqual(submit(self.port,self.ticket,VALUE),x);self.unchanged()
        b=self.reopen();self.assertEqual(worker(b,self.plan,PinnedCoordinator(self.store,b),self.port,VALUE)["status"],"deny")
        self.assertEqual(reconcile_remote(self.reopen(),self.plan,self.port),x)
    def test_commit_before_cancel_reports_history(self):
        self.assertEqual(worker(self.b,self.plan,PinnedCoordinator(self.store,self.b),self.port,VALUE)["status"],"committed")
        x=self.cancel();self.assertEqual(x["status"],"historical");self.assertTrue(verify_receipt(KEY,self.ticket,x["receipt"]));self.assertFalse(verify_cancellation(KEY,self.ticket,x["receipt"]));self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
    def test_cancel_response_loss_reconcile_after_both_restart_and_expiry(self):
        self.prov.drop_next_cancel_response=True;self.assertEqual(self.cancel()["status"],"unknown");self.clock[0]=1200
        q=Provider(self.d/"provider.sqlite",KEY,"fictional-docs",clock_ms=lambda:self.clock[0]);s=serve(q);t=start(s);self.addCleanup(stop,s,t)
        b=self.reopen();x=reconcile_remote(b,self.plan,s.server_port);self.assertEqual(x["status"],"cancelled");self.assertTrue(verify_cancellation(KEY,self.ticket,x["receipt"]))
        self.assertEqual(cancel_remote(b,self.plan,s.server_port,fingerprint=self.fp,confirmed=True),x);self.unchanged()
    def test_local_cancel_alone_is_not_remote_cancellation(self):
        self.assertTrue(self.b.cancel_handoff(self.plan,fingerprint=self.fp,confirmed=True));self.assertEqual(reconcile_remote(self.b,self.plan,self.port)["status"],"unknown")
        self.assertEqual(submit(self.port,self.ticket,VALUE)["status"],"committed")
        self.assertEqual(self.cancel()["status"],"historical");self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
    def test_wrong_confirmation_or_legacy_no_remote_cancel(self):
        for fp,ok in (("0"*64,True),(self.fp,False)):
            self.assertEqual(cancel_remote(self.b,self.plan,self.port,fingerprint=fp,confirmed=ok)["status"],"deny")
        self.assertEqual(cancel_remote(self.reopen(Old),self.plan,self.port,fingerprint=self.fp,confirmed=True)["status"],"deny")
        self.assertIsNone(self.reopen(Old).delivery_ticket(self.plan));self.assertEqual(reconcile_remote(self.b,self.plan,self.port)["status"],"unknown");self.unchanged()
    def test_tampered_local_handoff_refuses_remote_request(self):
        self.assertTrue(self.b.cancel_handoff(self.plan,fingerprint=self.fp,confirmed=True))
        with sqlite3.connect(self.d/"broker.sqlite") as c:c.execute("UPDATE delivery_handoff_v84 SET seal=?",("0"*64,))
        self.assertEqual(self.cancel()["status"],"deny");self.assertEqual(reconcile_remote(self.b,self.plan,self.port)["status"],"unknown");self.unchanged()
    def test_bad_remote_receipt_is_unknown_not_cancelled(self):
        from unittest.mock import patch
        with patch("handoff89.cancel_http",return_value={"status":"cancelled","receipt":{}}):
            self.assertEqual(self.cancel()["status"],"unknown")
        self.assertEqual(reconcile_remote(self.b,self.plan,self.port)["status"],"unknown");self.unchanged()
        self.assertEqual(self.cancel()["status"],"cancelled")
    def test_concurrent_authorized_retry_idempotent(self):
        import threading
        gate=threading.Barrier(3);out=[]
        def run():
            gate.wait();out.append(cancel_remote(self.reopen(),self.plan,self.port,fingerprint=self.fp,confirmed=True))
        ts=[threading.Thread(target=run) for _ in range(2)]
        for t in ts:t.start()
        gate.wait()
        for t in ts:t.join(6);self.assertFalse(t.is_alive())
        self.assertEqual([x["status"] for x in out],["cancelled","cancelled"]);self.assertEqual(out[0],out[1]);self.unchanged()
    def test_provider_unreachable_after_local_cancellation(self):
        from unittest.mock import patch
        with patch("handoff89.cancel_http",return_value={"status":"deny"}):
            self.assertEqual(self.cancel()["status"],"unknown")
        self.assertIsNotNone(self.b.cancelled_ticket(self.plan,fingerprint=self.fp));self.assertIsNone(self.b.delivery_ticket(self.plan))
        self.assertEqual(reconcile_remote(self.b,self.plan,self.port)["status"],"unknown");self.unchanged()
if __name__=="__main__":unittest.main()
