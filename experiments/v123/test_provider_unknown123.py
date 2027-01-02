import os,unittest,sys
from pathlib import Path
from absence123 import *
import test_absence123 as original
from sources123 import load
from transfer105 import transform
from demo79 import VALUE
class Tests(unittest.TestCase):
    setUpClass=classmethod(original.Tests.setUpClass.__func__)
    tearDownClass=classmethod(original.Tests.tearDownClass.__func__)
    setup_bound=original.Tests.setup_bound
    pub=original.Tests.pub
    obs=original.Tests.obs
    prep=original.Tests.prep
    approve=original.Tests.approve
    version=original.Tests.version
    effect=original.Tests.effect
    def test_independent_provider_unknown_refuses_structurally_signed_declaration(self):
        self.g=load(Path(os.environ["V21_UPSTREAM"]))[9]
        self.conditional=self.e.create(transform(Path(os.environ["V21_FGA_CLI"]),self.g["model"]),self.g["tuples"],namespace=self.g["family"])
        self.setup_bound("user:alice","user:alice")
        self.assertEqual(self.pub(DECLARATION)["status"],"published");q,z=self.obs()
        self.assertIsNone(self.prep(q,z))
        r=z["receipt"];proof=z["epoch_proof"];t=self.base["ticket"]
        # Local diagnostic only: trusted test issuer constructs a structurally
        # valid wrapper despite actual unknown no-context Check.
        guard=native.signed(self.issuer,b"explicit-none-guard-v123",{"context_mode":MODE,"ticket_digest":native.digest(t),"base_guard":self.base["guard"],"context_request":q,"context_receipt":r,"epoch_proof":proof,"review_digest":native.digest(body(self.base,self.scope,q,r,proof)),"scope_digest":native.digest(self.scope)})
        self.assertEqual(self.effect({"ticket":t,"guard":guard})["status"],"unknown")
        self.assertEqual(self.prov.condition_checks,[None]);self.assertEqual(self.version(),1)
