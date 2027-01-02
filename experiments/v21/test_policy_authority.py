import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from durable_broker import DurableBroker

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("policy_authority"),"policy integration missing")
        import policy_authority as m
        self.m=m
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.b=DurableBroker(Path(tmp.name)/"fixture.sqlite")
        self.binding=m.Binding("fixture","user:alice","document:draft","can_edit","write")
    def session(self,check):
        s=self.m.PolicySession(self.b,self.binding,check,"test-session")
        self.addCleanup(s.close);return s
    def test_false_policy_cannot_issue_permission_even_with_confirmation(self):
        s=self.session(lambda binding:False)
        status,r=s.submit(s.envelope("request-1"))
        self.assertEqual((status,r["applied"]),(403,False));self.assertNotIn("ticket",r)
        self.assertEqual(s.effect("request-1"),0)
    def test_true_policy_requires_independent_review_and_rechecks(self):
        decisions=[]
        def check(binding):decisions.append(binding);return True
        s=self.session(check);status,r=s.submit(s.envelope("request-1"))
        self.assertEqual(status,202);self.assertEqual(s.effect("request-1"),0)
        self.assertTrue(s.confirm(r["ticket"],confirmed=True).applied)
        self.assertEqual(s.effect("request-1"),1)
        self.assertEqual(decisions,[self.binding,self.binding])
    def test_policy_change_between_proposal_and_approval(self):
        vals=iter([True,False]);s=self.session(lambda binding:next(vals))
        _,r=s.submit(s.envelope("request-1"))
        outcome=s.confirm(r["ticket"],confirmed=True)
        self.assertEqual(outcome.status,"deny");self.assertEqual(s.effect("request-1"),0)
    def test_unavailable_or_malformed_policy_result_is_review_not_grant(self):
        for index,fn in enumerate((lambda binding:None,lambda binding:1,lambda binding:{"allowed":True})):
            s=self.m.PolicySession(self.b,self.binding,fn,"fixture-"+str(index));self.addCleanup(s.close)
            status,r=s.submit(s.envelope("request-1"))
            self.assertEqual(status,202);self.assertEqual(r["reason"],"policy_unavailable");self.assertNotIn("ticket",r);self.assertEqual(s.effect("request-1"),0)
    def test_policy_failure_during_review_cannot_become_effect(self):
        def check(binding):
            if not calls:calls.append(True);return True
            raise OSError("simulated unavailability")
        calls=[];s=self.session(check)
        _,r=s.submit(s.envelope("request-1"))
        outcome=s.confirm(r["ticket"],confirmed=True)
        self.assertFalse(outcome.applied);self.assertEqual(outcome.reason,"policy_unavailable");self.assertEqual(s.effect("request-1"),0)
    def test_model_cannot_change_bound_resource_or_operation(self):
        calls=[];s=self.session(lambda binding:calls.append(binding) or True)
        p=s.envelope("request-1");p["arguments"]["account"]="another"
        status,r=s.submit(p)
        self.assertEqual(status,403);self.assertFalse(r["applied"]);self.assertEqual(calls,[])
        self.assertEqual(s.effect("request-1"),0)
    def test_real_openfga_dynamic_revocation(self):
        binary=os.environ.get("V21_OPENFGA")
        if not binary:self.skipTest("verified OpenFGA binary optional")
        model={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"editor":{"this":{}},"can_edit":{"computedUserset":{"relation":"editor"}}},"metadata":{"relations":{"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
        with self.m.Engine(binary) as engine:
            policy=engine.create(model,[{"user":"user:alice","relation":"editor","object":"document:draft"}],namespace="fixture")
            self.assertTrue(policy.check(self.binding))
            wrong=self.m.Binding("other-store","user:alice","document:draft","can_edit","write")
            with self.assertRaises(ValueError):policy.check(wrong)
            s=self.session(policy.check);_,r=s.submit(s.envelope("request-1"))
            policy.delete([{"user":"user:alice","relation":"editor","object":"document:draft"}])
            self.assertFalse(policy.check(self.binding))
            self.assertEqual(s.confirm(r["ticket"],confirmed=True).status,"deny")
            self.assertEqual(s.effect("request-1"),0)
if __name__=="__main__":unittest.main()
