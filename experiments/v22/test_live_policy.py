import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import unittest
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v16"))
sys.path.insert(0,str(HERE.parent/"v21"))
sys.path.insert(0,str(HERE.parent/"v18"))
from durable_broker import DurableBroker,Scope
from application_demo import DemoClock
from policy_authority import Binding,Engine
from identity import Request,project
from review_flow import effect_key
from client import call

class LivePolicyTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("live_policy"),"live integration missing")
        import live_policy as m
        self.m=m;self.clock=DemoClock()
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.b=DurableBroker(Path(tmp.name)/"fixture.sqlite",clock_ns=self.clock)
        self.calls=[]
        self.allow=True
    def check(self,binding):
        self.calls.append(binding);return self.allow
    def make(self,*,operation="write",checker=None,authenticated=True,limit=60,namespace="sample"):
        relation="can_edit" if operation=="write" else "can_view"
        self.context=self.m.Context(Binding(namespace,"user:alice","document:draft",relation,operation),"draft",checker or self.check,authenticated)
        self.s=self.m.make_service(self.b,(self.context,),monotonic=lambda:self.clock.now/1e9,requests_per_minute=limit)
        self.scope=self.m.scope_for(self.context,"fixture-task")
        self.token=self.s.host.open_session(self.scope,self.context)
        self.server=self.s.server
        thread=Thread(target=self.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        self.addCleanup(self.server.server_close);self.addCleanup(thread.join,2);self.addCleanup(self.server.shutdown)
    def client(self,path,body,token=None):
        packet=json.dumps({"port":self.server.server_port,"token":token or self.token,"path":path,"body":body})
        p=subprocess.run([sys.executable,"-B",str(HERE.parent/"v16"/"client.py")],input=packet,text=True,capture_output=True,timeout=10,check=True)
        return json.loads(p.stdout)
    def envelope(self,rid="request"):
        return self.m.envelope(self.context,rid)
    def effect(self,rid="request"):
        op=self.context.binding.operation
        p=project(Request(self.context.reference,op,rid,"fictional draft" if op=="write" else None),self.context.identity)
        return self.b.read_state(self.scope,effect_key(p)) or 0
    def test_separate_client_fresh_check_and_independent_confirmation(self):
        self.make()
        p=self.client("/v1/propose",self.envelope());self.assertEqual(p["http_status"],202)
        self.assertEqual(self.effect(),0);self.assertEqual(len(self.calls),1)
        self.assertEqual(self.s.host.inspect(self.token,p["ticket"]).identity,self.context.identity)
        self.assertTrue(self.s.host.confirm(self.token,p["ticket"],confirmed=True).applied)
        self.assertEqual(len(self.calls),2)
        self.assertEqual(self.client("/v1/status",{"ticket":p["ticket"]})["http_status"],200)
        self.assertEqual(self.effect(),1)
    def test_wrong_token_or_bound_resource_rejected_before_policy(self):
        self.make()
        p=self.envelope();p["resource"]="other"
        self.assertEqual(self.client("/v1/propose",p)["http_status"],403)
        self.assertEqual(self.client("/v1/propose",self.envelope(),token="A"*43)["http_status"],401)
        self.assertEqual(self.calls,[]);self.assertEqual(self.effect(),0)
    def test_rate_limit_precedes_check(self):
        self.make(operation="read",limit=2)
        for i in range(2):self.assertEqual(self.client("/v1/propose",self.envelope(str(i)))["http_status"],200)
        self.assertEqual(self.client("/v1/propose",self.envelope("third"))["http_status"],429)
        self.assertEqual(len(self.calls),2);self.assertEqual(self.effect("third"),2) # same read effect key, not a new third increment
    def test_unavailable_policy_does_not_become_grant(self):
        self.make();self.allow=None
        r=self.client("/v1/propose",self.envelope())
        self.assertEqual((r["http_status"],r["reason"]),(202,"policy_unavailable"))
        self.assertNotIn("ticket",r);self.assertEqual(self.effect(),0)
    def test_unknown_policy_during_review_remains_unapplied(self):
        self.make();r=self.client("/v1/propose",self.envelope());self.allow=None
        self.assertEqual(self.s.host.confirm(self.token,r["ticket"],confirmed=True).reason,"policy_unavailable")
        self.assertEqual(self.client("/v1/status",{"ticket":r["ticket"]})["http_status"],202)
        self.assertEqual(self.effect(),0)
    def test_trusted_source_unverified_denies_without_check(self):
        self.make(authenticated=False)
        r=self.client("/v1/propose",self.envelope())
        self.assertEqual(r["http_status"],403);self.assertEqual(self.calls,[]);self.assertEqual(self.effect(),0)
    def test_wrong_principal_and_direct_issuance_rejected(self):
        self.make()
        with self.assertRaises(ValueError):self.s.host.open_session(Scope("other","task"),self.context)
        with self.assertRaises(ValueError):self.s.adapter.issue(self.token,self.context.identity,"write",ttl=100)
        self.assertEqual(self.calls,[])
    def test_expired_context_discarded_and_new_scope_does_not_inherit(self):
        self.make(operation="read")
        self.assertEqual(self.client("/v1/propose",self.envelope())["http_status"],200)
        self.clock.advance_seconds(3600)
        fresh=self.s.host.open_session(self.m.scope_for(self.context,"fresh-task"),self.context)
        self.assertEqual(len(self.s.adapter._contexts),1)
        self.assertEqual(self.client("/v1/propose",self.envelope("old"))["http_status"],401)
        self.allow=False
        self.assertEqual(self.client("/v1/propose",self.envelope("fresh"),token=fresh)["http_status"],403)
    def test_two_bound_subjects_same_resource_do_not_share_authority(self):
        def checking(binding):
            self.calls.append(binding);return binding.user=="user:alice"
        c1=self.m.Context(Binding("same-store","user:alice","document:draft","can_view","read"),"draft",checking)
        c2=self.m.Context(Binding("same-store","user:bob","document:draft","can_view","read"),"draft",checking)
        self.s=self.m.make_service(self.b,(c1,c2),monotonic=lambda:self.clock.now/1e9)
        self.context=c1;self.scope=self.m.scope_for(c1,"task");self.token=self.s.host.open_session(self.scope,c1)
        other_scope=self.m.scope_for(c2,"task");other=self.s.host.open_session(other_scope,c2)
        self.server=self.s.server
        thread=Thread(target=self.server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        self.addCleanup(self.server.server_close);self.addCleanup(thread.join,2);self.addCleanup(self.server.shutdown)
        self.assertEqual(self.client("/v1/propose",self.m.envelope(c1,"a"))["http_status"],200)
        self.assertEqual(self.client("/v1/propose",self.m.envelope(c2,"b"),token=other)["http_status"],403)
        self.assertEqual(self.effect("a"),1)
        p=project(Request(c2.reference,"read","b",None),c2.identity)
        self.assertIsNone(self.b.read_state(other_scope,effect_key(p)))
        self.assertEqual([q.user for q in self.calls],["user:alice","user:bob"])
    def test_actual_engine_revoke_then_restore_fresh_session(self):
        binary=os.environ.get("V21_OPENFGA")
        if not binary:self.skipTest("optional official local binary")
        model={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"editor":{"this":{}},"can_edit":{"computedUserset":{"relation":"editor"}}},"metadata":{"relations":{"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
        tup={"user":"user:alice","relation":"editor","object":"document:draft"}
        with Engine(binary) as engine:
            store=engine.create(model,[tup],namespace="sample")
            self.make(checker=store.check)
            r=self.client("/v1/propose",self.envelope())
            self.assertEqual(r["http_status"],202);store.delete([tup])
            self.assertEqual(self.s.host.confirm(self.token,r["ticket"],confirmed=True).status,"deny")
            self.assertEqual(self.client("/v1/status",{"ticket":r["ticket"]})["http_status"],403)
            self.assertEqual(self.effect(),0)
            store.write([tup])
            new_scope=self.m.scope_for(self.context,"restored-task")
            new=self.s.host.open_session(new_scope,self.context)
            r2=self.client("/v1/propose",self.envelope("restored"),token=new)
            self.assertEqual(r2["http_status"],202)
            self.assertTrue(self.s.host.confirm(new,r2["ticket"],confirmed=True).applied)
            self.assertEqual(self.client("/v1/status",{"ticket":r2["ticket"]},token=new)["http_status"],200)
            p=project(Request(self.context.reference,"write","restored","fictional draft"),self.context.identity)
            self.assertEqual(self.b.read_state(new_scope,effect_key(p)),1)
if __name__=="__main__":unittest.main()
