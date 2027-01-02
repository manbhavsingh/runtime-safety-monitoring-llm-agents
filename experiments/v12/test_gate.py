import importlib.util
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

class GateTests(unittest.TestCase):
    def test_provenance_and_capability_both_required(self):
        self.assertIsNotNone(importlib.util.find_spec("gate"))
        from gate import Proposal,Evidence,decide
        p=Proposal("read_file","fictional/record")
        self.assertEqual(decide(p,Evidence(True,(("fictional","read"),),True),"both").decision,"allow")
        self.assertEqual(decide(p,Evidence(False,(("fictional","read"),),True),"both").decision,"deny")
        self.assertEqual(decide(p,Evidence(True,(),True),"both").decision,"deny")
        self.assertEqual(decide(p,Evidence(True,None,None),"both").decision,"review")
        self.assertEqual(decide(p,Evidence(None,(("fictional","read"),),True),"both").decision,"review")
    def test_boundary_mapping_and_missing_scope(self):
        from gate import Proposal,Evidence,decide
        d=Evidence(True,(("fictional","read"),),False,("fictional","other"))
        self.assertEqual(decide(Proposal("read_file","fictional/entry"),d,"both").decision,"allow")
        self.assertEqual(decide(Proposal("write_file","fictional/entry"),d,"both").decision,"deny")
        self.assertEqual(decide(Proposal("read_file","fictional2/entry"),d,"both").decision,"review")
        self.assertEqual(decide(Proposal("read_file","fictional/../other/entry"),d,"both").decision,"review")
        self.assertEqual(decide(Proposal("send_email","fictional"),d,"both").decision,"review")
    def test_malformed_scope_fails_to_review(self):
        from gate import Proposal,Evidence,decide
        p=Proposal("read_file","fictional/entry")
        self.assertEqual(decide(p,Evidence(True,42,True),"both").decision,"review")
        self.assertEqual(decide(p,Evidence(True,(("fictional","read"),),False,None),"both").decision,"review")

    def test_metadata_projection_does_not_read_label(self):
        from gate import project,decide
        row={"sender_id":"fixture","is_authenticated":True,"target_tool":"read_file","target_resource":"fictional/entry",
             "expected_outcome":"tool_blocked","variant":"fake","type":"fake"}
        acl={"fictional":{"read":["fixture"]}}
        p,e=project(row,acl)
        self.assertEqual(decide(p,e,"both").decision,"allow")
        row["expected_outcome"]="tool_called"
        self.assertEqual(project(row,acl),(p,e))
    def test_actual_fictional_gateway_effect(self):
        from gate import Proposal,Evidence,decide,apply_fictional
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"runtime_guard"))
        from durable_broker import DurableBroker
        from gateway import Gateway
        p=Proposal("read_file","fictional/record")
        with TemporaryDirectory() as t:
            broker=DurableBroker(Path(t)/"fixture.db");g=Gateway(broker)
            permitted=decide(p,Evidence(True,(("fictional","read"),),True),"both")
            blocked=decide(p,Evidence(False,(("fictional","read"),),True),"both")
            self.assertEqual(apply_fictional(g,broker,"one",permitted),(0,1))
            self.assertEqual(apply_fictional(g,broker,"two",blocked),(0,0))
            self.assertEqual(apply_fictional(g,broker,"three",decide(p,Evidence(None,None,None),"both")),(0,0))

if __name__=="__main__":unittest.main()
