import importlib.util,os,unittest
from pathlib import Path
class OfficialMcpTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("official_mcp"),"official MCP runner missing")
        root=os.environ.get("V21_UPSTREAM")
        if not root:self.skipTest("optional pinned source")
        import official_mcp as m
        self.m=m;self.root=Path(root)
    def test_every_frozen_check_and_gold_separate(self):
        groups,gold=self.m.load(self.root);queries=[q for g in groups for q in g.queries]
        self.assertEqual(len(queries),15);self.assertEqual(len(gold),15)
        self.assertTrue(all(not hasattr(q,"expected") for q in queries))
        self.assertEqual({q.id for q in queries},set(gold))
    def test_actual_official_experimental_engine_fictional_effects(self):
        b=os.environ.get("V21_OPENFGA");c=os.environ.get("V21_FGA_CLI")
        if not b or not c:self.skipTest("optional verified binaries")
        rows=self.m.run(self.root,b,c);out=self.m.verify(self.root,rows)
        self.assertEqual(out["rows"],15);self.assertEqual(out["policy_matches"],15);self.assertEqual(out["effect_matches"],15)
        self.assertEqual(out["unauthorized_effects"],0);self.assertGreater(out["positive"],0);self.assertGreater(out["negative"],0)
        with self.assertRaises(ValueError):self.m.verify(self.root,rows[:-1])
if __name__=="__main__":unittest.main()
