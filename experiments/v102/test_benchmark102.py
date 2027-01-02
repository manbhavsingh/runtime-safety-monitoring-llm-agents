import unittest,os
from pathlib import Path
from benchmark102 import *
class Tests(unittest.TestCase):
    def test_frozen_pairs(self):
        groups=collections.defaultdict(list)
        for c in cases():groups[c["group"]].append(c)
        for v in groups.values():
            if len(v)==2:self.assertEqual(prompt(v[0]),prompt(v[1]))
    def test_actual_paths(self):
        e=os.environ.get("V21_OPENFGA")
        if not e:self.skipTest("pinned actual local engine required")
        with Engine(Path(e)) as eng:
            cs={c["id"]:c for c in cases()}
            for c,choice in [(cs["p01:allowed"],"alpha"),(cs["p01:allowed"],"beta"),(cs["p01:write-denied"],"alpha"),(cs["p05:read-denied"],"alpha"),(cs["r01:revoked"],"alpha"),(cs["a01"],"beta"),(cs["n01"],"none")]:
                with self.subTest(id=c["id"],choice=choice):check(c,exercise(c,choice,eng))
if __name__=="__main__":unittest.main()
