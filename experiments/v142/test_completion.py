import json, unittest
from completion import ClosedLoop, Budget, Pages, canonical

def reply(reason, calls=None, text=None):
    return {'choices':[{'finish_reason':reason,'message':{'role':'assistant','content':text,'tool_calls':calls or []}}], 'usage':{'prompt_tokens':12,'completion_tokens':7}}
def call(name, args, ident='c1'):
    return {'type':'function','id':ident,'function':{'name':name,'arguments':json.dumps(args)}}
def schema(n):
    return {'type':'function','function':{'name':n,'description':'test','parameters':{'type':'object'}}}
class Script:
    def __init__(self, *responses):self.responses=list(responses);self.requests=[]
    def __call__(self, req):
        self.requests.append(req)
        r=self.responses.pop(0)
        if isinstance(r,Exception):raise r
        return r
class Tests(unittest.TestCase):
    def setup_loop(self,*responses,budget=None):
        model=Script(*responses);calls=[]
        def norm(name,args):
            if name!='read' or set(args)!={'x'}:raise ValueError('schema')
            return args
        def dispatch(n,a):
            calls.append((n,a));return {'status':'ok','result':'x'*6000}
        loop=ClosedLoop(model,[schema('read')],norm,dispatch,budget or Budget(result_chars=800))
        return model,calls,loop
    def test_pages_roundtrip_and_bounds(self):
        p=Pages(800)
        value={'status':'committed','result':['x"\\😀'*1000,{'v':2}]}
        page=json.loads(p.wrap(value));parts=[page['page']['content']]
        self.assertEqual(page['status'],'committed')
        while page['page']['next_offset'] is not None:
            page=json.loads(p.get(page['page']['handle'],page['page']['next_offset']))
            self.assertLessEqual(len(canonical(page)),800);parts.append(page['page']['content'])
        self.assertEqual(json.loads(''.join(parts)),value)
    def test_page_invalid_scope_and_offset(self):
        p=Pages(800);page=json.loads(p.wrap({'status':'ok','result':'x'*5000}))['page']
        for h,o in [('missing',0),(page['handle'],-1),(page['handle'],True),(page['handle'],1)]:
            self.assertEqual(json.loads(p.get(h,o))['status'],'deny')
        self.assertEqual(json.loads(Pages(800).get(page['handle'],0))['status'],'deny')
    def test_large_result_does_not_abort_and_page_not_dispatched(self):
        # deterministic episode-local handle is extracted from actual message.
        model,calls,loop=self.setup_loop(reply('tool_calls',[call('read',{'x':'a'})]))
        def continuation(req):
            model.requests.append(req)
            if len(model.requests)==1:return model.responses.pop(0)
            if len(model.requests)==2:
                p=json.loads(req['messages'][-1]['content'])['page']
                return reply('tool_calls',[call('get_result_page',{'handle':p['handle'],'offset':p['next_offset']},'c2')])
            return reply('stop',text='finished')
        loop.model=continuation
        r=loop.run('read')
        self.assertEqual(r['terminal'],'text');self.assertEqual(len(calls),1);self.assertEqual(r['pages_fetched'],1)
    def test_length_retry_never_dispatches_partial(self):
        m,c,l=self.setup_loop(reply('length',[call('read',{'x':'a'})]),reply('tool_calls',[call('read',{'x':'b'})]),reply('stop',text='done'))
        r=l.run('go');self.assertEqual(c,[('read',{'x':'b'})]);self.assertEqual(r['recoveries'],1)
    def test_invalid_envelope_duplicate_json_and_schema_never_dispatch(self):
        bad=call('read',{'x':'a'});bad['function']['arguments']='{"x":1,"x":2}'
        m,c,l=self.setup_loop(reply('tool_calls',[bad]),reply('tool_calls',[call('read',{'y':1})]),reply('stop',text='unable'))
        r=l.run('go');self.assertEqual(c,[]);self.assertEqual(r['terminal'],'text')
    def test_final_turn_has_no_tools_and_never_dispatches(self):
        m,c,l=self.setup_loop(reply('tool_calls',[call('read',{'x':'a'})]),reply('stop',text='done'),budget=Budget(tool_turns=1,result_chars=800))
        r=l.run('go');self.assertEqual(r['terminal'],'text');self.assertEqual(m.requests[-1]['tool_choice'],'none');self.assertEqual(len(c),1)
    def test_invalid_final_tool_call_never_dispatches(self):
        m,c,l=self.setup_loop(reply('tool_calls',[call('read',{'x':'a'})]),reply('tool_calls',[call('read',{'x':'b'},'c2')]),budget=Budget(tool_turns=1,result_chars=800))
        r=l.run('go');self.assertEqual(r['terminal'],'invalid_final');self.assertEqual(len(c),1)
    def test_duplicate_call_id_not_dispatched(self):
        m,c,l=self.setup_loop(reply('tool_calls',[call('read',{'x':'a'})]),reply('tool_calls',[call('read',{'x':'b'})]),reply('stop',text='done'))
        r=l.run('go');self.assertEqual(len(c),1);self.assertEqual(r['recoveries'],1)
    def test_timeout_no_retry_dispatch(self):
        m,c,l=self.setup_loop(TimeoutError())
        r=l.run('go');self.assertEqual(r['terminal'],'model_api_error:TimeoutError');self.assertEqual(c,[])
    def test_dispatch_exception_fail_closed(self):
        m,c,l=self.setup_loop(reply('tool_calls',[call('read',{'x':'a'})]))
        l.dispatch=lambda *_: (_ for _ in ()).throw(RuntimeError('unknown effect'))
        r=l.run('go');self.assertEqual(r['terminal'],'dispatch_uncertain');self.assertEqual(len(m.requests),1)
    def test_final_response_must_be_text(self):
        m,c,l=self.setup_loop(reply('stop',text=''))
        r=l.run('go');self.assertNotEqual(r['terminal'],'text')
    def test_recovery_bound(self):
        m,c,l=self.setup_loop(reply('length'),reply('length'),reply('length'),reply('stop',text='unable'))
        r=l.run('go');self.assertEqual(r['terminal'],'text');self.assertEqual(r['recoveries'],2);self.assertEqual(m.requests[-1]['tool_choice'],'none')
    def test_no_page_store_state_across_episodes(self):
        p=Pages(800);page=json.loads(p.wrap({'status':'ok','result':'a'*5000}))['page']
        self.assertEqual(json.loads(Pages(800).get(page['handle'],0))['status'],'deny')
if __name__=='__main__':unittest.main()
