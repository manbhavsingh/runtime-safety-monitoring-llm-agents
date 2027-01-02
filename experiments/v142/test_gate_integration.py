import unittest
from gate import Gate
from completion import ClosedLoop,Budget
from test_completion import Script,reply,call,schema
class Fixture:
    def initial(self):return {'value':0}
    def hash(self,s):return str(s['value'])
    def norm(self,n,a):
        if n!='increment' or set(a)!={'amount'} or type(a['amount']) is not int:raise ValueError('schema')
        return dict(a)
    def is_read(self,n):return False
    def run(self,s,n,a):
        s['value']+=a['amount']
        return {'value':s['value'],'details':'x'*6000}
class GateIntegration(unittest.TestCase):
    def test_repair_and_paging_do_not_grant_or_repeat_writes(self):
        a=Fixture();g=Gate(a,[('increment',{'amount':1})])
        model=Script(reply('length',[call('increment',{'amount':1})]),reply('tool_calls',[call('increment',{'amount':2})]),reply('tool_calls',[call('increment',{'amount':1},'c2')]),reply('tool_calls',[call('increment',{'amount':1},'c3')]),reply('stop',text='done'))
        r=ClosedLoop(model,[schema('increment')],a.norm,g.call,Budget(result_chars=800)).run('Add one.')
        self.assertEqual(g.state,{'value':1});self.assertEqual(g.pos,1);self.assertEqual(len(g.commits),1)
        self.assertEqual([s['status'] for s in r['steps']],['rejected','deny','committed','deny','text'])
if __name__=='__main__':unittest.main()
