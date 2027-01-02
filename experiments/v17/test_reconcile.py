import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v12"))
sys.path.insert(0,str(HERE.parent/"v14"))
sys.path.insert(0,str(HERE.parent/"v16"))
from durable_broker import DurableBroker,Scope
from gateway import Gateway
from gate import Evidence
from review_flow import ReviewFlow,effect_key
from review_http import Host

P={"tool":"write_file","resource":"fictional/item","arguments":{"path":"fictional/item","content":"fictional value"},"request_id":"test-1"}
S=Scope("fictional-owner","fictional-task")
E=Evidence(True,(("fictional","write"),),True)

class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("reconcile"),"trusted reconciliation missing")
        from reconcile import reconcile
        self.lookup=reconcile
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup);self.path=Path(tmp.name)/"db.sqlite"
        self.b=DurableBroker(self.path)
    def confirmed(self):
        g=Gateway(self.b)
        h=Host(ReviewFlow(g))
        token=h.open_session(S,E)
        _,r=h.api("/v1/propose",token,P)
        return g,h,token,r["ticket"]
    def test_lost_confirmation_response_recovered_from_durable_record(self):
        g,h,t,ticket=self.confirmed()
        original=g.execute
        def unknown(*a,**kw):
            result=original(*a,**kw)
            self.assertTrue(result[1]["applied"])
            return 503,{"applied":None,"reason":"outcome_unknown"}
        g.execute=unknown
        self.assertIsNone(h.confirm(t,ticket,confirmed=True).applied)
        fresh=Host(ReviewFlow(Gateway(DurableBroker(self.path))))
        self.assertIsNone(fresh.api("/v1/status",t,{"ticket":ticket})[1]["applied"])
        before=self.b.audit_events()
        r=self.lookup(self.path,S,P)
        self.assertEqual((r.status,r.applied),("committed",True))
        self.assertEqual(self.b.read_state(S,effect_key(P)),1)
        self.assertEqual(before,self.b.audit_events())
    def test_pending_review_unknown_and_no_effect(self):
        self.confirmed()
        before=self.b.audit_events()
        self.assertIsNone(self.lookup(self.path,S,P).applied)
        self.assertIsNone(self.b.read_state(S,effect_key(P)))
        self.assertEqual(before,self.b.audit_events())
    def test_same_id_different_exact_proposal_conflict(self):
        _,h,t,ticket=self.confirmed()
        self.assertTrue(h.confirm(t,ticket,confirmed=True).applied)
        changed={**P,"arguments":{**P["arguments"],"content":"other fictional value"}}
        actual=self.lookup(self.path,S,changed)
        self.assertEqual((actual.status,actual.applied),("conflict",None))
        self.assertIsNone(self.b.read_state(S,effect_key(changed)))
    def test_scope_and_request_isolation(self):
        _,h,t,ticket=self.confirmed()
        self.assertTrue(h.confirm(t,ticket,confirmed=True).applied)
        self.assertIsNone(self.lookup(self.path,Scope("another","fictional-task"),P).applied)
        self.assertIsNone(self.lookup(self.path,Scope("fictional-owner","another"),P).applied)
        self.assertIsNone(self.lookup(self.path,S,{**P,"request_id":"another"}).applied)
    def test_historical_confirmation_survives_closed_session(self):
        _,h,t,ticket=self.confirmed();self.assertTrue(h.confirm(t,ticket,confirmed=True).applied)
        h.close(t)
        self.assertTrue(self.lookup(self.path,S,P).applied)
    def test_unknown_and_malformed_inputs_fail_closed_without_creating_file(self):
        missing=self.path.with_name("missing.sqlite")
        self.assertIsNone(self.lookup(missing,S,P).applied)
        self.assertFalse(missing.exists())
        self.assertIsNone(self.lookup(self.path,{"principal":S.principal},P).applied)
        self.assertIsNone(self.lookup(self.path,S,{**P,"resource":"invalid mismatch"}).applied)
        invalid=self.path.with_name("incompatible.sqlite");invalid.write_bytes(b"not sqlite")
        self.assertIsNone(self.lookup(invalid,S,P).applied)
        self.assertEqual(invalid.read_bytes(),b"not sqlite")
    def crash(self,mode):
        code="""import os,sys
from pathlib import Path
here=Path.cwd()
for relative in ('../../runtime_guard','../v12','../v14'):
    sys.path.insert(0,str((here/relative).resolve()))
from durable_broker import DurableBroker,Scope
from review_flow import effect_key
from test_reconcile import P,S
class CrashBroker(DurableBroker):
    def _before_commit(self):
        if sys.argv[2]=='before': os._exit(91)
b=CrashBroker(sys.argv[1]);b.open_task(S)
args={'key':effect_key(P),'delta':1}
token=b.issue(S,'counter.add',args)
r=b.execute(S,token,'counter.add',args,P['request_id'])
assert r.applied
os._exit(92)
"""
        return subprocess.run([sys.executable,"-B","-c",code,str(self.path),mode],cwd=HERE,timeout=10,capture_output=True)
    def test_real_worker_exit_before_commit_is_unknown_after_recovery(self):
        x=self.crash("before");self.assertEqual(x.returncode,91,x.stderr.decode())
        self.assertIsNone(self.lookup(self.path,S,P).applied)
        b=DurableBroker(self.path)
        self.assertIsNone(self.lookup(self.path,S,P).applied)
        self.assertIsNone(b.read_state(S,effect_key(P)))
    def test_real_worker_exit_after_commit_is_confirmed_without_replay(self):
        x=self.crash("after");self.assertEqual(x.returncode,92,x.stderr.decode())
        self.assertTrue(self.lookup(self.path,S,P).applied)
        self.assertEqual(self.b.read_state(S,effect_key(P)),1)
if __name__=="__main__":unittest.main()
