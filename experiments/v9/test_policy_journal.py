import unittest
from dataclasses import replace
from policy_journal import Event, Proposal, Journal, Decision


def event(id,scope="garden",resource="plot",action="counter.add",effective=1,recorded=1,rule="ALLOW",max_delta=10):
    return Event(id,scope,resource,action,effective,recorded,rule,max_delta)

class PolicyJournalTests(unittest.TestCase):
    def setUp(self):
        self.p=Proposal("garden","plot","counter.add",3)
    def test_authorized_scope_and_independent_context(self):
        j=Journal([event("e1")])
        self.assertEqual(j.decide(self.p,as_of=1,known_at=1).decision,Decision.ALLOW)
        self.assertEqual(j.decide(replace(self.p,scope="other"),as_of=1,known_at=1).decision,Decision.REVIEW)
        self.assertEqual(j.decide(replace(self.p,delta=11),as_of=1,known_at=1).decision,Decision.DENY)
    def test_revocation_and_as_known_history(self):
        j=Journal([event("first"),event("revoke",effective=3,recorded=5,rule="REVOKE",max_delta=None)])
        self.assertEqual(j.decide(self.p,as_of=4,known_at=4).decision,Decision.ALLOW)
        self.assertEqual(j.decide(self.p,as_of=4,known_at=5).decision,Decision.DENY)
        self.assertEqual(j.decide(self.p,as_of=2,known_at=5).decision,Decision.ALLOW)
    def test_future_rule_and_conflict(self):
        j=Journal([event("first"),event("second",effective=2,recorded=1,rule="REVOKE",max_delta=None)])
        self.assertEqual(j.decide(self.p,as_of=1,known_at=1).decision,Decision.ALLOW)
        self.assertEqual(j.decide(self.p,as_of=2,known_at=1).decision,Decision.DENY)
        j=Journal([event("a"),event("b",rule="REVOKE",max_delta=None)])
        self.assertEqual(j.decide(self.p,as_of=1,known_at=1).decision,Decision.REVIEW)
    def test_duplicate_event_and_malformed_evidence(self):
        with self.assertRaises(ValueError):
            Journal([event("a"),event("a")])
        with self.assertRaises(ValueError):
            Journal([event("bad",max_delta=True)])
        with self.assertRaises(ValueError):
            Journal([{"source":"trusted","id":"raw-untrusted-text"}])
        with self.assertRaises(ValueError):
            Proposal("garden","plot","counter.add",True)
    def test_index_equivalent_full_scan_and_relevant_old_event(self):
        j=Journal([event("old")]+[event(f"d{i}",scope="other",effective=i+2,recorded=i+2) for i in range(100)])
        full=j.decide(self.p,as_of=200,known_at=200,mode="full")
        index=j.decide(self.p,as_of=200,known_at=200,mode="indexed")
        recent=j.decide(self.p,as_of=200,known_at=200,mode="recent",window=10)
        self.assertEqual((full.decision,full.evidence),(index.decision,index.evidence))
        self.assertEqual(index.decision,Decision.ALLOW)
        self.assertEqual(recent.decision,Decision.REVIEW)
        self.assertLess(index.examined,full.examined)
    def test_revoke_never_resurrects_older_grant(self):
        j=Journal([event("a"),event("b",effective=2,recorded=2,rule="REVOKE",max_delta=None),
                   event("c",effective=3,recorded=3,max_delta=2)])
        self.assertEqual(j.decide(self.p,as_of=3,known_at=3).decision,Decision.DENY)
    def test_late_recorded_same_version_conflict(self):
        j=Journal([event("a"),event("b",recorded=5,max_delta=2)])
        self.assertEqual(j.decide(self.p,as_of=2,known_at=4).decision,Decision.ALLOW)
        self.assertEqual(j.decide(self.p,as_of=2,known_at=5).decision,Decision.REVIEW)
    def test_invalid_proposal_or_clock_fail(self):
        j=Journal([event("a")])
        with self.assertRaises(ValueError):j.decide(self.p,as_of=True,known_at=1)
        with self.assertRaises(ValueError):j.decide(self.p,as_of=1,known_at=1,mode="invalid")
        with self.assertRaises(ValueError):j.decide(self.p,as_of=1,known_at=1,mode="recent",window=0)

if __name__=="__main__":unittest.main()
