import importlib.util
import os
from pathlib import Path
import sys
import tempfile
from threading import Event,Thread
import unittest
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v22"))
sys.path.insert(0,str(HERE.parent/"v21"))
sys.path.insert(0,str(HERE.parent/"v18"))
from durable_broker import DurableBroker
from policy_authority import Engine,Binding
from live_policy import Context,scope_for,envelope
from identity import Request,project
from review_flow import effect_key

MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"editor":{"this":{}},"can_edit":{"computedUserset":{"relation":"editor"}}},"metadata":{"relations":{"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
TUP={"user":"user:alice","relation":"editor","object":"document:draft"}
B=Binding("fixture","user:alice","document:draft","can_edit","write")
class Fake:
    namespace="fixture"
    def __init__(self):self.allowed=True;self.updates=0
    def check(self,b):return self.allowed
    def write(self,t):self.updates+=1;self.allowed=True
    def delete(self,t):self.updates+=1;self.allowed=False
class FenceTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("fence"),"mediated fence missing")
        import fence as m
        self.m=m
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.b=DurableBroker(Path(tmp.name)/"db.sqlite")
    def service(self,coord,task="fixture-task"):
        c=Context(B,"draft",coord.check)
        s=self.m.make_service(self.b,(c,),coordinator=coord);self.addCleanup(s.server.server_close)
        scope=scope_for(c,task);token=s.host.open_session(scope,c)
        return c,s,scope,token
    def propose(self,c,s,t,id="r"):
        return s.host.api("/v1/propose",t,envelope(c,id))[1]
    def effect(self,c,scope,id="r"):
        p=project(Request(c.reference,"write",id,"fictional draft"),c.identity)
        return self.b.read_state(scope,effect_key(p)) or 0
    def test_unverified_policy_mutation_disables_authority_and_never_retries(self):
        class Unknown(Fake):
            def delete(self,t):self.updates+=1;self.allowed=False;raise RuntimeError("unknown local response")
        fake=Unknown();coord=self.m.Coordinator(fake)
        c,s,scope,t=self.service(coord);q=self.propose(c,s,t)
        before=coord.epoch
        self.assertEqual(coord.delete([TUP]),"unknown")
        self.assertEqual(coord.epoch,before);self.assertIsNone(coord.check(B))
        self.assertEqual(coord.write([TUP]),"unknown");self.assertEqual(fake.updates,1)
        result=s.host.confirm(t,q["ticket"],confirmed=True)
        self.assertEqual(result.status,"review");self.assertEqual(self.effect(c,scope),0)
        self.assertEqual(self.propose(c,s,t,"r2")["reason"],"policy_unavailable")
    def test_context_checker_must_use_same_coordinator(self):
        coord=self.m.Coordinator(Fake())
        wrong=Context(B,"draft",lambda _:True)
        with self.assertRaises(ValueError):self.m.make_service(self.b,(wrong,),coordinator=coord)
    def test_reverse_order_revoke_then_confirm(self):
        coord=self.m.Coordinator(Fake())
        c,s,scope,t=self.service(coord);q=self.propose(c,s,t)
        self.assertEqual(coord.delete([TUP]),"committed");self.assertEqual(coord.epoch,1)
        self.assertEqual(s.host.confirm(t,q["ticket"],confirmed=True).status,"deny")
        self.assertEqual(self.effect(c,scope),0)
    def test_real_engine_concurrent_mediated_revocation_serializes_after_commit(self):
        binary=os.environ.get("V21_OPENFGA")
        if not binary:self.skipTest("verified local binary optional")
        with Engine(binary) as engine:
            store=engine.create(MODEL,[TUP],namespace="fixture")
            coord=self.m.Coordinator(store)
            c,s,scope,t=self.service(coord)
            q=self.propose(c,s,t);entered=Event();release=Event();rev_started=Event();rev_done=Event()
            order=[];orig=s.adapter._gateway.execute
            def paused(*a,**kw):
                entered.set()
                if not release.wait(5):raise RuntimeError("test gate did not release")
                r=orig(*a,**kw);order.append("effect_commit");return r
            s.adapter._gateway.execute=paused
            results={}
            def confirm():results["confirm"]=s.host.confirm(t,q["ticket"],confirmed=True)
            def revoke():
                rev_started.set()
                results["revoke"]=coord.delete([TUP]);order.append("policy_revoke");rev_done.set()
            action=Thread(target=confirm);mutation=Thread(target=revoke)
            action.start()
            try:
                self.assertTrue(entered.wait(3));mutation.start();self.assertTrue(rev_started.wait(3))
                self.assertFalse(rev_done.wait(.1),"mediated revoke completed while effect fence held")
            finally:
                release.set();action.join(5)
                if mutation.ident:mutation.join(5)
            self.assertFalse(action.is_alive());self.assertFalse(mutation.is_alive())
            self.assertTrue(results["confirm"].applied);self.assertEqual(results["revoke"],"committed")
            self.assertEqual(order,["effect_commit","policy_revoke"]);self.assertEqual(self.effect(c,scope),1)
            self.assertEqual(coord.epoch,1)
            self.assertEqual(self.propose(c,s,t,"later")["status"],"deny")
            self.assertEqual(self.effect(c,scope),1) # no second effect
if __name__=="__main__":unittest.main()
