import unittest
import importlib.util
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v12"))
from durable_broker import DurableBroker,Scope
from gateway import Gateway
from gate import Evidence
from application_demo import DemoClock

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("review_flow"))
        from review_flow import ReviewFlow
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.clock=DemoClock()
        self.b=DurableBroker(Path(self.tmp.name)/"db",clock_ns=self.clock)
        self.g=Gateway(self.b,monotonic=lambda:self.clock.now/1e9)
        self.f=ReviewFlow(self.g,monotonic=lambda:self.clock.now/1e9,review_ttl=2)
        self.scope=Scope("fictional-user","task")
        self.e=Evidence(True,(("fictional","read"),("fictional","write")),True)
        self.token=self.f.open_session(self.scope,self.e)
        self.write={"tool":"write_file","resource":"fictional/a","arguments":{"path":"fictional/a","content":"fictional value"},"request_id":"r"}
        self.read={"tool":"read_file","resource":"fictional/a","arguments":{"path":"fictional/a"},"request_id":"r2"}
    def test_read_allow_mutation_review_and_exact_state(self):
        from review_flow import effect_key
        self.assertTrue(self.f.submit(self.token,self.read).applied)
        result=self.f.submit(self.token,self.write)
        self.assertEqual(result.status,"review");self.assertIsNone(self.b.read_state(self.scope,effect_key(self.write)))
        self.assertEqual(self.f.confirm(self.token,result.ticket,confirmed=False).status,"review")
        self.assertTrue(self.f.confirm(self.token,result.ticket,confirmed=True).applied)
        self.assertEqual(self.b.read_state(self.scope,effect_key(self.write)),1)
        self.assertEqual(self.f.confirm(self.token,result.ticket,confirmed=True).status,"deny")
    def test_review_snapshot_frozen_and_inspection_copy(self):
        from review_flow import effect_key
        original=effect_key(self.write)
        result=self.f.submit(self.token,self.write)
        self.write["arguments"]["content"]="mutated after submit"
        snapshot=self.f.inspect_ticket(self.token,result.ticket)
        self.assertEqual(snapshot["arguments"]["content"],"fictional value")
        snapshot["arguments"]["content"]="mutated review copy"
        self.assertTrue(self.f.confirm(self.token,result.ticket,confirmed=True).applied)
        self.assertEqual(self.b.read_state(self.scope,original),1)
        self.assertIsNone(self.b.read_state(self.scope,effect_key(self.write)))

    def test_stale_evidence_and_missing_authority(self):
        r=self.f.submit(self.token,self.write)
        self.f.set_evidence(self.token,Evidence(True,None,None))
        self.assertEqual(self.f.confirm(self.token,r.ticket,confirmed=True).status,"review")
        self.f.set_evidence(self.token,Evidence(False,None,None))
        self.assertEqual(self.f.confirm(self.token,r.ticket,confirmed=True).status,"deny")
        self.f.set_evidence(self.token,self.e)
        self.assertEqual(self.f.confirm(self.token,r.ticket,confirmed=True).status,"deny")
    def test_explicit_deny_never_issues_ticket(self):
        self.f.set_evidence(self.token,Evidence(False,(),True))
        r=self.f.submit(self.token,self.write);self.assertEqual(r.status,"deny");self.assertIsNone(r.ticket)
    def test_missing_evidence_review_resolved_by_host(self):
        self.f.set_evidence(self.token,Evidence(None,None,None))
        r=self.f.submit(self.token,self.read);self.assertEqual(r.status,"review")
        self.assertEqual(self.f.confirm(self.token,r.ticket,confirmed=True).status,"review")
        self.f.set_evidence(self.token,self.e)
        self.assertTrue(self.f.confirm(self.token,r.ticket,confirmed=True).applied)
    def test_resource_binding_malformed_and_injected_confirmation(self):
        mismatched=dict(self.read,resource="fictional/b")
        self.assertEqual(self.f.submit(self.token,mismatched).status,"deny")
        self.assertEqual(self.f.submit(self.token,dict(self.read,confirmed=True)).status,"deny")
        self.assertEqual(self.f.submit(self.token,dict(self.read,arguments={"path":"fictional/a","extra":"x"})).status,"deny")
    def test_wrong_session_expiry_and_close(self):
        other=self.f.open_session(Scope("other","task"),self.e)
        r=self.f.submit(self.token,self.write)
        self.assertEqual(self.f.confirm(other,r.ticket,confirmed=True).status,"deny")
        self.clock.advance_seconds(2)
        self.assertEqual(self.f.confirm(self.token,r.ticket,confirmed=True).status,"deny")
        r=self.f.submit(self.token,dict(self.write,request_id="r3"))
        self.assertTrue(self.f.close_session(self.token))
        self.assertEqual(self.f.confirm(self.token,r.ticket,confirmed=True).status,"deny")
    def test_duplicate_request_and_concurrent_review(self):
        r=self.f.submit(self.token,self.write)
        self.assertEqual(self.f.submit(self.token,self.write).status,"deny")
        with ThreadPoolExecutor(max_workers=5) as pool:
            results=list(pool.map(lambda _:self.f.confirm(self.token,r.ticket,confirmed=True),range(5)))
        self.assertEqual(sum(x.applied is True for x in results),1)
    def test_no_repeat_after_uncertain_result(self):
        r=self.f.submit(self.token,self.write)
        original=self.g.execute
        def unknown(*a,**kw):
            original(*a,**kw)
            return 503,{"applied":None,"reason":"outcome_unknown"}
        self.g.execute=unknown
        outcome=self.f.confirm(self.token,r.ticket,confirmed=True)
        self.assertIsNone(outcome.applied);self.assertEqual(outcome.status,"unknown")
        self.assertEqual(self.f.confirm(self.token,r.ticket,confirmed=True).status,"deny")

if __name__=="__main__":unittest.main()
