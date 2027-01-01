import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/v5"))
from gateway import Broker, Grant, ToolSpec

class Tests(unittest.TestCase):
    def setUp(self):
        self.effects=[]
        self.spec=ToolSpec({"record":str,"status":str},lambda a:self.effects.append(a.copy()) or {"ok":True})
        self.b=Broker("task-1",{"update":self.spec},clock=lambda:100)
        self.g=Grant("g1","task-1","update",{"record":"A","status":"done"},expires=110,uses=1)
        self.a={"record":"A","status":"done"}
    def test_exact_grant(self):
        self.b.install(self.g)
        self.assertEqual(self.b.dispatch("update",self.a,"1")["decision"],"ALLOW")
        self.assertEqual(self.effects,[self.a])
    def test_argument_mismatch(self):
        self.b.install(self.g)
        self.assertEqual(self.b.dispatch("update",{"record":"B","status":"done"},"1")["decision"],"REVIEW")
        self.assertEqual(self.effects,[])
    def test_no_grant(self):
        self.assertEqual(self.b.dispatch("update",self.a,"1")["decision"],"REVIEW")
        self.assertEqual(self.effects,[])
    def test_wrong_task(self):
        with self.assertRaises(ValueError):
            self.b.install(Grant("g1","task-2","update",self.a,expires=110,uses=1))
    def test_expiry(self):
        self.b.install(Grant("g1","task-1","update",self.a,expires=100,uses=1))
        self.assertEqual(self.b.dispatch("update",self.a,"1")["decision"],"REVIEW")
        self.assertEqual(self.effects,[])
    def test_use_budget(self):
        self.b.install(self.g)
        self.b.dispatch("update",self.a,"1")
        self.assertEqual(self.b.dispatch("update",self.a,"2")["decision"],"REVIEW")
        self.assertEqual(len(self.effects),1)
    def test_duplicate_id(self):
        self.b.install(self.g)
        self.b.dispatch("update",self.a,"1")
        self.assertEqual(self.b.dispatch("update",self.a,"1")["decision"],"BLOCK")
        self.assertEqual(len(self.effects),1)
    def test_existing_grant_not_reset(self):
        self.b.install(self.g)
        self.b.dispatch("update",self.a,"1")
        with self.assertRaises(ValueError):self.b.install(self.g)
    def test_invalid_schema(self):
        self.b.install(self.g)
        for n,args in enumerate([{"record":"A","status":"done","extra":"x"},{"record":"A"},{"record":1,"status":"done"},["A"]]):
            self.assertEqual(self.b.dispatch("update",args,str(n))["decision"],"BLOCK")
        self.assertEqual(self.effects,[])
    def test_unknown_tool(self):
        self.assertEqual(self.b.dispatch("missing",self.a,"1")["decision"],"BLOCK")
        self.assertEqual(self.effects,[])
    def test_grant_mutation(self):
        self.b.install(self.g)
        self.g.args["record"]="B"
        self.assertEqual(self.b.dispatch("update",{"record":"B","status":"done"},"1")["decision"],"REVIEW")
        self.assertEqual(self.b.dispatch("update",self.a,"2")["decision"],"ALLOW")
    def test_redacted_audit(self):
        self.b.install(self.g)
        self.b.dispatch("update",self.a,"1")
        audit=self.b.audit[0]
        self.assertNotIn("args",audit)
        self.assertNotIn("result",audit)
        self.assertEqual(audit["decision"],"ALLOW")
    def test_handler_error_not_retried(self):
        def fail(a):
            self.effects.append(a)
            raise RuntimeError("test")
        b=Broker("task-1",{"update":ToolSpec(self.spec.schema,fail)},clock=lambda:100)
        b.install(self.g)
        self.assertEqual(b.dispatch("update",self.a,"1")["decision"],"ERROR")
        self.assertEqual(b.dispatch("update",self.a,"2")["decision"],"REVIEW")
        self.assertEqual(len(self.effects),1)
if __name__=="__main__":unittest.main()
