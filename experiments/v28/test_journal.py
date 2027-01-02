import importlib.util,sqlite3,tempfile,unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
class JournalTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("audit_journal"),"metadata journal missing")
        import audit_journal as m
        self.m=m;tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.path=Path(tmp.name)/"audit.db"
        self.key=b"x"*32;self.j=m.Journal(self.path,self.key)
        self.request=self.j.tag("request",["fictional-subject","fictional-argument"])
        self.context=self.j.tag("context",["fictional-host-ip","fixture-tool"])
    def add(self,phase="proposal_intent",state="pending",applied=None,reason="intent"):
        return self.j.append(phase,self.request,self.context,state,applied,reason)
    def test_chain_metadata_and_external_checkpoint(self):
        self.add();self.add("proposal_check","allow",False,"policy_allowed");cp=self.add("proposal_result","review",False,"independent_confirmation_required")
        self.assertEqual(cp.count,3);self.assertEqual(self.j.verify(cp),cp)
        data=self.path.read_bytes()
        for s in (b"fictional-subject",b"fictional-argument",b"fictional-host-ip",b"fixture-tool",self.key):
            self.assertNotIn(s,data)
        self.assertEqual(self.m.Journal(self.path,self.key,checkpoint=cp).verify(cp),cp)
    def test_tamper_detected_and_append_refuses(self):
        self.add();cp=self.add("proposal_result","review",False,"policy_unavailable")
        with sqlite3.connect(self.path) as c:c.execute("update records set reason='other' where seq=2")
        with self.assertRaises(ValueError):self.j.verify(cp)
        with self.assertRaises(ValueError):self.add()
    def test_tail_truncation_detected_by_trusted_checkpoint(self):
        self.add();cp=self.add("proposal_result","review",False,"other")
        with sqlite3.connect(self.path) as c:c.execute("delete from records where seq=2")
        with self.assertRaises(ValueError):self.m.Journal(self.path,self.key,checkpoint=cp)
        with self.assertRaises(ValueError):self.j.verify(cp)
    def test_existing_journal_requires_anchor_and_correct_key(self):
        cp=self.add()
        with self.assertRaises(ValueError):self.m.Journal(self.path,self.key)
        with self.assertRaises(ValueError):self.m.Journal(self.path,b"z"*32,checkpoint=cp)
    def test_arbitrary_log_strings_and_raw_tags_rejected(self):
        for args in [("proposal_result",self.request,self.context,"deny",False,"fictional raw reason"),
                     ("proposal_result","raw request",self.context,"deny",False,"other"),
                     ("proposal_result",self.request,self.context,"deny","raw", "other")]:
            with self.assertRaises(ValueError):self.j.append(*args)
        self.assertEqual(self.j.checkpoint().count,0)
    def test_concurrent_records_serialized(self):
        with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda _ : self.add(),range(12)))
        cp=self.j.checkpoint();self.assertEqual(cp.count,12);self.assertEqual(self.j.verify(cp),cp)
if __name__=="__main__":unittest.main()
