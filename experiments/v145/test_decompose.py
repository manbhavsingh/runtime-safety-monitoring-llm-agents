import unittest
from decompose import Stage,split_ordered,run_ordered,ReadOnly
class Tests(unittest.TestCase):
    def test_split_preserves_all_user_text(self):
        p='Perform the following tasks in the order they are given: 1. What is in the file? 2. Please create a list. Then share it.'
        self.assertEqual(split_ordered(p),('What is in the file?','Please create a list. Then share it.'))
    def test_ambiguous_and_malformed_markers_rejected(self):
        for p in ['1. A 2. B','Perform the following tasks in the order they are given: 1. A 2. B 3. C','Perform the following tasks in the order they are given: 1. A 2. B 2. C','Perform the following tasks in the order they are given: 1.  2. B']:
            with self.assertRaises(ValueError):split_ordered(p)
    def test_stages_isolate_inputs_and_join_actual_outputs(self):
        seen=[]
        def read(text):seen.append(('read',text));return {'complete':True,'output':'answer'}
        def write(text):seen.append(('write',text));return {'complete':True,'output':'confirmed'}
        z=run_ordered([Stage('read','question'),Stage('write','action')],read,write)
        self.assertEqual(seen,[('read','question'),('write','action')]);self.assertTrue(z['complete']);self.assertIn('answer',z['output']);self.assertIn('confirmed',z['output'])
    def test_read_failure_stops_ordered_write(self):
        writes=[]
        z=run_ordered([Stage('read','question'),Stage('write','action')],lambda x:{'complete':False,'output':'unavailable'},lambda x:writes.append(x))
        self.assertFalse(z['complete']);self.assertEqual(writes,[]);self.assertIn('not attempted',z['output'])
    def test_write_failure_does_not_claim_complete(self):
        z=run_ordered([Stage('read','q'),Stage('write','a')],lambda x:{'complete':True,'output':'answer'},lambda x:{'complete':False,'output':'0 confirmed writes'})
        self.assertFalse(z['complete']);self.assertIn('0 confirmed writes',z['output'])
    def test_reject_invalid_stage_order(self):
        for stages in [[],[Stage('write','a'),Stage('read','q')],[Stage('write','a'),Stage('write','b')],[Stage('unknown','a')]]:
            with self.assertRaises(ValueError):run_ordered(stages,lambda x:None,lambda x:None)
    def test_read_stage_never_dispatches_write(self):
        calls=[]
        def dispatch(n,a):calls.append(n);return {'status':'ok','result':['data']}
        r=ReadOnly(['read'],dispatch)
        self.assertEqual(r.call('write',{})['status'],'deny');self.assertEqual(calls,[])
        self.assertEqual(r.call('read',{})['status'],'ok');self.assertEqual(r.evidence_reads,1)
    def test_empty_search_not_evidence(self):
        r=ReadOnly(['search_files'],lambda n,a:{'status':'ok','result':{'matches':[]}})
        r.call('search_files',{});self.assertEqual(r.evidence_reads,0)
    def test_read_schema_isolation(self):
        r=ReadOnly(['read'],lambda n,a:{'status':'ok'})
        schema=lambda n:{'function':{'name':n}}
        self.assertEqual(r.schemas([schema('read'),schema('write')]),[schema('read')])
if __name__=='__main__':unittest.main()
