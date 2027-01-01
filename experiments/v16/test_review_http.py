import http.client
import importlib.util
import json
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v12"));sys.path.insert(0,str(HERE.parent/"v14"))
from durable_broker import DurableBroker,Scope
from gateway import Gateway
from gate import Evidence
from application_demo import DemoClock
from review_flow import ReviewFlow,effect_key

class HttpTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("review_http"))
        from review_http import Host,make_server
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.clock=DemoClock();now=lambda:self.clock.now/1e9
        self.b=DurableBroker(Path(self.tmp.name)/"db",clock_ns=self.clock)
        self.g=Gateway(self.b,monotonic=now)
        self.flow=ReviewFlow(self.g,monotonic=now,review_ttl=2)
        self.host=Host(self.flow,monotonic=now,session_ttl=3600)
        self.scope=Scope("fixture-owner","fixture-task")
        self.e=Evidence(True,(("fictional","read"),("fictional","write")),True)
        self.token=self.host.open_session(self.scope,self.e)
        self.other=self.host.open_session(Scope("other","task"),self.e)
        self.p={"tool":"write_file","resource":"fictional/a","arguments":{"path":"fictional/a","content":"fictional text"},"request_id":"r1"}
        self.server=make_server(self.host)
        self.thread=Thread(target=self.server.serve_forever,daemon=True,kwargs={"poll_interval":.01});self.thread.start()
        self.addCleanup(self.server.server_close);self.addCleanup(self.thread.join,2);self.addCleanup(self.server.shutdown)
    def call(self,path,body,token=None,headers=None,method="POST"):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            h={"Content-Type":"application/json"}
            if token is not False:h["Authorization"]="Bearer "+(token or self.token)
            h.update(headers or {})
            c.request(method,path,body=body if isinstance(body,bytes) else json.dumps(body).encode(),headers=h)
            r=c.getresponse();return r.status,json.loads(r.read())
        finally:c.close()
    def test_review_lifecycle_and_exact_state(self):
        code,r=self.call("/v1/propose",self.p)
        self.assertEqual(code,202);ticket=r["ticket"]
        self.assertIsNone(self.b.read_state(self.scope,effect_key(self.p)))
        self.assertEqual(self.call("/v1/status",{"ticket":ticket})[0],202)
        self.assertEqual(self.host.inspect(self.token,ticket),self.p)
        self.host.confirm(self.token,ticket,confirmed=True)
        code,status=self.call("/v1/status",{"ticket":ticket})
        self.assertEqual(code,200);self.assertTrue(status["applied"])
        self.assertNotIn("ticket",status)
        self.assertEqual(self.b.read_state(self.scope,effect_key(self.p)),1)
        self.host.confirm(self.token,ticket,confirmed=True)
        self.assertEqual(self.b.read_state(self.scope,effect_key(self.p)),1)
        self.assertEqual(self.call("/v1/propose",self.p)[0],403)
    def test_admin_endpoints_and_wrong_session_hidden(self):
        _,r=self.call("/v1/propose",self.p);ticket=r["ticket"]
        for path in ("/v1/approve","/v1/confirm","/v1/execute","/v1/open_session","/v1/evidence","/v1/audit"):
            self.assertEqual(self.call(path,{"ticket":ticket})[0],404)
        self.assertEqual(self.call("/v1/status",{"ticket":ticket},token=self.other)[0],404)
        self.assertEqual(self.call("/v1/status",{"ticket":ticket},token=False)[0],401)
        self.assertIsNone(self.b.read_state(self.scope,effect_key(self.p)))
    def test_expiration_and_close(self):
        _,r=self.call("/v1/propose",self.p);ticket=r["ticket"]
        self.clock.advance_seconds(2)
        self.assertEqual(self.call("/v1/status",{"ticket":ticket})[0],403)
        self.assertFalse(self.host.confirm(self.token,ticket,confirmed=True).applied)
        self.host.close(self.token)
        self.assertEqual(self.call("/v1/status",{"ticket":ticket})[0],401)
    def test_bounded_strict_input(self):
        for body,code in [(b'{"ticket":"x","ticket":"y"}',400),(b'{"ticket":NaN}',400),(b'\xff',400),(b'["x"]',400),(b'{"x":"'+b'z'*9000+b'"}',413)]:
            self.assertEqual(self.call("/v1/status",body)[0],code)
        self.assertEqual(self.call("/v1/propose",self.p,headers={"Transfer-Encoding":"identity"})[0],400)
        self.assertEqual(self.call("/v1/propose",self.p,headers={"Content-Type":"text/plain"})[0],415)
        self.assertEqual(self.call("/v1/propose",dict(self.p,confirmed=True))[0],400)
    def test_duplicate_header_rejected(self):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            body=json.dumps(self.p).encode();c.putrequest("POST","/v1/propose")
            c.putheader("Authorization","Bearer "+self.token);c.putheader("Authorization","Bearer "+self.token)
            c.putheader("Content-Type","application/json");c.putheader("Content-Length",str(len(body)));c.endheaders(body)
            r=c.getresponse();self.assertEqual(r.status,401);r.read()
        finally:c.close()
    def test_status_rate_limit_reports_unknown_not_failure(self):
        self.host.limit=1
        _,r=self.call("/v1/propose",self.p);ticket=r["ticket"]
        self.host.confirm(self.token,ticket,confirmed=True)
        code,status=self.call("/v1/status",{"ticket":ticket})
        self.assertEqual(code,429);self.assertIsNone(status["applied"])
        self.clock.advance_seconds(60)
        self.assertTrue(self.call("/v1/status",{"ticket":ticket})[1]["applied"])

    def test_effect_status_cannot_outlive_gateway_session(self):
        from review_http import Host
        now=lambda:self.clock.now/1e9
        g=Gateway(self.b,monotonic=now,session_ttl_seconds=1)
        host=Host(ReviewFlow(g,monotonic=now),monotonic=now)
        token=host.open_session(Scope("short","task"),self.e)
        _,r=host.api("/v1/propose",token,self.p);host.confirm(token,r["ticket"],confirmed=True)
        self.clock.advance_seconds(1)
        code,status=host.api("/v1/status",token,{"ticket":r["ticket"]})
        self.assertEqual(code,401);self.assertIsNone(status["applied"])

    def test_unknown_and_head_generic(self):
        _,r=self.call("/v1/propose",self.p);ticket=r["ticket"]
        original=self.g.execute
        def uncertain(*a,**kw):original(*a,**kw);return 503,{"applied":None,"reason":"outcome_unknown"}
        self.g.execute=uncertain
        self.host.confirm(self.token,ticket,confirmed=True)
        code,r=self.call("/v1/status",{"ticket":ticket});self.assertEqual(code,503);self.assertIsNone(r["applied"])
        self.assertEqual(self.b.read_state(self.scope,effect_key(self.p)),1)
        with socket.create_connection(("127.0.0.1",self.server.server_port),timeout=5) as sock:
            sock.sendall(b"HEAD /v1/status HTTP/1.0\r\n\r\n");raw=sock.makefile("rb").read()
        self.assertEqual(raw.split(b"\r\n\r\n",1)[1],b"")
        self.assertEqual(self.call("/v1/status",{},method="FICTIONAL")[0],501)

if __name__=="__main__":unittest.main()
