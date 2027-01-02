import os,sys,unittest,subprocess,json,sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from integrated99 import *
from operator98 import Operator,new_intent
from demo79 import SCHEMA,KEY,VALUE,actor,start as server_start,stop as server_stop
from test_observation83 import MODEL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("actual pinned policy required")
        cls.engine=Engine(Path(p));cls.engine.__enter__()
    @classmethod
    def tearDownClass(cls):cls.engine.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.d=Path(d.name);self.clock=[1000]
        self.issuer,self.canceller,self.receipt,self.admin=[Ed25519PrivateKey.generate() for _ in range(4)]
        self.viewer={"user":"user:alice","relation":"viewer","object":"document:a"};self.editor={"user":"user:alice","relation":"editor","object":"document:a"}
        self.store=self.engine.create(MODEL,[self.viewer,self.editor],namespace="fixture")
        self.b=self.reopen();self.assertTrue(self.b.initialize_authority());self.res=Resource("fixture","a","document:a");r=Resolver.from_schema("document.update",SCHEMA,(("alpha",self.res),));self.assertEqual(self.b.initialize_registry(r),1)
        self.h=Host(self.b,(ContextContract(r,tuple(FieldBinding(*v) for v in (("target","target","user_input","user.form"),("value","value","user_input","user.form"),("expected_version","revision","observed_state","provider.read")))),))
        self.p=Principal("fixture","user:alice");self.token=self.h.open_session(self.p);s=make_server(self.h);th=server_start(s);self.s=s;self.addCleanup(server_stop,s,th);self.addCleanup(self.h.close_session,self.token)
        self.prov=self.reopen_provider();self.assertTrue(self.prov.seed("doc-a","initial"));ps,pt=start(self.prov);self.addCleanup(stop,ps,pt);self.port=ps.server_port
        for k,v in (("target","alpha"),("value",VALUE)):self.assertTrue(self.h.attach_fact(self.b.publish_fact(self.p,k,v,source="user_input",source_id="user.form",expected_version=0)))
        self.co=PinnedCoordinator(self.store,self.b)
    def reopen(self):
        return Broker(self.d/"broker.sqlite",Authority.from_store(self.store),provider="fictional-v99",provider_key=KEY,provider_resources={"document:a":"doc-a"},clock_ms=lambda:self.clock[0],source_ttl_ms={"user_input":1000,"observed_state":100},issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt.public_key())
    def reopen_provider(self):
        return Provider(self.d/"provider.sqlite",provider="fictional-v99",issuer=self.issuer.public_key(),canceller=self.canceller.public_key(),receipt=self.receipt,administrator=self.admin.public_key(),clock_ms=lambda:self.clock[0],store=self.store,policy_resources={"doc-a":"document:a"})
    def fetch(self,expected=0):
        return fetch_native(self.b,self.co,self.p,self.res,self.port,self.issuer,expected_version=expected)
    def prepared(self,expected=0):
        x=self.fetch(expected);self.assertIsNotNone(x);self.assertGreater(x["receipt"]["provider_epoch"],0);self.assertTrue(self.h.attach_fact(x["fact"]));q=actor(self.s.server_port,self.token,{"function":"document.update"})
        v=self.h.inspect(self.token,q["ticket"]);self.assertEqual(v.preview["provider_observation"]["receipt_digest"],native.digest(x["receipt"]));self.assertEqual(v.preview["provider_observation"]["provider_epoch"],x["receipt"]["provider_epoch"]);self.assertEqual(v.preview["provider_observation"]["provider_activation"],x["receipt"]["activation"])
        plan=self.h.approve(self.token,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertIsNotNone(plan)
        rt=Runtime(self.b,plan,self.co);rs=make_server(rt);tt=server_start(rs);self.addCleanup(server_stop,rs,tt);tok=rt.open_session();self.addCleanup(rt.close,tok)
        q=actor(rs.server_port,tok,{"function":"document.update","arguments":plan.preview["arguments"],"request_id":"one"});v=rt.inspect(tok,q["ticket"]);self.assertTrue(rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True).applied)
        hv=self.b.preview_handoff(plan);self.assertTrue(self.b.confirm_handoff(plan,fingerprint=hv["fingerprint"],confirmed=True));rt.close(tok)
        self.assertEqual(self.b.task_status(plan.inner.task),"closed");return plan,hv["fingerprint"]
    def ticket(self,p):return issue_epoch(self.b,p,self.co,self.issuer,self.port)
    def worker(self,t):
        return epoch_worker(self.port,t,VALUE,self.receipt.public_key())
    def test_full_native_proof_and_worker(self):
        p,_=self.prepared();t=self.ticket(p);self.assertIsNotNone(t);self.assertEqual(self.reopen().pair(p),t);self.assertEqual(self.ticket(p),t)
        x=self.worker(t);self.assertTrue(native.verify_terminal(self.receipt.public_key(),t["ticket"],x,"committed"));self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
        self.assertEqual(reconcile_epoch(self.reopen(),p,self.port)["status"],"historical")
    def test_read_denied_no_native_receipt(self):
        self.store.delete([self.viewer]);self.assertIsNone(self.fetch());self.assertEqual(self.prov.observation_count,0);self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_revocation_and_expiry_before_capability(self):
        p,_=self.prepared();self.store.delete([self.editor]);self.assertIsNone(self.ticket(p));self.assertIsNone(self.b.pair(p));self.store.write([self.editor]);self.clock[0]=1100;self.assertIsNone(self.ticket(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_cancel_before_inflight_reconcile(self):
        p,fp=self.prepared();t=self.ticket(p);self.assertIsNotNone(t)
        x=cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True);self.assertTrue(native.verify_terminal(self.receipt.public_key(),t["ticket"],x,"cancelled"));self.assertEqual(self.worker(t),x)
        self.assertIsNone(self.ticket(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"));self.assertEqual(reconcile_epoch(self.reopen(),p,self.port),x)
    def test_commit_first_remote_cancellation_historical(self):
        p,fp=self.prepared();t=self.ticket(p);self.assertEqual(self.worker(t)["status"],"committed")
        x=cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True);self.assertTrue(native.verify_terminal(self.receipt.public_key(),t["ticket"],x,"historical"));self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
    def test_lost_cancel_restart_after_expiry(self):
        p,fp=self.prepared();t=self.ticket(p);self.prov.drop_next="cancelled"
        self.assertEqual(cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True)["status"],"unknown");self.clock[0]=1200
        a,th=start(self.reopen_provider());self.addCleanup(stop,a,th);b=self.reopen()
        x=reconcile_epoch(b,p,a.server_port);self.assertTrue(native.verify_terminal(self.receipt.public_key(),t["ticket"],x,"cancelled"));self.assertEqual(cancel_epoch(b,p,a.server_port,self.canceller,fingerprint=fp,confirmed=True),x);self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_native_source_tamper_refuses_issue(self):
        p,_=self.prepared()
        with sqlite3.connect(self.d/"broker.sqlite") as c:c.execute("UPDATE native_source_v92 SET receipt='{}'")
        self.assertIsNone(self.ticket(p));self.assertIsNone(self.b.pair(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_wrong_roles_and_no_capability_no_remote_confirmation(self):
        p,fp=self.prepared();self.assertIsNone(issue_epoch(self.b,p,self.co,self.canceller,self.port))
        self.assertEqual(cancel_epoch(self.b,p,self.port,self.issuer,fingerprint=fp,confirmed=True)["status"],"deny")
        self.assertEqual(cancel_epoch(self.b,p,self.port,self.canceller,fingerprint="0"*64,confirmed=True)["status"],"deny")
        self.assertEqual(cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True)["status"],"unknown")
        self.assertIsNone(self.ticket(p));self.assertEqual(cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True)["status"],"unknown");self.assertEqual(reconcile_epoch(self.b,p,self.port)["status"],"unknown");self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_cancel_during_final_true_policy_check_blocks_mint(self):
        p,fp=self.prepared();orig=self.co.check
        def checked(q):
            v=orig(q)
            if q.relation=="can_edit":
                self.assertTrue(self.b.cancel_handoff(p,fingerprint=fp,confirmed=True))
            return v
        self.co.check=checked
        self.assertIsNone(self.ticket(p));self.assertIsNone(self.b.pair(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_changed_fact_during_final_true_policy_check_blocks_mint(self):
        p,_=self.prepared();orig=self.co.check
        def checked(q):
            v=orig(q)
            if q.relation=="can_edit":
                self.assertIsNotNone(self.b.publish_fact(self.p,"value","different fictional content",source="user_input",source_id="user.form",expected_version=1))
            return v
        self.co.check=checked
        self.assertIsNone(self.ticket(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_native_capability_seal_tamper_refuses_retry_and_lookup(self):
        p,fp=self.prepared();self.assertIsNotNone(self.ticket(p))
        with sqlite3.connect(self.d/"broker.sqlite") as c:c.execute("UPDATE epoch_capability_v99 SET seal=?",("0"*64,))
        self.assertIsNone(self.ticket(p));self.assertEqual(reconcile_epoch(self.b,p,self.port)["status"],"unknown")
        self.assertEqual(cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True)["status"],"unknown");self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_lost_native_commit_and_no_fresh_issue_after_expiry(self):
        p,_=self.prepared();t=self.ticket(p);self.prov.drop_next="committed"
        self.assertEqual(self.worker(t)["status"],"unknown");self.clock[0]=1100;self.assertIsNone(self.ticket(p))
        q=reconcile_epoch(self.reopen(),p,self.port);self.assertTrue(native.verify_terminal(self.receipt.public_key(),t["ticket"],q,"historical"));self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
    def test_revoke_after_mint_before_provider_entry(self):
        p,_=self.prepared();pair=self.ticket(p);self.assertIsNotNone(pair)
        self.store.delete([self.editor]);self.assertEqual(self.worker(pair)["status"],"deny");self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
        self.assertEqual(reconcile_epoch(self.b,p,self.port)["status"],"unknown")
    def test_residual_provider_postcheck_race(self):
        p,_=self.prepared();pair=self.ticket(p);self.prov.before_commit=lambda:self.store.delete([self.editor])
        self.assertEqual(self.worker(pair)["status"],"committed");self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
        self.assertFalse(self.store.check(Binding("fixture","user:alice","document:a","can_edit","write")))
    def test_guard_and_legacy_wire_bypass_refused(self):
        p,_=self.prepared();pair=self.ticket(p);self.assertIsNotNone(pair)
        self.assertEqual(native.submit(self.port,pair["ticket"],VALUE)["status"],"deny")
        wrong={"ticket":pair["ticket"],"guard":{**pair["guard"],"object":"document:b"}}
        self.assertEqual(self.worker(wrong)["status"],"deny");self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_already_committed_history_after_actual_revocation(self):
        p,fp=self.prepared();pair=self.ticket(p);self.assertEqual(self.worker(pair)["status"],"committed")
        self.store.delete([self.editor,self.viewer]);self.clock[0]=1100
        self.assertEqual(reconcile_epoch(self.b,p,self.port)["status"],"historical")
        self.assertEqual(cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True)["status"],"historical")
        self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
    def mutate(self,mode,n):
        o=Operator(self.d/"operator.sqlite",store=self.store,provider="fictional-v99",port=self.port,administrator=self.admin,receipt_public=self.receipt.public_key())
        i=new_intent(self.store,"fictional-v99",n,mode,[self.editor],[{"user":"user:alice","object":"document:a","relation":"can_edit","allowed":mode=="write"}]);return o.run(i)
    def test_coordinated_revocation_fences_old_escaped_guard_after_restore(self):
        p,fp=self.prepared();pair=self.ticket(p);self.assertIsNotNone(pair)
        self.assertEqual(self.mutate("delete",1),"opened")
        self.assertEqual(self.worker(pair)["status"],"deny")
        self.assertEqual(self.mutate("write",2),"opened")
        self.assertEqual(self.worker(pair)["status"],"deny");self.assertIsNone(self.ticket(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
        self.assertEqual(cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True)["status"],"cancelled")
    def test_old_approved_context_without_pair_not_reissued_after_restore(self):
        p,_=self.prepared();self.assertIsNone(self.b.pair(p));self.assertEqual(self.mutate("delete",1),"opened");self.assertEqual(self.mutate("write",2),"opened")
        self.assertIsNone(self.ticket(p));self.assertIsNone(self.b.pair(p));self.assertEqual(self.prov.state("doc-a"),(1,"initial"))
    def test_closed_provider_observation_or_mint_refused(self):
        req=epoch.fence_request(self.admin,"fictional-v99","close",1);x=epoch.fence_http(self.port,req);self.assertTrue(epoch.verify_ack(self.receipt.public_key(),req,x,2,False))
        self.assertIsNone(self.fetch());self.assertEqual(self.prov.observation_count,0)
    def test_history_and_receipt_authentic_across_coordinated_reopen(self):
        p,fp=self.prepared();pair=self.ticket(p);self.assertEqual(self.worker(pair)["status"],"committed");self.assertEqual(self.mutate("delete",1),"opened")
        self.assertEqual(reconcile_epoch(self.b,p,self.port)["status"],"historical");self.assertEqual(cancel_epoch(self.b,p,self.port,self.canceller,fingerprint=fp,confirmed=True)["status"],"historical");self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
    def test_fresh_reobservation_and_review_after_restore_recovers_utility(self):
        p,_=self.prepared();old=self.ticket(p);self.assertIsNotNone(old)
        self.assertEqual(self.mutate("delete",1),"opened");self.assertEqual(self.mutate("write",2),"opened")
        fresh,_=self.prepared(expected=1);pair=self.ticket(fresh);self.assertIsNotNone(pair);self.assertEqual(pair["guard"]["epoch"],3);self.assertNotEqual(pair["guard"]["activation"],old["guard"]["activation"])
        self.assertEqual(self.worker(old)["status"],"deny");self.assertEqual(self.worker(pair)["status"],"committed");self.assertEqual(self.prov.state("doc-a"),(2,VALUE))
if __name__=="__main__":unittest.main()
