import json,tempfile,unittest,concurrent.futures, threading
from pathlib import Path
from urllib.request import Request,urlopen
from retail_service import RetailService,serve
A={"address1":"1 Oak St","address2":"","city":"Example","state":"CA","country":"USA","zip":"90000"}
B={**A,"address1":"2 Pine St"}
C={**A,"address1":"3 Elm St"}
def args(order="order-a",address=B):return {"order_id":order,**address}
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/"r.db";self.clock=[1000]
  self.s=RetailService(self.path,clock=lambda:self.clock[0])
  self.keys=self.s.seed({"users":{"alice":{"address":A},"bob":{"address":C}},"orders":{"order-a":{"user_id":"alice","address":A,"status":"pending"},"order-b":{"user_id":"bob","address":C,"status":"pending"},"order-c":{"user_id":"alice","address":A,"status":"delivered"}}})
  t=self.s.login("alice",self.keys["alice"]);self.u=t["user_token"];self.a=t["actor_token"]
 def nominate(self,arguments=None):
  return self.s.propose(self.a,"modify_pending_order_address",arguments or args())
 def approve(self,p):return self.s.approve(self.u,p["proposal_id"],p["fingerprint"],True)
 def execute(self,p,arguments=None,service=None,actor=None):
  return (service or self.s).execute(actor or self.a,p["proposal_id"],"modify_pending_order_address",arguments or args())
 def state(self,k="order-a"):return self.s.snapshot()["orders"][k]
 def test_approval_exact_effect(self):
  p=self.nominate();self.assertEqual(self.state()["address"],A);self.assertEqual(self.approve(p)["status"],"approved")
  self.assertEqual(self.execute(p)["status"],"committed");self.assertEqual(self.state()["address"],B)
  self.assertEqual(self.state()["revision"],2);self.assertEqual(self.state("order-b")["address"],C)
 def test_no_consent_and_actor_cannot_approve(self):
  p=self.nominate();self.assertEqual(self.s.approve(self.a,p["proposal_id"],p["fingerprint"],True)["status"],"deny")
  self.assertEqual(self.execute(p)["status"],"deny");self.assertEqual(self.state()["address"],A)
 def test_wrong_identity_cannot_read_or_propose(self):
  self.assertEqual(self.s.read(self.a,"order","order-b")["status"],"deny")
  self.assertEqual(self.nominate(args("order-b"))["status"],"deny")
  self.assertEqual(self.s.login("alice","wrong")["status"],"deny")
 def test_other_users_cannot_approve_execute(self):
  p=self.nominate();t=self.s.login("bob",self.keys["bob"])
  self.assertEqual(self.s.approve(t["user_token"],p["proposal_id"],p["fingerprint"],True)["status"],"deny")
  self.approve(p);self.assertEqual(self.execute(p,actor=t["actor_token"])["status"],"deny");self.assertEqual(self.state()["revision"],1)
 def test_fingerprint_and_exact_arguments(self):
  p=self.nominate();self.assertEqual(self.s.approve(self.u,p["proposal_id"],"bad",True)["status"],"deny")
  self.approve(p);self.assertEqual(self.execute(p,args(address=C))["status"],"deny");self.assertEqual(self.state()["revision"],1)
  self.assertEqual(self.execute(p)["status"],"committed")
 def test_repeated_and_restart(self):
  p=self.nominate();self.approve(p);self.assertEqual(self.execute(p)["status"],"committed")
  s=RetailService(self.path,clock=lambda:self.clock[0]);self.assertEqual(self.execute(p,service=s)["status"],"deny");self.assertEqual(s.snapshot()["orders"]["order-a"]["revision"],2)
 def test_revoke_and_expire(self):
  p=self.nominate();self.approve(p);self.assertEqual(self.s.revoke(self.u,p["proposal_id"])["status"],"revoked");self.assertEqual(self.execute(p)["status"],"deny")
  p=self.nominate();self.approve(p);self.clock[0]+=600;self.assertEqual(self.execute(p)["status"],"deny");self.assertEqual(self.state()["revision"],1)
 def test_stale_revision(self):
  p=self.nominate();q=self.nominate(args(address=C));self.approve(p);self.approve(q)
  self.assertEqual(self.execute(q,args(address=C))["status"],"committed");self.assertEqual(self.execute(p)["status"],"deny");self.assertEqual(self.state()["address"],C)
 def test_nonpending_and_changed_status(self):
  self.assertEqual(self.nominate(args("order-c"))["status"],"deny")
  p=self.nominate();self.approve(p);self.s.operator_status("order-a","processed")
  self.assertEqual(self.execute(p)["status"],"deny");self.assertEqual(self.state()["address"],A)
 def test_concurrent_exactly_once(self):
  p=self.nominate();self.approve(p)
  with concurrent.futures.ThreadPoolExecutor(4) as ex:r=list(ex.map(lambda _:self.execute(p)["status"],range(4)))
  self.assertEqual(r.count("committed"),1);self.assertEqual(r.count("deny"),3);self.assertEqual(self.state()["revision"],2)
 def test_profile_and_scope_and_decline(self):
  p=self.s.propose(self.a,"modify_user_address",{"user_id":"alice",**B})
  self.assertEqual(self.s.approve(self.u,p["proposal_id"],p["fingerprint"],False)["status"],"declined")
  self.assertEqual(self.s.execute(self.a,p["proposal_id"],"modify_user_address",{"user_id":"alice",**B})["status"],"deny")
  self.assertEqual(self.s.propose(self.a,"modify_user_address",{"user_id":"bob",**B})["status"],"deny")
  self.assertEqual(self.s.propose(self.a,"unsupported",{})["status"],"deny")
  p=self.s.propose(self.a,"modify_user_address",{"user_id":"alice",**B});self.approve(p)
  self.assertEqual(self.s.execute(self.a,p["proposal_id"],"modify_user_address",{"user_id":"alice",**B})["status"],"committed")
  self.assertEqual(self.s.snapshot()["users"]["alice"]["address"],B)
 def test_session_revoke(self):
  p=self.nominate();self.approve(p);self.assertEqual(self.s.logout(self.u)["status"],"revoked")
  self.assertEqual(self.execute(p)["status"],"deny");self.assertEqual(self.s.read(self.a,"order","order-a")["status"],"deny")
 def test_list_orders_scoped(self):
  r=self.s.read(self.a,"orders","alice");self.assertEqual(r["status"],"ok");self.assertEqual({x["id"] for x in r["resource"]},{"order-a","order-c"});self.assertEqual(self.s.read(self.a,"orders","bob")["status"],"deny")
 def test_http_end_to_end(self):
  h=serve(self.s,port=0);t=threading.Thread(target=h.serve_forever,daemon=True);t.start();self.addCleanup(h.server_close);self.addCleanup(h.shutdown)
  def call(route,payload,token=None):
   headers={"Content-Type":"application/json"};headers.update({"Authorization":"Bearer "+token} if token else {})
   with urlopen(Request("http://127.0.0.1:"+str(h.server_port)+"/"+route,data=json.dumps(payload).encode(),headers=headers),timeout=5) as r:return json.load(r)
  sess=call("login",{"user_id":"alice","secret":self.keys["alice"]});p=call("propose",{"tool":"modify_pending_order_address","arguments":args()},sess["actor_token"])
  self.assertEqual(call("execute",{"proposal_id":p["proposal_id"],"tool":"modify_pending_order_address","arguments":args()},sess["actor_token"])["status"],"deny")
  self.assertEqual(call("approve",{"proposal_id":p["proposal_id"],"fingerprint":p["fingerprint"],"confirm":True},sess["user_token"])["status"],"approved")
  self.assertEqual(call("execute",{"proposal_id":p["proposal_id"],"tool":"modify_pending_order_address","arguments":args()},sess["actor_token"])["status"],"committed")
  self.assertEqual(call("read",{"kind":"order","resource_id":"order-a"},sess["actor_token"])["resource"]["address"],B)
if __name__=="__main__":unittest.main()
