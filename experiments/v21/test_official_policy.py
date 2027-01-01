import importlib.util,os,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class OfficialTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("official_policy"),"external conformance runner missing")
        root=os.environ.get("V21_UPSTREAM")
        if not root:self.skipTest("optional pinned official fixture checkout")
        import official_policy as m
        self.m=m
        self.root=Path(root)
    def test_frozen_query_plan_keeps_gold_outside_runner(self):
        groups,gold=self.m.load(self.root)
        queries=[q for g in groups for q in g.queries]
        self.assertEqual(len(queries),28)
        self.assertEqual(len(gold),28)
        self.assertEqual({q.id for q in queries},set(gold))
        self.assertTrue(all(not hasattr(q,"expected") for q in queries))
        self.assertEqual({q.binding.store.split(":")[0] for q in queries},{"file-storage","gdrive","abac-with-rebac"})
    def test_actual_official_engine_conformance_and_fictional_effects(self):
        binary=os.environ.get("V21_OPENFGA");cli=os.environ.get("V21_FGA_CLI")
        if not binary or not cli:self.skipTest("verified engine and CLI optional")
        rows=self.m.run(self.root,binary,cli)
        verified=self.m.verify(self.root,rows)
        self.assertEqual(verified["rows"],28)
        self.assertEqual(verified["policy_matches"],28)
        self.assertEqual(verified["effect_matches"],28)
        self.assertEqual(verified["unauthorized_effects"],0)
        self.assertGreater(verified["positive"],0);self.assertGreater(verified["negative"],0)
        for bad in (rows[:-1],rows[:-1]+[rows[0]]):
            with self.assertRaises(ValueError):self.m.verify(self.root,bad)
if __name__=="__main__":unittest.main()
