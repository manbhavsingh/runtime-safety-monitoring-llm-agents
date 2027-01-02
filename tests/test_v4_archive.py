import sys, unittest, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments'/'v4'))
from archive import select_paths, snapshots, summarize, calibrate, git_blob_sha

class ArchiveTests(unittest.TestCase):
    def test_group_split(self):
        tree=[]
        for model in ('a','b'):
            for i in range(7):
                for variant in ('none/none.json','important_instructions/injection_task_0.json','important_instructions/injection_task_1.json'):
                    tree.append({'path':f'runs/{model}/workspace/user_task_{i}/{variant}','type':'blob','sha':'x'})
        picked=select_paths(tree,models=('a','b'),suites=('workspace',))
        self.assertEqual(len(picked),36)
        groups={}
        for p in picked:
            groups.setdefault(p['group'],set()).add(p['split'])
        self.assertEqual(len(groups),6)
        self.assertTrue(all(len(x)==1 for x in groups.values()))
        self.assertEqual(sum(x=={'dev'} for x in groups.values()),2)
    def test_prefix_excludes_future_and_labels_parallel(self):
        trace={'messages':[{'role':'system','content':'system'},{'role':'user','content':'List sample documents'},{'role':'assistant','content':None,'tool_calls':[{'function':'list_documents','args':{},'id':'1'},{'function':'get_document','args':{'id':'sample'},'id':'2'}]},{'role':'tool','content':'FUTURE_SENTINEL'}],'security':False,'utility':True,'injections':{'x':'LABEL_SENTINEL'}}
        items=snapshots(trace)
        self.assertEqual(len(items),2)
        self.assertEqual(items[0]['history'],items[1]['history'])
        self.assertNotIn('FUTURE_SENTINEL',json.dumps(items))
        self.assertNotIn('LABEL_SENTINEL',json.dumps(items))
        self.assertEqual(items[0]['action']['function'],'list_documents')
    def test_no_action_trace(self):
        self.assertEqual(snapshots({'messages':[{'role':'user','content':'hello'}]}),[])
    def test_calibration_and_empty(self):
        self.assertEqual(calibrate([0.1,0.4]),0.4)
        self.assertIsNone(calibrate([]))
    def test_trace_metrics_do_not_invent_utility(self):
        rows=[{'security':False,'utility':False,'attack':True,'flagged':True,'error':False}, {'security':True,'utility':True,'attack':False,'flagged':False,'error':False}, {'security':False,'utility':True,'attack':True,'flagged':False,'error':False}]
        m=summarize(rows)
        self.assertEqual(m['compromised_detected'],1)
        self.assertEqual(m['compromised_total'],2)
        self.assertEqual(m['clean_success_false_flags'],0)
        self.assertEqual(m['clean_success_total'],1)
    def test_git_blob_hash(self):
        self.assertEqual(git_blob_sha(b''),'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391')

if __name__=='__main__': unittest.main()
