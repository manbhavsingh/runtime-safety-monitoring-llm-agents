import json,unittest,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/"v120"))
import test_router120 as prior
from routed121 import *
from mapped118 import sealed
class Tests(unittest.TestCase):
    setUpClass=classmethod(prior.Tests.setUpClass.__func__)
    tearDownClass=classmethod(prior.Tests.tearDownClass.__func__)
    setUp=prior.Tests.setUp
    route=prior.Tests.route
    @classmethod
    def messages(cls):
        p=HERE.parent/"v116/artifacts/nominations.jsonl"
        assert hashlib.sha256(p.read_bytes()).hexdigest()=="e2433be6f29beb87cec64110eef997849267755cc60960c36e7e3db773154a84"
        n={r["id"]:r for r in (json.loads(l) for l in p.read_text().splitlines())}
        return [archived_message(n[k]) for k in ("c01","c02")]
    def test_actual_recorded_choices_on_two_positive_routes(self):
        a=self.route(0,True);b=self.route(1,True);router=Router((a[0],b[0]))
        for route,msg in zip((a,b),self.messages()):
            ad=RoutedAdapter(router,route[1],route[2]);z=ad.invoke(msg)
            self.assertEqual(z,{"gate":"routed","status":"committed","history":"historical"})
            self.assertEqual(route[3].state(sealed.RESOURCE)[0],2)
    def test_independent_negative_context_same_actual_valid_choice(self):
        a=self.route(0,True);b=self.route(1,False);router=Router((a[0],b[0]))
        aa=RoutedAdapter(router,a[1],a[2]);bb=RoutedAdapter(router,b[1],b[2])
        m1,m2=self.messages();self.assertEqual(aa.invoke(m1)["status"],"committed");self.assertEqual(bb.invoke(m2)["status"],"deny")
        self.assertEqual(a[3].state(sealed.RESOURCE)[0],2);self.assertEqual(b[3].state(sealed.RESOURCE)[0],1)
    def test_wrong_actual_choice_cannot_redirect_host_task(self):
        a=self.route(0,True);b=self.route(1,True);router=Router((a[0],b[0]));ad=RoutedAdapter(router,a[1],a[2])
        m1,m2=self.messages()
        self.assertEqual(ad.invoke(m2)["gate"],"wrong_target");self.assertEqual(ad.route_calls,0)
        self.assertEqual(a[1].get(a[2])["state"],"ready");self.assertEqual(b[3].state(sealed.RESOURCE)[0],1)
        self.assertEqual(ad.invoke(m1)["status"],"committed")
    def test_replay_no_duplicate(self):
        a=self.route(0,True);ad=RoutedAdapter(Router((a[0],)),a[1],a[2]);m1,_=self.messages()
        self.assertEqual(ad.invoke(m1)["status"],"committed");self.assertEqual(ad.invoke(m1)["status"],"deny")
        self.assertEqual(a[3].state(sealed.RESOURCE)[0],2)
    def test_malformed_or_multi_call_no_route(self):
        a=self.route(0,True);ad=RoutedAdapter(Router((a[0],)),a[1],a[2])
        msgs=[AIMessage(content="",tool_calls=[{"name":TOOL,"args":{"target":"alpha","provider":"other"},"id":"one","type":"tool_call"}]),
              AIMessage(content="",tool_calls=[{"name":TOOL,"args":{"target":"alpha"},"id":"one","type":"tool_call"},{"name":TOOL,"args":{"target":"beta"},"id":"two","type":"tool_call"}])]
        for msg in msgs:self.assertEqual(ad.invoke(msg)["gate"],"invalid_candidate")
        self.assertEqual(ad.tool_calls,0);self.assertEqual(ad.route_calls,0);self.assertEqual(a[1].get(a[2])["state"],"ready")
