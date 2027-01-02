import os,signal,unittest,socket,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
for v in ("v110","v108"):sys.path.insert(0,str(HERE.parent/v))
import test_conjunctive108 as base
import test_durable110 as dur
from durable110 import Journal,full,native,x
from transfer105 import load,transform
class Tests(unittest.TestCase):
    pub=base.Tests.pub
    obs=base.Tests.obs
    prep=base.Tests.prep
    approve=base.Tests.approve
    version=base.Tests.version
    effect=base.Tests.effect
    store110=dur.Tests.store110
    seal=dur.Tests.seal
    restart=dur.Tests.restart
    def setUp(self):
        self.e=full.Engine(Path(os.environ["V21_OPENFGA"]));self.e.__enter__();self.addCleanup(self.e.__exit__,None,None,None)
        self.cond_e=full.Engine(Path(os.environ["V21_OPENFGA"]));self.cond_e.__enter__();self.addCleanup(self.cond_e.__exit__,None,None,None)
        self.g=load(Path(os.environ["V21_UPSTREAM"]))[0]
        self.conditional=self.cond_e.create(transform(Path(os.environ["V21_FGA_CLI"]),self.g["model"]),self.g["tuples"],namespace=self.g["family"])
        base.Tests.setUp(self)
    def test_independent_conditional_engine_down_before_review(self):
        j=self.store110(True);self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs()
        self.cond_e.__exit__(None,None,None)
        self.assertIsNone(self.prep(q,r));self.assertIsNone(j.get(self.plan))
        self.assertEqual(j.dispatch(self.plan,self.port,base.VALUE)["status"],"deny")
        self.assertEqual(self.version(),1)
    def test_actual_transient_condition_timeout_after_persist(self):
        j=self.store110(True);self.seal(j);proc=self.cond_e.proc
        proc.send_signal(signal.SIGSTOP)
        try:self.assertEqual(j.dispatch(self.plan,self.port,base.VALUE)["status"],"unknown")
        finally:proc.send_signal(signal.SIGCONT)
        self.assertEqual(self.prov.condition_checks,[None]);self.assertEqual(self.version(),1)
        self.assertTrue(x.sealed.check_policy(self.conditional,self.scope,self.pos))
        fresh=self.restart();self.assertEqual(fresh.reconcile(self.plan,self.port)["status"],"unknown")
        self.assertEqual(fresh.dispatch(self.plan,self.port,base.VALUE)["status"],"deny")
        self.assertEqual(self.version(),1)
    def test_native_engine_down_after_persist(self):
        j=self.store110(True);self.seal(j);self.e.__exit__(None,None,None)
        self.assertEqual(j.dispatch(self.plan,self.port,base.VALUE)["status"],"unknown")
        self.assertEqual(self.prov.condition_checks,[]);self.assertEqual(self.version(),1)
        self.assertEqual(j.reconcile(self.plan,self.port)["status"],"unknown")
        self.assertTrue(x.sealed.check_policy(self.conditional,self.scope,self.pos))
    def test_unreachable_loopback_transport_no_blind_retry(self):
        j=self.store110(True);self.seal(j)
        # Hold a local port open without listening, making HTTP connection
        # refusal deterministic; this is not any real service.
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
            self.assertEqual(j.dispatch(self.plan,port,base.VALUE)["status"],"unknown")
        self.assertEqual(self.version(),1)
        self.assertEqual(j.reconcile(self.plan,self.port)["status"],"unknown")
        self.assertEqual(j.dispatch(self.plan,self.port,base.VALUE)["status"],"deny")
    def test_wrong_witness_key_does_not_persist_or_claim(self):
        j=self.store110(True);self.assertEqual(self.pub(self.pos)["status"],"published");q,r=self.obs();v=self.prep(q,r)
        self.assertIsNone(j.persist(self.plan,self.conditional,b"x"*32,self.issuer,q,r,fingerprint=v["fingerprint"],confirmed=True))
        self.assertIsNone(j.get(self.plan))
        self.assertEqual(j.dispatch(self.plan,self.port,base.VALUE)["status"],"deny");self.assertEqual(self.version(),1)
