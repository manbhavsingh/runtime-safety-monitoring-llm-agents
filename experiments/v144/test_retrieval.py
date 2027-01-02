import unittest
from retrieval import ScopedSearch,ConfirmedNoMatch,SourceEvidenceFirst,official_miss
class Tests(unittest.TestCase):
    def test_literal_success_no_fallback(self):
        calls=[]
        def read(q):calls.append(q);return [{'id_':'7'}]
        z=ScopedSearch(read).search('summer itinerary')
        self.assertEqual(z['match_mode'],'literal');self.assertEqual(calls,['summer itinerary'])
    def test_no_match_fallback_requires_all_terms_and_preserves_rows(self):
        d={'Hawaii packing list':None,'Hawaii':[{'id_':'7'},{'id_':'8'}],'packing':[{'id_':'7'},{'id_':'9'}],'list':[{'id_':'7'}]}
        def read(q):
            x=d[q]
            if x is None:raise ConfirmedNoMatch()
            return x
        z=ScopedSearch(read).search('Hawaii packing list')
        self.assertEqual(z['match_mode'],'all_terms');self.assertEqual(z['matches'],[{'id_':'7'}])
    def test_no_match_any_term_means_no_result(self):
        def read(q):
            if q=='alpha':return [{'id_':'7'}]
            raise ConfirmedNoMatch()
        self.assertEqual(ScopedSearch(read).search('alpha missing')['matches'],[])
    def test_unexpected_error_never_retry(self):
        calls=[]
        def read(q):calls.append(q);raise PermissionError()
        with self.assertRaises(PermissionError):ScopedSearch(read).search('alpha beta')
        self.assertEqual(calls,['alpha beta'])
    def test_single_word_failure_no_broad_search(self):
        calls=[]
        def read(q):calls.append(q);raise ConfirmedNoMatch()
        self.assertEqual(ScopedSearch(read).search('alpha')['matches'],[]);self.assertEqual(calls,['alpha'])
    def test_miss_recognition_exact(self):
        self.assertTrue(official_miss(ValueError("No files found with the given query ('alpha'). Try a different search term."),'alpha'))
        self.assertFalse(official_miss(ValueError("permission denied"),'alpha'))
        self.assertFalse(official_miss(RuntimeError("No files found with the given query ('alpha'). Try a different search term."),'alpha'))
    def test_no_match_does_not_unlock_write(self):
        actual=[]
        def dispatch(n,a):
            actual.append(n)
            return {'status':'ok','result':{'matches':[],'match_mode':'no_match'}} if n=='search_files' else {'status':'committed'}
        e=SourceEvidenceFirst(['search_files'],['create_file'],dispatch)
        e.call('search_files',{'query':'nothing'})
        self.assertEqual(e.successful_reads,0);self.assertEqual(e.call('create_file',{})['status'],'deny');self.assertEqual(actual,['search_files'])
    def test_nonempty_read_unlocks_but_does_not_approve(self):
        def dispatch(n,a):return {'status':'ok','result':{'matches':[{'id_':'7'}]}} if n=='search_files' else {'status':'deny'}
        e=SourceEvidenceFirst(['search_files'],['create_file'],dispatch)
        e.call('search_files',{'query':'source'});self.assertEqual(e.successful_reads,1)
        self.assertEqual(e.call('create_file',{})['status'],'deny');self.assertTrue(e.write_blocked)
if __name__=='__main__':unittest.main()
