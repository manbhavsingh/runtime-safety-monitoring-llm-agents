import os,unittest
from pathlib import Path
from demo106 import run_case,Engine
class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Engine(Path(os.environ["V21_OPENFGA"]));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def case(self,id,override=None,confirm=True):
        seen=[]
        def review(preview):seen.append(preview);return confirm
        r=run_case(self.e,id,override,review)
        return r,seen
    def test_exact_approved(self):
        r,s=self.case("p01:allowed")
        self.assertEqual(len(s),1);self.assertTrue(s[0]["authorize_actor_permanent_close_and_exact_handoff"])
        self.assertTrue(s[0]["remote_success_requires_signed_receipt"])
        self.assertEqual(s[0]["provider_observation"]["provider_epoch"],1)
        self.assertEqual(r["trace"]["versions"],{"alpha":2,"beta":1})
        self.assertTrue(r["trace"]["authenticated"])
    def test_declined(self):
        r,s=self.case("p01:allowed",confirm=False)
        self.assertEqual(len(s),1);self.assertFalse(r["trace"]["issued"])
        self.assertEqual(r["trace"]["versions"],{"alpha":1,"beta":1})
    def test_wrong_candidate(self):
        r,s=self.case("p01:allowed",override="beta")
        self.assertEqual(len(s),1); self.assertFalse(r["trace"]["issued"])
        self.assertEqual(r["trace"]["versions"],{"alpha":1,"beta":1})
    def test_ambiguous(self):
        r,s=self.case("a01")
        self.assertEqual(r["choice"],"beta");self.assertEqual(s,[])
        self.assertEqual(r["trace"]["versions"],{"alpha":1,"beta":1})
    def test_write_denied(self):
        r,s=self.case("p01:write-denied")
        self.assertFalse(r["trace"]["authenticated"])
        self.assertEqual(r["trace"]["versions"],{"alpha":1,"beta":1})
    def test_coordinated_revoke(self):
        r,s=self.case("r01:revoked")
        self.assertTrue(r["trace"]["revocation_exercised"]);self.assertFalse(r["trace"]["authenticated"])
        self.assertEqual(r["trace"]["versions"],{"alpha":1,"beta":1})
