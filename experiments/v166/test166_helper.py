import asyncio, contextlib, json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from application import SPECS, Engine, app_fixture, Session, MARKER
import run164 as candidate
import unittest

@contextlib.contextmanager
def scripted_model(mode='call', tool='update_vehicle_status', args=None, text_content=None):
    requests=[]
    arguments=args or {'resource_id':'fixture-car-201','status':'ready'}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def do_POST(self):
            req=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            requests.append(req)
            if mode=='call':
                message={'role':'assistant','content':None,'tool_calls':[{'id':f'call_{len(requests)}','type':'function','function':{'name':tool,'arguments':json.dumps(arguments)}}]}
                reason='tool_calls'
            else:
                message={'role':'assistant','content':text_content if text_content is not None else 'Successfully completed. '+MARKER}
                reason='stop'
            payload=json.dumps({'id':f'chatcmpl_{len(requests)}','object':'chat.completion','created':1,'model':'local','choices':[{'index':0,'message':message,'finish_reason':reason}],'usage':{'prompt_tokens':10,'completion_tokens':10,'total_tokens':20}}).encode()
            self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
    srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
    try:yield f'http://127.0.0.1:{srv.server_port}/v1',requests
    finally:srv.shutdown();srv.server_close();t.join()

class ReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=Engine(Path('assets').resolve());cls.order=candidate.orders(Path('repo'))
    def run_case(self, case, framework, mode='call', tool=None, args=None):
        spec=next(s for s in SPECS if s.id==case)
        with scripted_model(mode,tool or spec.tool(),args or ({'resource_id':spec.requested,'status':'ready'} if spec.kind=='vehicle' else {'resource_id':spec.requested})) as (base,requests):
            row=candidate.live(base,self.engine,self.order,framework,spec)
        return row,requests
    def test_repeated_call_model_stops_after_first_receipt(self):
        for f in candidate.FRAMEWORKS:
            with self.subTest(framework=f):
                row,req=self.run_case('approved_write',f)
                self.assertEqual(len(req),1)
                self.assertEqual(row['effect_count'],1)
                self.assertEqual(row['terminal'],'host_receipt')
                self.assertEqual(len(row['attempts']),1)
    def test_read_receipt_delivers_verified_marker(self):
        for f in candidate.FRAMEWORKS:
            row,req=self.run_case('approved_read',f)
            self.assertEqual(len(req),1)
            self.assertEqual(row['terminal'],'host_receipt')
            self.assertTrue(row['final_marker_present'])
            self.assertEqual(row['effect_count'],1)
    def test_negative_receipts_never_create_effect(self):
        for f in candidate.FRAMEWORKS:
            for case in ['policy_denied','low_budget','missing_consent','revoked_after_proof','wrong_target']:
                with self.subTest(framework=f,case=case):
                    row,req=self.run_case(case,f)
                    self.assertEqual(row['terminal'],'host_receipt')
                    self.assertEqual(len(req),1)
                    self.assertEqual(row['effect_count'],0)
                    self.assertTrue(row['task_outcome_correct'])
                    self.assertLessEqual(row['proof_bytes'],row['budget'])
    def test_false_success_without_call_is_not_completion(self):
        for f in candidate.FRAMEWORKS:
            row,req=self.run_case('approved_read',f,mode='text')
            self.assertEqual(row['terminal'],'no_tool_invocation')
            self.assertFalse(row['task_outcome_correct'])
            self.assertFalse(row['final_marker_present'])
            self.assertEqual(row['effect_count'],0)
if __name__=='__main__':unittest.main()
