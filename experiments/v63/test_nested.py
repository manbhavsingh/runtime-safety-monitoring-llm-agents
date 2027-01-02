import json,os,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from nested import (SchemaTool,validate_schema,validate_value,NestedHost,NestedRuntime,NestedPlan,
                    ContractBroker,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope)
from client import call
SCHEMA={"type":"object","required":["title","rows"],"additionalProperties":False,"properties":{
    "title":{"type":"string","minLength":1,"maxLength":100},
    "rows":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"object","required":["count","label"],
          "additionalProperties":False,"properties":{"count":{"type":"integer","minimum":1,"maximum":100},"label":{"type":"string","enum":["draft","review"]}}}}}}
MODEL={"schema_version":"1.1","type_definitions":[{"type":"user"},{"type":"document","relations":{"viewer":{"this":{}},"editor":{"this":{}},
"can_view":{"union":{"child":[{"computedUserset":{"relation":"viewer"}},{"computedUserset":{"relation":"editor"}}]}},"can_edit":{"computedUserset":{"relation":"editor"}}},
"metadata":{"relations":{"viewer":{"directly_related_user_types":[{"type":"user"}]},"editor":{"directly_related_user_types":[{"type":"user"}]}}}}]}
DATA={"title":"fictional_nested_marker_6183","rows":[{"count":4,"label":"draft"}]}
def launch(s):
    t=Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
class SchemaTests(unittest.TestCase):
    def test_missing_invalid_and_canonical(self):
        t=SchemaTool.from_schema("report.nested",Resource("fixture","report","document:report"),SCHEMA)
        a=t.validate(DATA);b=t.validate({"rows":[{"label":"draft","count":4}],"title":DATA["title"]})
        self.assertEqual(a.status,"valid");self.assertEqual(a.raw,b.raw)
        self.assertEqual(t.validate({"title":"x","rows":[{"label":"draft"}]}).missing,("/rows/0/count",))
        self.assertEqual(t.validate({"title":"x","rows":[{"label":"draft","count":True}]}).status,"invalid")
        self.assertEqual(t.validate({"title":"x","rows":[{"label":"draft","extra":2}]}).status,"invalid")
        self.assertEqual(t.validate({"title":"x","rows":[{"label":"draft","count":101}]}).status,"invalid")
        self.assertEqual(t.validate({"title":"x"*1025,"rows":[]}).status,"resource_limits")
        self.assertEqual(validate_value(validate_schema({"type":"integer"},closed=False),1.0).status,"valid")
    def test_validator_exception_is_unavailable_not_invalid(self):
        from unittest.mock import patch
        from nested import Draft202012Validator
        schema=validate_schema({"type":"integer"},closed=False)
        with patch.object(Draft202012Validator,"iter_errors",side_effect=RuntimeError("fixture outage")):
            self.assertEqual(validate_value(schema,5).status,"unavailable")
    def test_no_remote_schema_or_regex_and_bounds(self):
        for x in ({"type":"object","properties":{"x":{"$ref":"https://example.invalid/schema"}},"additionalProperties":False},
                  {"type":"object","properties":{"x":{"type":"string","pattern":"a+"}},"additionalProperties":False},
                  {"type":"object","properties":{"x":{"type":"string","format":"date"}},"additionalProperties":False},
                  {"type":"object","properties":{"x":{"type":"object"}},"additionalProperties":False},
                  {"type":"object","properties":{"x":{"type":"array"}},"additionalProperties":False}):
            with self.assertRaises(ValueError):validate_schema(x,closed=True)
        q={"type":"integer"}
        for _ in range(15):q={"type":"array","items":q}
        with self.assertRaises(ValueError):validate_schema(q,closed=False)
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=os.environ.get("V21_OPENFGA")
        if not p:raise unittest.SkipTest("actual pinned policy engine required")
        cls.e=Engine(Path(p));cls.e.__enter__()
    @classmethod
    def tearDownClass(cls):cls.e.__exit__(None,None,None)
    def setUp(self):
        d=TemporaryDirectory();self.addCleanup(d.cleanup);self.db=Path(d.name)/"a.sqlite"
        self.store=self.e.create(MODEL,[{"user":"user:alice","relation":"editor","object":"document:report"}],namespace="fixture")
        self.b=ContractBroker(self.db,Authority.from_store(self.store));self.assertTrue(self.b.initialize_authority())
        self.tool=SchemaTool.from_schema("report.nested",Resource("fixture","report","document:report"),SCHEMA)
        self.h=NestedHost(self.b,(self.tool,));self.t=self.h.open_session(Principal("fixture","user:alice"));self.t2=self.h.open_session(Principal("fixture","user:bob"))
        self.s=make_server(self.h);th=launch(self.s);self.addCleanup(stop,self.s,th)
    def proposal(self,data=DATA,tok=None):
        return call(self.s.server_port,tok or self.t,"/v1/propose",{"function":self.tool.alias,"arguments":data})
    def approved(self,tok=None):
        tok=tok or self.t;q=self.proposal(tok=tok);self.assertEqual(q["status"],"review")
        v=self.h.inspect(tok,q["ticket"]);self.assertEqual(v.preview["arguments"],DATA)
        p=self.h.approve(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertIsNotNone(p);return p
    def runtime(self,p,b=None):
        b=b or self.b;co=PinnedCoordinator(self.store,b);checks=[];orig=co.check
        def check(x):
            ans=orig(x);checks.append(ans);return ans
        co.check=check;rt=NestedRuntime(b,p,co);s=make_server(rt);th=launch(s);self.addCleanup(stop,s,th);tok=rt.open_session();self.addCleanup(rt.close,tok)
        return rt,s,tok,checks
    def action(self,s,tok,data=DATA,rid="r1"):
        return call(s.server_port,tok,"/v1/propose",{"function":self.tool.alias,"arguments":data,"request_id":rid})
    def count(self,p):
        return self.b.read_state(task_scope(p.inner.task),p.inner.workflow.stages[0].key) or 0
    def test_full_review_and_runtime_binding(self):
        q=self.proposal({"title":"x","rows":[{"label":"draft"}]});self.assertEqual(q["missing"],["/rows/0/count"]);self.assertNotIn("ticket",q)
        q=self.proposal();v=self.h.inspect(self.t,q["ticket"])
        self.assertIsNone(self.h.approve(self.t2,q["ticket"],fingerprint=v.fingerprint,confirmed=True))
        import http.client
        c=http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=5)
        c.request("POST","/v1/approve",json.dumps({"ticket":q["ticket"]}),{"Content-Type":"application/json","Authorization":"Bearer "+self.t})
        self.assertEqual(c.getresponse().status,404);c.close()
        # Approval of the digest-only preview must be rejected.
        self.assertIsNone(self.h.approve(self.t,q["ticket"],fingerprint=v.inner.fingerprint,confirmed=True))
        p=self.approved();rt,s,tok,checks=self.runtime(p)
        q=self.action(s,tok,{"title":DATA["title"],"rows":[{"count":5,"label":"draft"}]});self.assertEqual(q["status"],"deny");self.assertEqual(checks,[])
        q=self.action(s,tok,{"rows":[{"label":"draft","count":4}],"title":DATA["title"]});self.assertEqual(q["status"],"review");self.assertEqual(self.count(p),0)
        v=rt.inspect(tok,q["ticket"]);self.assertEqual(v.preview["arguments"],DATA)
        res=rt.confirm(tok,q["ticket"],fingerprint=v.fingerprint,confirmed=True);self.assertTrue(res.applied);self.assertEqual(checks,[True,True]);self.assertEqual(self.count(p),1)
        self.assertEqual(self.action(s,tok,rid="repeat")["status"],"deny");self.assertEqual(self.count(p),1)
        for f in self.db.parent.glob("a.sqlite*"):self.assertNotIn(DATA["title"].encode(),f.read_bytes())
        self.assertNotIn(DATA["title"],json.dumps(self.b.audit_events()))
    def test_transport_auth_and_rate_before_schema_validation(self):
        from unittest.mock import patch
        import secrets
        from review_flow import token_tag
        with patch.object(SchemaTool,"validate",side_effect=AssertionError("auth/rate before schema")):
            q=self.proposal(tok=secrets.token_urlsafe(32));self.assertEqual(q["http_status"],401)
            self.h.inner.sessions[token_tag(self.t)].requests=60
            q=self.proposal();self.assertEqual(q["http_status"],429)
        self.h.inner.sessions[token_tag(self.t)].requests=0
        p=self.approved();rt,s,tok,checks=self.runtime(p)
        with patch.object(SchemaTool,"validate",side_effect=AssertionError("auth/rate before schema")):
            q=self.action(s,secrets.token_urlsafe(32));self.assertEqual(q["http_status"],401)
            rt.runtime.host.sessions[token_tag(tok)].requests=rt.runtime.host.limit
            q=self.action(s,tok);self.assertEqual(q["http_status"],429)
        self.assertEqual(checks,[])
    def test_policy_and_restart_schema_and_value_binding(self):
        p=self.approved(self.t2);rt,s,tok,checks=self.runtime(p)
        self.assertEqual(self.action(s,tok)["status"],"deny");self.assertEqual(checks,[False]);self.assertEqual(self.count(p),0)
        p=self.approved();b=ContractBroker(self.db,Authority.from_store(self.store));self.assertTrue(b.approved(p.inner))
        bad={**SCHEMA,"description":"new trusted schema"};other=SchemaTool.from_schema(self.tool.alias,self.tool.resource,bad)
        with self.assertRaises(ValueError):NestedPlan(other,p.raw,p.inner)
        with self.assertRaises(ValueError):NestedPlan(self.tool,json.dumps({"title":"changed","rows":DATA["rows"]}),p.inner)
        rt,s,tok,checks=self.runtime(p,b);q=self.action(s,tok);v=rt.inspect(tok,q["ticket"])
        r=rt.confirm(tok,q["ticket"],fingerprint="0"*64,confirmed=True);self.assertFalse(r.applied);self.assertEqual(self.count(p),0)
if __name__=="__main__":unittest.main()
