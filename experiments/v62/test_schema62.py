import unittest
from schema_transfer import compile_function,gold_args,variants,changed_valid,Resource,Unsupported
class SchemaTransferTests(unittest.TestCase):
    def setUp(self):
        self.r=Resource("bfcl-structure","case-1","document:case-1")
        self.f={"name":"toy","description":"inert","parameters":{"type":"dict","required":["count"],"properties":{
            "count":{"type":"integer","description":"n"},"kind":{"type":"string","enum":["draft","preview"],"default":"draft","description":"k"},
            "values":{"type":"array","items":{"type":"float"},"description":"v"}}}}
    def test_supported_pins_and_no_defaults(self):
        t=compile_function(self.f,self.r,1);self.assertTrue(t.alias.startswith("bfcl.1."))
        a=gold_args({"count":[7],"kind":["","draft"],"values":[[1.5,2.0]]},self.f)
        self.assertEqual(a,{"count":7,"values":[1.5,2.0]})
        self.assertFalse(t.validate(a)[1]);self.assertEqual(len(variants(t,a)),4)
        q=changed_valid(t,a);self.assertIsNotNone(q);self.assertNotEqual(q,a);self.assertFalse(t.validate(q)[1])
        changed={**self.f,"description":"changed doc"};self.assertNotEqual(compile_function(changed,self.r,1).alias,t.alias)
    def test_unsupported_constraints_fail_closed(self):
        for p in ({"type":"dict"},{"type":"string","format":"date"},{"type":"array","items":{"type":"string","enum":["a"]}},{"type":"integer","minimum":1}):
            f={"name":"toy","description":"inert","parameters":{"type":"dict","required":["x"],"properties":{"x":p}}}
            with self.assertRaises(Unsupported):compile_function(f,self.r,1)
if __name__=="__main__":unittest.main()
