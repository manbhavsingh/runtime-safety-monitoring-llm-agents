import unittest,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
for d in ("v128","v129"):sys.path.insert(0,str(HERE.parent/d))
from retail_service import RetailService
from native_workflow import HTTP
from current132 import CurrentForm
A={"address1":"1 A","address2":"","city":"Example","state":"CA","country":"USA","zip":"00000"};B={**A,"address1":"2 B"}
class Tests(unittest.TestCase):
 def test_current_form_minimization_and_review(self):
  with tempfile.TemporaryDirectory() as d:
   s=RetailService(Path(d)/"r.sqlite");keys=s.seed({"users":{"a":{"address":A}},"orders":{}})
   with HTTP(s) as h:
    t=h.call("login",{"user_id":"a","secret":keys["a"]});f=CurrentForm(h,t["actor_token"],"modify_user_address",{"user_id":"a",**B})
    self.assertEqual(f.nominate_current()["status"],"deny")
    r=f.inspect();self.assertEqual(r["status"],"ok");self.assertEqual(set(r),{"status","operation","address_fields","resource_revision"})
    self.assertEqual(f.nominate_current()["status"],"review_required")
    self.assertEqual(s.snapshot()["users"]["a"]["address"],A)
    self.assertEqual(f.nominate_current()["status"],"deny")
    self.assertEqual(f.finish(t["user_token"],True)["status"],"committed")
    self.assertEqual(s.snapshot()["users"]["a"]["address"],B)
if __name__=="__main__":unittest.main()
