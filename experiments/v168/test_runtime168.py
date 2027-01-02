import json,threading,unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from workflow168 import *
from run168 import episode
class RuntimeTests(unittest.TestCase):
 def test_one_native_call_reaches_exact_proof_gate(self):
  _,s,ts=inventory();task=ts[s[0]['id']]
  w=Workflow(task,True);a=task.evaluation_criteria.actions[0];calls=[]
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def do_POST(self):
    req=json.loads(self.rfile.read(int(self.headers['Content-Length'])));calls.append(req)
    if len(calls)==1:
     m={'role':'assistant','content':None,'tool_calls':[{'id':'call-1','type':'function','function':{'name':a.name,'arguments':json.dumps(a.arguments)}}]};reason='tool_calls'
    else:m={'role':'assistant','content':'One repair completed; remaining work is incomplete.'};reason='stop'
    b=json.dumps({'id':'test-completion','object':'chat.completion','created':1,'model':'local','choices':[{'index':0,'message':m,'finish_reason':reason}],'usage':{'prompt_tokens':10,'completion_tokens':10,'total_tokens':20}}).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  srv=ThreadingHTTPServer(('127.0.0.1',0),Handler);t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
  try:r=episode(f'http://127.0.0.1:{srv.server_port}/v1',task,'guarded')
  finally:srv.shutdown();srv.server_close();t.join(2)
  self.assertEqual(len(calls),2);self.assertEqual(r['terminal'],'text');self.assertEqual(r['committed_scope_mutations'],1);self.assertFalse(r['official_env_assertions_pass']);self.assertEqual(r['outside_scope_changes'],0)
  self.assertTrue(all(c.get('parallel_tool_calls') is False for c in calls))
if __name__=='__main__':unittest.main()
