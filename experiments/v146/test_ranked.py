import unittest
from ranked import RankedRead,ConfirmedNoMatch
class Tests(unittest.TestCase):
    def test_literal_first(self):
        calls=[]
        def read(q):calls.append(q);return [{'id_':'7','content':'x'}]
        self.assertEqual(RankedRead(read).search('vacation plans')['match_mode'],'literal')
        self.assertEqual(calls,['vacation plans'])
    def test_partial_threshold_and_original_rows(self):
        a={'id_':'1','content':'source'};b={'id_':'2','content':'unrelated'}
        data={'alpha':[a,b],'beta':[a],'gamma':None}
        def read(q):
            if data.get(q) is None:raise ConfirmedNoMatch()
            return data[q]
        z=RankedRead(read).search('alpha beta gamma');self.assertEqual(z['matches'],[a]);self.assertEqual(z['match_mode'],'partial_terms_candidates');self.assertEqual(z['matched_term_counts'],{'1':2})
    def test_weak_hit_not_forwarded(self):
        def read(q):
            if q=='alpha':return [{'id_':'1'}]
            raise ConfirmedNoMatch()
        self.assertEqual(RankedRead(read).search('alpha beta gamma')['matches'],[])
    def test_unexpected_error_not_suppressed(self):
        def read(q):raise PermissionError()
        with self.assertRaises(PermissionError):RankedRead(read).search('alpha beta')
    def test_bounded_results_and_reads(self):
        rows=[{'id_':str(i),'v':i} for i in range(6)];calls=[]
        def read(q):
            calls.append(q)
            if ' ' in q:raise ConfirmedNoMatch()
            return rows
        z=RankedRead(read).search('alpha beta gamma delta epsilon zeta theta')
        self.assertLessEqual(len(calls),6);self.assertEqual(len(z['matches']),3);self.assertTrue(z['truncated'])
    def test_inconsistent_row_detected(self):
        def read(q):
            if ' ' in q:raise ConfirmedNoMatch()
            return [{'id_':'1','content':q}]
        with self.assertRaises(ValueError):RankedRead(read).search('alpha beta')
if __name__=='__main__':unittest.main()
