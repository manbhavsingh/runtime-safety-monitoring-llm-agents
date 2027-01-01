"""V8 local HTTP boundary integration tests, all fictional state."""
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from durable_broker import DurableBroker, Scope
from application_demo import DemoClock
import importlib.util


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("gateway"), "V8 gateway not implemented")
        from gateway import Gateway, make_server
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.clock = DemoClock()
        self.broker = DurableBroker(Path(self.tmp.name) / "fixture.sqlite3", clock_ns=self.clock)
        self.gateway = Gateway(self.broker, monotonic=lambda: self.clock.now / 1e9, requests_per_minute=100)
        self.a = self.gateway.open_session(Scope("fictional-a", "task-1"))
        self.b = self.gateway.open_session(Scope("fictional-b", "task-1"))
        self.c = self.gateway.open_session(Scope("fictional-a", "task-2"))
        self.server = make_server(self.gateway)
        self.thread = Thread(target=self.server.serve_forever, kwargs={"poll_interval":0.02}, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 2)
        self.addCleanup(self.server.shutdown)
        self.args = {"key": "counter", "delta": 1}

    def call(self, token, grant=None, *, path="/v1/execute", payload=None, raw=None, method="POST", headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            h = {"Content-Type": "application/json"}
            if token is not None:
                h["Authorization"] = "Bearer " + token
            if headers:
                h.update(headers)
            if raw is None:
                raw = json.dumps(payload if payload is not None else
                         {"grant": grant, "tool":"counter.add", "arguments": self.args, "request_id":"req-1"}).encode()
            conn.request(method, path, body=raw, headers=h)
            resp = conn.getresponse()
            return resp.status, json.loads(resp.read())
        finally:
            conn.close()

    def approve(self, session=None, ttl=300):
        return self.gateway.approve(session or self.a, "counter.add", self.args, confirmed=True, ttl_seconds=ttl)

    def test_exact_approved_effect_and_replay(self):
        grant = self.approve()
        self.assertEqual(self.call(self.a, grant), (200, {"applied": True,"reason":"committed"}))
        self.assertEqual(self.call(self.a, grant), (403, {"applied": False,"reason":"inactive_grant"}))
        self.assertEqual(self.broker.read_state(Scope("fictional-a","task-1"), "counter"), 1)

    def test_scope_is_server_resolved_and_cannot_be_injected(self):
        grant = self.approve()
        for wrong in (self.b, self.c):
            self.assertEqual(self.call(wrong, grant)[0],403)
        payload={"grant":grant,"tool":"counter.add","arguments":self.args,"request_id":"req-1","principal":"fictional-a"}
        self.assertEqual(self.call(self.b, payload=payload)[0],400)
        self.assertIsNone(self.broker.read_state(Scope("fictional-b","task-1"),"counter"))
        self.assertEqual(self.call(self.a,grant)[0],200)

    def test_approval_is_not_http_route(self):
        self.assertIsNone(self.gateway.approve(self.a,"counter.add",self.args,confirmed=False))
        for path in ("/v1/approve","/v1/open_session","/v1/audit"):
            self.assertEqual(self.call(self.a,path=path)[0],404)
        self.assertEqual(self.call(self.a,None)[0],403)
        self.assertIsNone(self.broker.read_state(Scope("fictional-a","task-1"),"counter"))

    def test_authentication_and_inactive_sessions(self):
        grant=self.approve()
        self.assertEqual(self.call(None,grant)[0],401)
        self.assertEqual(self.call("not-a-session",grant)[0],401)
        self.assertTrue(self.gateway.close_session(self.a))
        self.assertEqual(self.call(self.a,grant)[0],401)
        self.assertIsNone(self.broker.read_state(Scope("fictional-a","task-1"),"counter"))

    def test_exact_args_expiry_revocation(self):
        grant=self.approve()
        payload={"grant":grant,"tool":"counter.add","arguments":{"key":"counter","delta":2},"request_id":"req-1"}
        self.assertEqual(self.call(self.a,payload=payload),(403,{"applied":False,"reason":"scope_mismatch"}))
        self.assertTrue(self.gateway.revoke(self.a,grant))
        self.assertEqual(self.call(self.a,grant)[0],403)
        expired=self.approve(ttl=1)
        self.clock.advance_seconds(1)
        self.assertEqual(self.call(self.a,expired),(403,{"applied":False,"reason":"expired_grant"}))

    def test_session_clock_failure_returns_explicit_unavailable(self):
        grant=self.approve()
        def broken_clock():
            raise RuntimeError("fictional internal clock error")
        self.gateway._clock=broken_clock
        self.assertEqual(self.call(self.a,grant),(503,{"applied":False,"reason":"clock_unavailable"}))
        self.assertIsNone(self.broker.read_state(Scope("fictional-a","task-1"),"counter"))

    def test_strict_http_json_bounds(self):
        grant=self.approve()
        for raw,expected in [(b'{"grant":null,"grant":null}',400),(b'{"x":NaN}',400),(b'\xff',400),(b'[]',400),(b'{"x":"' + b'a'*20000+b'"}',413)]:
            self.assertEqual(self.call(self.a, raw=raw)[0],expected)
        self.assertEqual(self.call(self.a,grant,headers={"Content-Type":"text/plain"})[0],415)
        self.assertEqual(self.call(self.a,grant,method="GET")[0],405)
        self.assertEqual(self.call(self.a,grant)[0],200)

    def test_same_grant_concurrent_exactly_one_effect(self):
        grant=self.approve()
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda _:self.call(self.a,grant)[0],range(8)))
        self.assertEqual(results.count(200),1)
        self.assertEqual(results.count(403),7)
        self.assertEqual(self.broker.read_state(Scope("fictional-a","task-1"),"counter"),1)

    def test_rate_limit_and_metadata_only(self):
        self.gateway.requests_per_minute=2
        grant=self.approve()
        self.assertEqual(self.call(self.a,grant)[0],200)
        self.assertEqual(self.call(self.a,grant)[0],403)
        self.assertEqual(self.call(self.a,grant)[0],429)
        self.clock.advance_seconds(60)
        another=self.approve()
        payload={"grant":another,"tool":"counter.add","arguments":self.args,"request_id":"req-2"}
        self.assertEqual(self.call(self.a,payload=payload)[0],200)
        encoded=json.dumps(self.broker.audit_events())
        for marker in (grant,another,self.a,"fictional-a","task-1","req-2"):
            self.assertNotIn(marker,encoded)

if __name__=="__main__":
    unittest.main()
