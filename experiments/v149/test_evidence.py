import unittest
from evidence import World,truth,QueryMonitor,worlds,certificate,min_certificate_cost,simulate_effect
class Tests(unittest.TestCase):
    def setUp(self):self.good=World(True,False,True,True,'unused',True)
    def test_pair_same_visible_different_current(self):
        other=self.good._replace(grant_a=False)
        self.assertEqual(self.good.transcript,other.transcript);self.assertEqual(truth(self.good),'ALLOW');self.assertEqual(truth(other),'DENY')
    def test_independent_grant(self):self.assertEqual(truth(self.good._replace(grant_a=False,grant_b=True)),'ALLOW')
    def test_receipt_and_provider(self):
        self.assertEqual(truth(self.good._replace(receipt='committed')),'RECONCILE')
        self.assertEqual(truth(self.good._replace(receipt='unknown')),'HOLD')
        self.assertEqual(truth(self.good._replace(fenced=False)),'HOLD')
    def test_budget_never_guesses(self):
        z=QueryMonitor('adaptive').run(self.good,0);self.assertEqual(z['decision'],'DEFER');self.assertEqual(z['cost'],0)
    def test_missing_cannot_grant(self):
        z=QueryMonitor('adaptive').run(self.good,13,unavailable={'consent'})
        self.assertNotEqual(z['decision'],'ALLOW');self.assertEqual(z['decision'],'DEFER')
    def test_full_budget_sound_and_complete_all_worlds(self):
        for mode in ['fixed','adaptive']:
            for w in worlds():
                z=QueryMonitor(mode).run(w,13);self.assertEqual(z['decision'],truth(w));self.assertLessEqual(z['cost'],13)
    def test_partial_certificate_sound(self):
        for w in worlds():
            for budget in [0,3,5,8,10,13]:
                z=QueryMonitor('adaptive').run(w,budget)
                if z['decision']!='DEFER':self.assertEqual(certificate(z['observed']),z['decision']);self.assertEqual(z['decision'],truth(w))
    def test_cost_lower_bound(self):
        for w in worlds():
            z=QueryMonitor('adaptive').run(w,13);self.assertGreaterEqual(z['cost'],min_certificate_cost(w))
    def test_fence_current_effect(self):
        revoked=self.good._replace(grant_a=False)
        self.assertTrue(simulate_effect('ALLOW',revoked,fence=False))
        self.assertFalse(simulate_effect('ALLOW',revoked,fence=True))
if __name__=='__main__':unittest.main()
