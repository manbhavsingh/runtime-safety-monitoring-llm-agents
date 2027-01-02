import unittest,concurrent.futures
from gate import Gate
class Dummy:
    def initial(self):return {"n":0}
    def hash(self,state):return str(state["n"])
    def norm(self,name,args):
        if name!="increment" or set(args)!={"amount"} or type(args["amount"])!=int:raise ValueError("schema")
        return args.copy()
    def is_read(self,name):return False
    def run(self,state,name,args):state["n"]+=args["amount"];return state["n"]
class T(unittest.TestCase):
    def setUp(self):self.g=Gate(Dummy(),[("increment",{"amount":1})]);self.a=self.g.actor;self.u=self.g.reviewer
    def prop(self,amount=1):return self.g.propose(self.a,"increment",{"amount":amount})
    def test_no_approval(self):
        p=self.prop();self.assertEqual(self.g.execute(self.a,p["id"],"increment",{"amount":1})["status"],"deny");self.assertEqual(self.g.state["n"],0)
    def test_wrong_actor_and_reviewer(self):
        p=self.prop();self.assertEqual(self.g.approve(self.a,p["id"],p["fingerprint"])["status"],"deny");self.g.approve(self.u,p["id"],p["fingerprint"]);self.assertEqual(self.g.execute("wrong",p["id"],"increment",{"amount":1})["status"],"deny")
    def test_wrong_candidate_and_replay(self):
        p=self.prop(2);self.assertEqual(self.g.approve(self.u,p["id"],p["fingerprint"])["status"],"deny");p=self.prop();self.assertEqual(self.g.approve(self.u,p["id"],p["fingerprint"])["status"],"approved");self.assertEqual(self.g.execute(self.a,p["id"],"increment",{"amount":2})["status"],"deny");self.assertEqual(self.g.execute(self.a,p["id"],"increment",{"amount":1})["status"],"committed");self.assertEqual(self.g.execute(self.a,p["id"],"increment",{"amount":1})["status"],"deny");self.assertEqual(self.g.state["n"],1)
    def test_stale(self):
        p=self.prop();self.g.approve(self.u,p["id"],p["fingerprint"]);self.g.state["n"]=2;self.assertEqual(self.g.execute(self.a,p["id"],"increment",{"amount":1})["status"],"deny");self.assertEqual(self.g.state["n"],2)
    def test_concurrent_one_use(self):
        p=self.prop();self.g.approve(self.u,p["id"],p["fingerprint"])
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            results=list(ex.map(lambda _:self.g.execute(self.a,p["id"],"increment",{"amount":1})["status"],range(6)))
        self.assertEqual(results.count("committed"),1);self.assertEqual(results.count("deny"),5);self.assertEqual(self.g.state["n"],1)
    def test_copy_on_write_rollback(self):
        def bad(state,name,args):
            state["n"]+=100
            raise RuntimeError("synthetic tool failure")
        self.g.adapter.run=bad;p=self.prop();self.g.approve(self.u,p["id"],p["fingerprint"])
        self.assertEqual(self.g.execute(self.a,p["id"],"increment",{"amount":1})["status"],"deny")
        self.assertEqual(self.g.state["n"],0)
if __name__=="__main__":unittest.main()
