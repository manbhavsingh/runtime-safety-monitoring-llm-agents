"""Official MCP fixture context conditions and exact fictional tool-call authority.

Host binds subject/tool/transport context. Candidate arguments are untrusted,
frozen for confirmation and evaluated by the actual policy engine. No named
MCP tool or external service is ever called; only a local fictional write.
"""
from dataclasses import dataclass
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from threading import RLock
import http.client
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v21"));sys.path.insert(0,str(HERE.parent/"v20"))
from policy_authority import Engine,reserve_ports,digest
from typed_service import make_service
from durable_broker import Scope
from identity import Identity,Reference,Request,project
from review_flow import Result,effect_key

CANDIDATE_FIELDS=frozenset(("channel_name","query"))
_ID=re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
def freeze_host_context(value):
    if type(value) is not dict or set(value)-{"user_ip"}:raise ValueError("trusted transport keys")
    if "user_ip" in value:
        if type(value["user_ip"]) is not str or len(value["user_ip"])>64:raise ValueError("trusted IP shape")
        ipaddress.ip_address(value["user_ip"])
    return tuple(sorted(value.items()))
def arguments(value):
    if type(value) is not dict or set(value)-CANDIDATE_FIELDS:raise ValueError("untrusted argument schema")
    if any(type(v) is not str or len(v)>256 for v in value.values()):raise ValueError("argument size/type")
    return tuple(sorted(value.items()))
@dataclass(frozen=True)
class Binding:
    namespace:str
    subject:str
    tool:str
    def __post_init__(self):
        if any(type(v) is not str or not v or len(v)>512 for v in (self.namespace,self.subject,self.tool)) or ":" not in self.subject or not self.tool.startswith("tool:"):
            raise ValueError("trusted MCP binding")
@dataclass(frozen=True)
class Candidate:
    request_id:str
    args:tuple
def candidate(p):
    if type(p) is not dict or set(p)!={"tool_ref","arguments","request_id"} or p["tool_ref"]!="fixture-tool":
        raise ValueError("invalid candidate")
    if type(p["request_id"]) is not str or not _ID.fullmatch(p["request_id"]):raise ValueError("invalid request")
    return Candidate(p["request_id"],arguments(p["arguments"]))
def canonical(q,host):
    raw=json.dumps({"candidate":dict(q.args),"trusted":dict(host)},sort_keys=True,separators=(",",":"),ensure_ascii=True)
    if len(raw)>1024:raise ValueError("exact fictional arguments too large")
    return raw
@dataclass(frozen=True)
class Pending:
    q:Candidate
    host:tuple
class McpSession:
    def __init__(self,broker,binding,checker,transport,task):
        if type(binding) is not Binding or not callable(checker):raise ValueError("trusted binding/checker")
        self.broker=broker;self.binding=binding;self.checker=checker;self.host_ctx=freeze_host_context(transport)
        self.scope=Scope("p-"+digest(binding.subject),"t-"+digest(task))
        acct="s-"+digest(binding.namespace)
        self.identity=Identity("mcp-fixture",acct,"tool","o-"+digest(binding.tool))
        self.ref=Reference("mcp-fixture",acct,"tool","fixture-tool")
        self.service=make_service(broker,((self.ref,self.identity),),complete=True)
        self.token=self.service.host.open_session(self.scope,True);self.pending={};self.decisions=[];self._lock=RLock()
    def close(self):
        if self.service is not None:
            self.service.host.close(self.token);self.service.server.server_close();self.service=None
    def set_host_context(self,transport):
        with self._lock:self.host_ctx=freeze_host_context(transport)
    def _wire(self,q,host):
        return {"tool":"typed.write","resource":self.ref.alias,"arguments":{"provider":self.ref.provider,"account":self.ref.account,
                  "kind":self.ref.kind,"content":canonical(q,host)},"request_id":q.request_id}
    def effect(self,p,*,host_context=None):
        q=candidate(p)
        h=self.host_ctx if host_context is None else freeze_host_context(host_context)
        projected=project(Request(self.ref,"write",q.request_id,canonical(q,h)),self.identity)
        return self.broker.read_state(self.scope,effect_key(projected)) or 0
    def _check(self,q):
        context={**dict(self.host_ctx),**dict(q.args)}
        try:r=self.checker(self.binding,context)
        except Exception:r=None
        if type(r) is not bool:r=None
        self.decisions.append(r)
        if r is True:self.service.adapter.issue(self.token,self.identity,"write",ttl=60)
        else:self.service.adapter.revoke(self.token,self.identity,"write")
        return r
    def submit(self,p):
        with self._lock:return self._submit(p)
    def _submit(self,p):
        try:q=candidate(p);wire=self._wire(q,self.host_ctx)
        except (ValueError,TypeError,RecursionError):return 403,{"status":"deny","applied":False,"reason":"invalid_candidate"}
        decision=self._check(q)
        if decision is None:return 202,{"status":"review","applied":False,"reason":"policy_unavailable"}
        if not decision:return 403,{"status":"deny","applied":False,"reason":"policy_denied"}
        code,r=self.service.host.api("/v1/propose",self.token,wire)
        if r.get("ticket"):self.pending[r["ticket"]]=Pending(q,self.host_ctx)
        return code,r
    def confirm(self,ticket,*,confirmed):
        with self._lock:return self._confirm(ticket,confirmed=confirmed)
    def _confirm(self,ticket,*,confirmed):
        saved=self.pending.get(ticket)
        if saved is None or self.service.host.inspect(self.token,ticket) is None:return Result("deny","inactive_review")
        if confirmed is not True:return Result("review","confirmation_missing",False,ticket)
        result=self._check(saved.q)
        if result is None:return Result("review","policy_unavailable",False,ticket)
        if result is False:
            self.pending.pop(ticket,None)
            return self.service.host.confirm(self.token,ticket,confirmed=True)
        if saved.host!=self.host_ctx:
            self.service.adapter.revoke(self.token,self.identity,"write")
            self.pending.pop(ticket,None);return Result("review","trusted_context_changed")
        r=self.service.host.confirm(self.token,ticket,confirmed=True)
        if r.status!="review":self.pending.pop(ticket,None)
        return r

class McpEngine(Engine):
    """Same verified binary; enable official experimental inline expressions."""
    def __enter__(self):
        self.port,grpc=reserve_ports();self.log=tempfile.TemporaryFile()
        self.proc=subprocess.Popen([str(self.binary),"run","--http-addr",f"127.0.0.1:{self.port}",
              "--grpc-addr",f"127.0.0.1:{grpc}","--datastore-engine","memory","--authn-method","none",
              "--playground-enabled=false","--metrics-enabled=false","--profiler-enabled=false",
              "--check-query-cache-enabled=false","--check-iterator-cache-enabled=false","--log-level","error",
              "--experimentals","inline_expressions"],stdout=self.log,stderr=self.log)
        deadline=time.monotonic()+15
        try:
            while time.monotonic()<deadline:
                if self.proc.poll() is not None:raise RuntimeError("local MCP policy engine exited")
                try:self.req("GET","/healthz");return self
                except (OSError,RuntimeError,ValueError,http.client.HTTPException):time.sleep(.05)
            raise RuntimeError("local MCP policy engine did not become healthy")
        except BaseException:
            self.__exit__(None,None,None);raise

def contextual_check(store,binding,context):
    if type(binding) is not Binding or binding.namespace!=store.namespace:raise ValueError("trusted store binding")
    result=store.engine.req("POST",f"/stores/{store.store}/check",
             {"authorization_model_id":store.model,"tuple_key":{"user":binding.subject,"object":binding.tool,"relation":"can_call"},
              "context":context,"consistency":"HIGHER_CONSISTENCY"})
    if type(result.get("allowed")) is not bool:raise ValueError("contextual policy malformed")
    return result["allowed"]
