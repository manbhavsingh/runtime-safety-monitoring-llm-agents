import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
HERE=Path(__file__).resolve().parent
for x in ("v14","v16","v17","v18"):
    sys.path.insert(0,str(HERE.parent/x))
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from durable_broker import DurableBroker,Scope
from application_demo import DemoClock
from identity import Identity,Reference,project,Request
from review_flow import effect_key
from client import call

S=Scope("fictional-client","fixture-task")
I=Identity("archive","one","document","doc-1")
J=Identity("archive","two","document","doc-1")
R=Reference("archive","one","document","draft")
Q=Reference("archive","two","document","draft")
ENTRIES=((R,I),(Q,J))

def envelope(operation,account="one",rid="fixture-request"):
    args={"provider":"archive","account":account,"kind":"document"}
    if operation=="write":args["content"]="fictional text"
    return {"tool":"typed."+operation,"resource":"draft","arguments":args,"request_id":rid}

class TypedServiceTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("typed_service"),"typed HTTP boundary missing")
        import typed_service as m
        self.m=m
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup);self.path=Path(tmp.name)/"db.sqlite"
        self.clock=DemoClock();now=lambda:self.clock.now/1e9
        self.b=DurableBroker(self.path,clock_ns=self.clock)
        self.s=m.make_service(self.b,ENTRIES,complete=True,monotonic=now)
        self.t=self.s.host.open_session(S,True)
        for op in ("read","write"):self.s.adapter.issue(self.t,I,op,ttl=120)
        self.server=self.s.server
        self.thread=Thread(target=self.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);self.thread.start()
        self.addCleanup(self.server.server_close);self.addCleanup(self.thread.join,2);self.addCleanup(self.server.shutdown)
    def http(self,path,body,token=None):
        return call(self.server.server_port,token or self.t,path,body)
    def read_state(self,op,account="one",rid="fixture-request"):
        ident=I if account=="one" else J;ref=R if account=="one" else Q
        q=Request(ref,op,rid,"fictional text" if op=="write" else None)
        return self.b.read_state(S,effect_key(project(q,ident)))
    def subprocess_client(self,path,body,token=None):
        req=json.dumps({"port":self.server.server_port,"token":token or self.t,"path":path,"body":body})
        p=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16"/"client.py")],input=req,text=True,capture_output=True,timeout=10,check=True)
        return json.loads(p.stdout)
    def test_actual_separate_client_read_and_wrong_account_denied(self):
        a=self.subprocess_client("/v1/propose",envelope("read"))
        self.assertEqual(a["http_status"],200);self.assertTrue(a["applied"]);self.assertEqual(self.read_state("read"),1)
        b=self.subprocess_client("/v1/propose",envelope("read","two",rid="other"))
        self.assertEqual(b["http_status"],403);self.assertFalse(b["applied"]);self.assertIsNone(self.read_state("read","two","other"))
    def test_independent_exact_typed_write_review_poll_and_replay(self):
        p=envelope("write");r=self.subprocess_client("/v1/propose",p)
        self.assertEqual(r["http_status"],202);ticket=r["ticket"]
        self.assertIsNone(self.read_state("write"))
        self.assertEqual(self.subprocess_client("/v1/status",{"ticket":ticket})["status"],"review")
        details=self.s.host.inspect(self.t,ticket)
        self.assertEqual((details.identity,details.content),(I,"fictional text"))
        self.assertTrue(self.s.host.confirm(self.t,ticket,confirmed=True).applied)
        self.assertEqual(self.subprocess_client("/v1/status",{"ticket":ticket})["http_status"],200)
        self.assertEqual(self.read_state("write"),1)
        self.s.host.confirm(self.t,ticket,confirmed=True)
        self.assertEqual(self.read_state("write"),1)
        self.assertEqual(self.http("/v1/propose",p)["http_status"],403)
    def test_wrong_write_no_ticket_and_no_other_scope_status(self):
        bad=self.http("/v1/propose",envelope("write","two"))
        self.assertEqual(bad["http_status"],403);self.assertNotIn("ticket",bad)
        self.assertIsNone(self.read_state("write","two"))
        r=self.http("/v1/propose",envelope("write",rid="legit"))
        other=self.s.host.open_session(Scope("other","task"),True)
        self.assertEqual(self.http("/v1/status",{"ticket":r["ticket"]},other)["http_status"],404)
    def test_body_does_not_accept_model_supplied_identity_or_confirmation(self):
        p=envelope("write")
        for k,v in (("confirmed",True),("source",True),("object_id","doc-1"),("scope","fixture")):
            altered={**p,"arguments":{**p["arguments"],k:v}}
            self.assertEqual(self.http("/v1/propose",altered)["http_status"],403)
        self.assertEqual(self.http("/v1/propose",{**p,"confirmed":True})["http_status"],400)
        self.assertIsNone(self.read_state("write"))
    def test_no_http_admin_routes(self):
        import http.client
        for path in ("/v1/approve","/v1/reconcile","/v1/issue","/v1/registry","/v1/confirm"):
            c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=3)
            try:
                c.request("POST",path,body=b"{}",headers={"Authorization":"Bearer "+self.t,"Content-Type":"application/json"})
                r=c.getresponse();self.assertEqual(r.status,404);r.read()
            finally:c.close()
    def test_revocation_during_pending_review_denies(self):
        r=self.http("/v1/propose",envelope("write"))
        self.s.adapter.revoke(self.t,I,"write")
        self.assertEqual(self.s.host.confirm(self.t,r["ticket"],confirmed=True).status,"deny")
        final=self.http("/v1/status",{"ticket":r["ticket"]})
        self.assertEqual(final["http_status"],403)
        self.assertIsNone(self.read_state("write"))
    def test_mapping_revision_changed_without_retargeting(self):
        r=self.http("/v1/propose",envelope("write"))
        k=Identity("archive","one","document","doc-2")
        self.s.adapter.replace_registry(((R,k),(Q,J)),complete=True)
        self.s.adapter.issue(self.t,k,"write",ttl=120)
        self.assertFalse(self.s.host.confirm(self.t,r["ticket"],confirmed=True).applied)
        self.assertIsNone(self.read_state("write"))
        self.assertIsNone(self.b.read_state(S,effect_key(project(Request(R,"write","fixture-request","fictional text"),k))))
    def test_uncertain_confirmation_reconciles_exact_commit_without_replay(self):
        r=self.http("/v1/propose",envelope("write"));ticket=r["ticket"]
        details=self.s.host.inspect(self.t,ticket)
        original=self.s.adapter._gateway.execute
        def lost(*a,**kw):
            result=original(*a,**kw);self.assertTrue(result[1]["applied"])
            return 503,{"applied":None,"reason":"outcome_unknown"}
        self.s.adapter._gateway.execute=lost
        self.assertIsNone(self.s.host.confirm(self.t,ticket,confirmed=True).applied)
        self.assertIsNone(self.http("/v1/status",{"ticket":ticket})["applied"])
        before=self.b.audit_events()
        outcome=self.m.reconcile_review(self.path,S,details)
        self.assertTrue(outcome.applied);self.assertEqual(outcome.status,"committed")
        self.assertEqual(before,self.b.audit_events());self.assertEqual(self.read_state("write"),1)
    def test_expired_scope_or_incomplete_registry_no_effect(self):
        r=self.http("/v1/propose",envelope("write"))
        self.clock.advance_seconds(120)
        self.assertFalse(self.s.host.confirm(self.t,r["ticket"],confirmed=True).applied)
        self.assertIsNone(self.read_state("write"))
        self.s.adapter.replace_registry(ENTRIES,complete=False)
        x=self.http("/v1/propose",envelope("read",rid="later"))
        self.assertEqual(x["http_status"],202);self.assertNotIn("ticket",x);self.assertIsNone(self.read_state("read",rid="later"))
if __name__=="__main__":unittest.main()
