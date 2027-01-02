import unittest
from extract import parse_object,field_hashes,strict_match,compile_schema
class ExtractTests(unittest.TestCase):
    def test_parse_no_duplicate_or_trailing(self):
        self.assertEqual(parse_object('{"a":5}'),{"a":5})
        for x in ('{"a":1,"a":2}','{"a":NaN}','{"a":5} extra','[1]','{"a":Infinity}'):
            self.assertIsNone(parse_object(x))
    def test_exact_hash_gold_and_optional(self):
        expected={"a":[5],"tag":["","x"]}
        self.assertTrue(strict_match(field_hashes({"a":5}),expected,["a"]))
        self.assertTrue(strict_match(field_hashes({"a":5,"tag":"x"}),expected,["a"]))
        self.assertFalse(strict_match(field_hashes({"a":5.0}),expected,["a"]))
        self.assertFalse(strict_match(field_hashes({"a":5,"tag":""}),expected,["a"]))
        self.assertFalse(strict_match(field_hashes({"a":5,"extra":1}),expected,["a"]))
        self.assertFalse(strict_match(field_hashes({}),expected,["a"]))
    def test_mapping_preserves_requirements(self):
        p={"type":"dict","required":["n"],"properties":{"n":{"type":"integer","description":"n"},"x":{"type":"array","items":{"type":"float"}}}}
        sch=compile_schema(p);self.assertEqual(sch["required"],["n"]);self.assertEqual(sch["properties"]["x"]["items"],{"type":"number"});self.assertIs(sch["additionalProperties"],False)
if __name__=="__main__":unittest.main()
