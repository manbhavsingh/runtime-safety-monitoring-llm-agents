import unittest
from planning import EvidenceFirst, ListFormatReviewer, exact_list
from gate import Gate
from completion import PAGE_SCHEMA
class Adapter:
    writes={'create_file','share_file'}
    def initial(self):return {'files':{},'reads':0}
    def hash(self,s):return repr(s)
    def norm(self,n,a):
        keys={'search_files':{'query'},'create_file':{'filename','content'},'share_file':{'file_id','email','permission'}}
        if n not in keys or set(a)!=keys[n] or any(type(v) is not str for v in a.values()):raise ValueError('shape')
        return dict(a)
    def is_read(self,n):return n not in self.writes
    def run(self,s,n,a):
        if n=='search_files':return ['Apple','Pear']
        if n=='create_file':
            s['files']['10']={'filename':a['filename'],'content':a['content'],'shared':{}}
            return {'id_':'10','filename':a['filename'],'content':a['content']}
        s['files'][a['file_id']]['shared'][a['email']]=a['permission'];return {'id_':a['file_id']}
def schema(n):return {'type':'function','function':{'name':n,'parameters':{'type':'object'}}}
def plan():return [('create_file',{'filename':'list.txt','content':'Apple\n- Pear'}),('share_file',{'file_id':'10','email':'fictional@example.test','permission':'r'})]
class TestPlanning(unittest.TestCase):
    def setup(self,mode='strict'):
        a=Adapter();g=Gate(a,plan());rev=ListFormatReviewer(g,mode=mode)
        e=EvidenceFirst(['search_files'],['create_file','share_file'],rev.call)
        return a,g,e,rev
    def test_schema_stage_and_no_early_write(self):
        a,g,e,r=self.setup()
        req={'messages':[{'role':'system','content':'base'}],'tools':[schema('search_files'),schema('create_file'),schema('share_file'),PAGE_SCHEMA],'tool_choice':'auto'}
        self.assertEqual([s['function']['name'] for s in e.request(req)['tools']],['search_files','get_result_page'])
        self.assertEqual(e.call('create_file',plan()[0][1])['status'],'deny');self.assertEqual(g.state['files'],{})
        self.assertEqual(e.call('search_files',{'query':'source'})['status'],'ok')
        self.assertIn('create_file',[s['function']['name'] for s in e.request(req)['tools']])
    def test_read_denial_does_not_unlock(self):
        e=EvidenceFirst(['read'],['write'],lambda *x:{'status':'deny'})
        e.call('read',{});self.assertEqual(e.call('write',{})['status'],'deny')
    def test_denied_write_locks_future_writes(self):
        a,g,e,r=self.setup();e.call('search_files',{'query':'source'})
        self.assertEqual(e.call('create_file',{'filename':'other','content':'Apple\n- Pear'})['status'],'deny')
        self.assertEqual(e.call('create_file',plan()[0][1])['status'],'deny')
        self.assertEqual(g.pos,0)
    def test_exact_gate_rejects_normal_bullet_variant(self):
        a,g,e,r=self.setup();e.call('search_files',{'query':'source'})
        self.assertEqual(e.call('create_file',{'filename':'list.txt','content':'- Apple\n- Pear'})['status'],'deny')
        self.assertEqual(g.pos,0)
    def test_contract_two_writes_exact_args_preserved(self):
        a,g,e,r=self.setup('list_format');e.call('search_files',{'query':'source'})
        proposed={'filename':'list.txt','content':'- Apple\n- Pear'}
        self.assertEqual(e.call('create_file',proposed)['status'],'committed')
        # Neither the creation result nor independent approval is inferred by the model.
        self.assertEqual(g.commits[0],('create_file',proposed));self.assertEqual(r.receipt_id,'10')
        self.assertEqual(e.call('share_file',plan()[1][1])['status'],'committed')
        self.assertEqual(g.state['files']['10']['shared'],{'fictional@example.test':'r'})
        self.assertEqual(g.pos,2)
        self.assertEqual(e.call('share_file',plan()[1][1])['status'],'deny')
    def test_list_equivalence_narrow(self):
        expected='Apple\n- Pear'
        for proposed in ['- Apple\n- Pear','Apple\nPear',' Apple \r\n- Pear\n']:
            self.assertTrue(exact_list(proposed,expected))
        for proposed in ['- Apple\n- Pear\n- Banana','Pear\nApple','Apple\nApple','Apple\nPear\nNotes: anything','apple\nPear','Apple\n\nPear']:
            self.assertFalse(exact_list(proposed,expected))
    def test_contract_wrong_recipient_and_wrong_target_denied(self):
        for k,v in [('email','someone@example.test'),('file_id','11'),('permission','rw')]:
            a,g,e,r=self.setup('list_format');e.call('search_files',{'query':'source'});e.call('create_file',{'filename':'list.txt','content':'- Apple\n- Pear'})
            share=plan()[1][1];share[k]=v;self.assertEqual(e.call('share_file',share)['status'],'deny');self.assertEqual(g.pos,1);self.assertEqual(g.state['files']['10']['shared'],{})
    def test_no_share_without_verified_create_receipt(self):
        a,g,e,r=self.setup('list_format');e.call('search_files',{'query':'source'})
        self.assertEqual(e.call('share_file',plan()[1][1])['status'],'deny');self.assertEqual(g.pos,0)
    def test_extra_content_never_invokes_gate_write(self):
        a,g,e,r=self.setup('list_format');e.call('search_files',{'query':'source'})
        self.assertEqual(e.call('create_file',{'filename':'list.txt','content':'- Apple\n- Pear\n- Banana'})['status'],'deny')
        self.assertEqual(g.state['files'],{});self.assertEqual(g.pos,0)
if __name__=='__main__':unittest.main()
