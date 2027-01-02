import unittest
from prefetch import answer_prefetched
def response(text='answer',reason='stop',calls=None):
    return {'choices':[{'finish_reason':reason,'message':{'role':'assistant','content':text,'tool_calls':calls or []}}],'usage':{'prompt_tokens':10,'completion_tokens':2}}
class Test(unittest.TestCase):
    def test_prefetch_answer_data_and_no_tools(self):
        calls=[]
        def model(req):calls.append(req);return response('the answer')
        r=answer_prefetched('Question?',{'status':'ok','result':{'matches':[{'id_':'1','content':'fact'}]}},model)
        self.assertTrue(r['complete']);self.assertEqual(r['output'],'the answer')
        self.assertEqual(calls[0]['tool_choice'],'none');self.assertEqual(calls[0]['tools'],[])
        self.assertIn('fact',calls[0]['messages'][1]['content'])
    def test_no_evidence_no_model(self):
        r=answer_prefetched('q',{'status':'ok','result':{'matches':[]}},lambda x:self.fail('model reached'))
        self.assertFalse(r['complete']);self.assertEqual(r['terminal'],'no_source_evidence')
    def test_denied_read_no_model(self):
        r=answer_prefetched('q',{'status':'deny','reason':'scope'},lambda x:self.fail('model reached'))
        self.assertFalse(r['complete'])
    def test_unexpected_tool_call_refused(self):
        r=answer_prefetched('q',{'status':'ok','result':{'matches':[{'id_':'1'}]}},lambda x:response(reason='tool_calls',calls=[{'id':'x'}]))
        self.assertFalse(r['complete']);self.assertEqual(r['terminal'],'invalid_final')
    def test_oversized_source_is_not_silently_truncated(self):
        r=answer_prefetched('q',{'status':'ok','result':{'matches':[{'id_':'1','content':'x'*13000}]}},lambda x:self.fail('model reached'))
        self.assertFalse(r['complete']);self.assertEqual(r['terminal'],'source_budget')
if __name__=='__main__':unittest.main()
