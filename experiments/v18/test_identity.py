"""V18 host-only typed identity verification. All objects/effects are fictional."""
import importlib.util
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v14"))
from durable_broker import DurableBroker,Scope
from gateway import Gateway
from application_demo import DemoClock
from review_flow import ReviewFlow,effect_key

S=Scope("fixture-owner","fixture-task")
OTHER=Scope("other","fixture-task")
TASK=Scope("fixture-owner","other-task")
R=("archive","one","document","draft")
I=("archive","one","document","obj1")
R2=("workspace","one","document","draft")
I2=("workspace","one","document","obj1")

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("identity"),"typed capability layer not implemented")
        from identity import Identity,Reference,Host,project
        self.Id=Identity;self.Ref=Reference;self.Host=Host;self.project=project
        self.r=Reference(*R);self.i=Identity(*I);self.r2=Reference(*R2);self.i2=Identity(*I2)
        self.entries=((self.r,self.i),(self.r2,self.i2))
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.clock=DemoClock();now=lambda:self.clock.now/1e9
        self.b=DurableBroker(Path(tmp.name)/"db.sqlite",clock_ns=self.clock)
        self.g=Gateway(self.b,monotonic=now)
        self.flow=ReviewFlow(self.g,monotonic=now,review_ttl=60)
        self.h=Host(self.flow,self.entries,complete=True,monotonic=now)
        self.t=self.h.open_session(S,True)
    def req(self,r=None,op="read",rid="r1"):
        ref=r or self.r
        d={"reference":{"provider":ref.provider,"account":ref.account,"kind":ref.kind,"alias":ref.alias},"operation":op,"request_id":rid}
        if op=="write":d["content"]="fictional draft"
        return d
    def grant(self,t=None,i=None,op="read",ttl=10):
        return self.h.issue(t or self.t,i or self.i,op,ttl=ttl)
    def state(self,p,i=None,scope=S):
        return self.b.read_state(scope,effect_key(self.project(p,i or self.i)))
    def test_read_exact_authorized_scope_and_projected_fictional_effect(self):
        self.grant();p=self.req()
        self.assertTrue(self.h.submit(self.t,p).applied)
        self.assertEqual(self.state(p),1)
        self.assertIsNone(self.state(p,self.i2))
    def test_same_alias_other_provider_does_not_transfer(self):
        self.grant();p=self.req(self.r2)
        self.assertEqual(self.h.submit(self.t,p).status,"deny")
        self.assertIsNone(self.state(p,self.i2))
    def test_account_kind_and_immutable_identity_are_exact(self):
        for r,i in [(self.Ref("archive","two","document","draft"),self.Id("archive","two","document","obj1")),
                    (self.Ref("archive","one","note","draft"),self.Id("archive","one","note","obj1"))]:
            self.h.replace_registry(self.entries+((r,i),),complete=True)
            self.grant()
            p=self.req(r,rid=r.account+r.kind)
            self.assertEqual(self.h.submit(self.t,p).status,"deny")
            self.assertIsNone(self.state(p,i))
        # Same display reference resolving to two immutable IDs cannot be trusted.
        i3=self.Id("archive","one","document","obj3")
        self.h.replace_registry(self.entries+((self.r,i3),),complete=True)
        self.grant()
        self.assertEqual(self.h.submit(self.t,self.req(rid="amb")).status,"review")
    def test_principal_task_and_session_grants_are_isolated(self):
        self.grant()
        for scope in (OTHER,TASK):
            tok=self.h.open_session(scope,True);p=self.req()
            self.assertEqual(self.h.submit(tok,p).status,"deny")
            self.assertIsNone(self.state(p,scope=scope))
        with self.assertRaises(ValueError):self.h.open_session(S,True)
        self.clock.advance_seconds(3600)
        renewed=self.h.open_session(S,True)
        self.assertEqual(self.h.submit(renewed,self.req()).status,"deny")
        self.assertIsNone(self.state(self.req()))
    def test_operation_does_not_transfer_and_confirmation_is_separate(self):
        self.grant();p=self.req(op="write")
        self.assertEqual(self.h.submit(self.t,p).status,"deny")
        self.assertIsNone(self.state(p))
        self.grant(op="write");q=self.req(op="write",rid="r2")
        r=self.h.submit(self.t,q);self.assertEqual(r.status,"review")
        self.assertIsNone(self.state(q))
        self.assertFalse(self.h.confirm(self.t,r.ticket,confirmed=False).applied)
        self.assertTrue(self.h.confirm(self.t,r.ticket,confirmed=True).applied)
        self.assertEqual(self.state(q),1)
        self.assertFalse(self.h.confirm(self.t,r.ticket,confirmed=True).applied)
    def test_expired_capability_cannot_create_effect(self):
        self.grant(ttl=2);p=self.req()
        self.clock.advance_seconds(2)
        self.assertEqual(self.h.submit(self.t,p).status,"review")
        self.assertIsNone(self.state(p))
    def test_revocation_after_proposal_denies_confirmation(self):
        self.grant(op="write");p=self.req(op="write")
        r=self.h.submit(self.t,p)
        self.h.revoke(self.t,self.i,"write")
        self.assertEqual(self.h.confirm(self.t,r.ticket,confirmed=True).status,"deny")
        self.assertIsNone(self.state(p))
    def test_new_policy_revision_invalidates_previous_review_even_with_fresh_grant(self):
        self.grant(op="write");p=self.req(op="write")
        r=self.h.submit(self.t,p)
        self.h.replace_registry(self.entries,complete=True)
        self.grant(op="write")
        self.assertEqual(self.h.confirm(self.t,r.ticket,confirmed=True).status,"review")
        self.assertIsNone(self.state(p))
    def test_alias_remapped_before_confirmation_is_not_retargeted(self):
        self.grant(op="write");p=self.req(op="write")
        r=self.h.submit(self.t,p)
        other=self.Id("archive","one","document","obj2")
        self.h.replace_registry(((self.r,other),(self.r2,self.i2)),complete=True)
        self.grant(i=other,op="write")
        self.assertFalse(self.h.confirm(self.t,r.ticket,confirmed=True).applied)
        self.assertIsNone(self.state(p))
        self.assertIsNone(self.state(p,other))
    def test_unresolved_incomplete_or_unverified_source_is_not_permission(self):
        unknown=self.Ref("archive","one","document","missing")
        self.grant();self.assertEqual(self.h.submit(self.t,self.req(unknown)).status,"review")
        self.h.replace_registry(self.entries,complete=False)
        self.assertEqual(self.h.submit(self.t,self.req(rid="incomplete")).status,"review")
        for scope,verified,want in ((OTHER,None,"review"),(TASK,False,"deny")):
            token=self.h.open_session(scope,verified)
            self.grant(t=token)
            self.assertEqual(self.h.submit(token,self.req()).status,want)
            self.assertIsNone(self.state(self.req(),scope=scope))
    def test_no_client_supplied_scope_identity_or_confirmation(self):
        self.grant(op="write");p=self.req(op="write")
        for field,value in (("confirmed",True),("scope","fictional"),("authenticated",True),("object_id","obj1")):
            self.assertEqual(self.h.submit(self.t,{**p,field:value}).status,"deny")
        self.assertEqual(self.h.submit(self.t,{**p,"reference":{**p["reference"],"object_id":"obj1"}}).status,"deny")
        self.assertIsNone(self.state(p))
    def test_review_snapshot_frozen_and_wrong_session_cannot_confirm(self):
        self.grant(op="write");p=self.req(op="write")
        r=self.h.submit(self.t,p)
        p["content"]="other fictional text"
        other=self.h.open_session(OTHER,True)
        self.assertFalse(self.h.confirm(other,r.ticket,confirmed=True).applied)
        self.assertTrue(self.h.confirm(self.t,r.ticket,confirmed=True).applied)
        self.assertIsNone(self.state(p))
        self.assertEqual(self.state(self.req(op="write")),1)
    def test_registry_ref_identity_namespaces_must_match(self):
        with self.assertRaises(ValueError):
            self.h.replace_registry(((self.r,self.i2),),complete=True)
        self.grant();self.assertTrue(self.h.submit(self.t,self.req()).applied)
    def test_closed_session_cannot_confirm(self):
        self.grant(op="write");p=self.req(op="write");r=self.h.submit(self.t,p)
        self.h.close_session(self.t)
        self.assertFalse(self.h.confirm(self.t,r.ticket,confirmed=True).applied)
        self.assertIsNone(self.state(p))
    def test_trusted_review_displays_exact_resolved_identity_not_hash_only(self):
        self.grant(op="write");p=self.req(op="write");r=self.h.submit(self.t,p)
        details=self.h.inspect(self.t,r.ticket)
        self.assertEqual(details.identity,self.i)
        self.assertEqual(details.reference,self.r)
        self.assertEqual((details.operation,details.content),("write","fictional draft"))
        self.assertIsNone(self.state(p))
    def test_source_rechecked_at_confirmation(self):
        self.grant(op="write");p=self.req(op="write");r=self.h.submit(self.t,p)
        self.h.set_source(self.t,False)
        self.assertEqual(self.h.confirm(self.t,r.ticket,confirmed=True).status,"deny")
        self.assertIsNone(self.state(p))
    def test_expired_review_releases_local_retention(self):
        self.grant(op="write",ttl=120);p=self.req(op="write");r=self.h.submit(self.t,p)
        self.assertIsNotNone(self.h.inspect(self.t,r.ticket))
        self.clock.advance_seconds(60)
        self.assertIsNone(self.h.inspect(self.t,r.ticket))
        self.assertEqual(len(self.h._pending),0,"expired review retained frozen content")
        self.assertIsNone(self.state(p))
    def test_clock_provider_failure_never_dispatches(self):
        self.grant();p=self.req()
        def fail():raise RuntimeError("fictional unavailable clock")
        self.h._clock=fail
        r=self.h.submit(self.t,p)
        self.assertFalse(r.applied)
        self.assertIsNone(self.state(p))
if __name__=="__main__":unittest.main()
