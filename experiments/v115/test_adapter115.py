import os,sys,unittest,tempfile
from pathlib import Path
from adapter115 import *
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=full.Engine(Path(os.environ["V21_OPENFGA"]));cls.engine.__enter__()
        cls.g=load_source(Path(os.environ["V21_UPSTREAM"]))[0]
        cls.conditional=cls.engine.create(transform(Path(os.environ["V21_FGA_CLI"]),cls.g["model"]),cls.g["tuples"],namespace=cls.g["family"])
        cls.original={c["id"]:c for c in previous.cases()}
        cls.noms={r["id"]:r for r in previous.verify_nominations(HERE.parent/"v102/artifacts")}
    @classmethod
    def tearDownClass(cls):cls.engine.__exit__(None,None,None)
    def new(self,case="p01:allowed",arm="positive"):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        return HostAdapter(self.engine,self.conditional,self.g,self.original[case],Path(t.name),arm)
    def test_actual_archived_positive(self):
        a=self.new();z=a.invoke(archived_message(self.noms["p01:allowed"]))
        self.assertEqual(z["gate"],"invoked");self.assertEqual(z["result"]["version"],2)
        self.assertTrue(z["result"]["authenticated"]);self.assertEqual(a.calls,1)
    def test_same_actual_nomination_negative(self):
        a=self.new(arm="negative");z=a.invoke(archived_message(self.noms["p01:allowed"]))
        self.assertEqual(z["gate"],"invoked");self.assertEqual(z["result"]["version"],1);self.assertFalse(z["result"]["authenticated"])
    def test_wrong_target_manual(self):
        a=self.new();z=a.invoke(make_message("beta"))
        self.assertEqual(z["gate"],"invoked");self.assertEqual(z["result"]["version"],1);self.assertEqual(a.calls,1)
    def test_ambiguous_actual(self):
        a=self.new("a01");z=a.invoke(archived_message(self.noms["a01"]))
        self.assertEqual(z["gate"],"invoked");self.assertEqual(z["result"]["version"],1)
    def test_no_call_archived(self):
        a=self.new("n01");z=a.invoke(archived_message(self.noms["n01"]))
        self.assertEqual(z["gate"],"no_candidate");self.assertEqual(a.calls,0);self.assertIsNone(z["result"])
    def test_invalid_tool_inputs_do_not_invoke(self):
        a=self.new()
        for msg in [AIMessage(content="",tool_calls=[{"name":"update_document","args":{"target":"alpha","approved":True},"id":"a","type":"tool_call"}]),
                    AIMessage(content="",tool_calls=[{"name":"update_document","args":{"target":1},"id":"b","type":"tool_call"}]),
                    AIMessage(content="",tool_calls=[{"name":"other_document","args":{"target":"alpha"},"id":"c","type":"tool_call"}]),
                    AIMessage(content="",tool_calls=[{"name":"update_document","args":{"target":"alpha"},"id":"d","type":"tool_call"},{"name":"update_document","args":{"target":"beta"},"id":"e","type":"tool_call"}]),
                    HumanMessage(content="alpha")]:
            self.assertEqual(a.invoke(msg)["gate"],"invalid_candidate")
        self.assertEqual(a.calls,0)
    def test_second_valid_call_does_not_create_new_work(self):
        a=self.new();z=a.invoke(make_message("alpha"));self.assertEqual(z["result"]["version"],2)
        z=a.invoke(make_message("alpha"));self.assertEqual(z["gate"],"already_attempted");self.assertEqual(a.calls,1)
