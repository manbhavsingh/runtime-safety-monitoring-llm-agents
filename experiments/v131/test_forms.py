import unittest,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/"v128"));sys.path.insert(0,str(HERE.parent/"v129"))
from retail_service import RetailService
from native_workflow import HTTP
from form131 import Form
A={"address1":"1 A","address2":"","city":"Example","state":"CA","country":"USA","zip":"00000"};B={**A,"address1":"2 B"}
class Tests(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  self.s=RetailService(Path(tmp.name)/"s.db");k=self.s.seed({"users":{"a":{"address":A}},"orders":{}})
  self.h=HTTP(self.s);self.h.__enter__();self.addCleanup(self.h.__exit__,None,None,None)
  t=self.h.call("login",{"user_id":"a","secret":k["a"]});self.a=t["actor_token"];self.u=t["user_token"]
  self.f=Form(self.h,self.a,"modify_user_address",{"user_id":"a",**B})
 def test_read_before_nomination(self):
  self.assertEqual(self.f.nominate(self.f.id)["status"],"deny")
  read=self.f.inspect();self.assertEqual(read["status"],"ok")
  self.assertEqual(self.f.nominate("wrong")["status"],"deny")
  p=self.f.nominate(read["form_id"]);self.assertEqual(p["status"],"review_required");self.assertEqual(self.s.snapshot()["users"]["a"]["address"],A)
  self.assertEqual(self.f.nominate(read["form_id"])["status"],"deny")
  self.assertEqual(self.f.finish(self.u,True)["status"],"committed")
  self.assertEqual(self.s.snapshot()["users"]["a"]["address"],B)
 def test_decline_is_no_effect(self):
  read=self.f.inspect();self.f.nominate(read["form_id"]);self.assertEqual(self.f.finish(self.u,False)["status"],"deny")
  self.assertEqual(self.s.snapshot()["users"]["a"]["revision"],1)
if __name__=="__main__":unittest.main()
