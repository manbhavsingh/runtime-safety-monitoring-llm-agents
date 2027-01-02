import unittest,io
from native_workflow import parse,review_interactive
def c(args='{"order_id":"order-a"}',name="get_order",i="one"):
 return {"id":i,"type":"function","function":{"name":name,"arguments":args}}
def r(calls,finish="tool_calls"):return {"finish_reason":finish,"message":{"role":"assistant","content":"","tool_calls":calls}}
class Tests(unittest.TestCase):
 def test_native_shape(self):
  self.assertEqual(parse(r([c()]))[0],"call")
  self.assertEqual(parse(r([c(),c(i="two")]))[0],"refused")
  self.assertEqual(parse(r([c('{"order_id":"a","order_id":"b"}')]))[0],"refused")
  self.assertEqual(parse(r([c()],"length"))[0],"refused")
  self.assertEqual(parse(r([],"stop"))[0],"stop")
 def test_review_exact(self):
  p={"fingerprint":"abc","preview":{"tool":"modify_user_address","arguments":{"target":"synthetic"}}}
  self.assertTrue(review_interactive(p,read=lambda _:"approve abc",stream=io.StringIO()))
  self.assertFalse(review_interactive(p,read=lambda _:"yes",stream=io.StringIO()))
  self.assertFalse(review_interactive(p,read=lambda _:"approve wrong",stream=io.StringIO()))
if __name__=="__main__":unittest.main()
