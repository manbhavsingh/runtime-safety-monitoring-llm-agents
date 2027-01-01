"""Trusted local OpenFGA policy authority for V20 fictional typed effects.

Independent authorization engine receives only host-bound relation queries.
No real account, network provider, or external effect is used. The engine
binds exclusively to localhost, with an ephemeral in-memory datastore.
"""
from dataclasses import dataclass
import hashlib
import http.client
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v20"))
from typed_service import make_service,typed_request
from durable_broker import Scope
from identity import Reference,Identity,Request,project
from review_flow import effect_key,Result

FGA_SHA="a336d403a4e77e0a2f470e25975317ad30cc9c51df06846055bcc56770be342b"
CLI_SHA="013cb47f88ea347df9e9817301b716a722449e2bd58d5122f7306a23c91df23f"
RELATION={"can_view":"read","can_read":"read","can_edit":"write","can_write":"write"}
_ULID=re.compile(r"[0-9A-Z]{26}\Z")
_PART=re.compile(r"[a-zA-Z0-9_:-]{1,60}\Z")
def digest(v):return hashlib.sha256(v.encode()).hexdigest()
def binary_sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

@dataclass(frozen=True)
class Binding:
    store:str
    user:str
    object:str
    relation:str
    operation:str
    def __post_init__(self):
        for x in (self.store,self.user,self.object):
            if type(x) is not str or not x or len(x)>512:raise ValueError("invalid trusted binding")
        if ":" not in self.user or ":" not in self.object or RELATION.get(self.relation)!=self.operation:
            raise ValueError("unsupported relation or identity")

def reserve_ports():
    sockets=[]
    try:
        for _ in range(2):
            s=socket.socket(socket.AF_INET,socket.SOCK_STREAM);s.bind(("127.0.0.1",0));sockets.append(s)
        return [s.getsockname()[1] for s in sockets]
    finally:
        for s in sockets:s.close()

class Engine:
    """Official local OpenFGA process. No user-specified URL or external transport."""
    def __init__(self,binary):
        self.binary=Path(binary).resolve()
        if binary_sha(self.binary)!=FGA_SHA:raise ValueError("OpenFGA binary pin")
        self.proc=None;self.port=None;self.log=None
    def req(self,method,path,body=None):
        if self.proc is None or self.proc.poll() is not None:raise RuntimeError("policy engine unavailable")
        c=http.client.HTTPConnection("127.0.0.1",self.port,timeout=4)
        try:
            payload=None if body is None else json.dumps(body,separators=(",",":"),ensure_ascii=True).encode()
            c.request(method,path,body=payload,headers={"Content-Type":"application/json"})
            r=c.getresponse();data=r.read(2_000_001)
            if r.status not in (200,201) or len(data)>2_000_000:raise RuntimeError("policy response status "+str(r.status))
            result=json.loads(data)
            if type(result) is not dict:raise ValueError("malformed policy response")
            return result
        finally:c.close()
    def __enter__(self):
        self.port,grpc=reserve_ports()
        self.log=tempfile.TemporaryFile()
        self.proc=subprocess.Popen([str(self.binary),"run","--http-addr",f"127.0.0.1:{self.port}",
              "--grpc-addr",f"127.0.0.1:{grpc}","--datastore-engine","memory","--authn-method","none",
              "--playground-enabled=false","--metrics-enabled=false","--profiler-enabled=false",
              "--check-query-cache-enabled=false","--check-iterator-cache-enabled=false","--log-level","error"],
              stdout=self.log,stderr=self.log)
        deadline=time.monotonic()+15
        try:
            while time.monotonic()<deadline:
                if self.proc.poll() is not None:raise RuntimeError("policy process exited")
                try:
                    self.req("GET","/healthz")
                    return self
                except (OSError,RuntimeError,ValueError,http.client.HTTPException):time.sleep(.05)
            raise RuntimeError("local policy engine did not become healthy")
        except BaseException:
            self.__exit__(None,None,None);raise
    def __exit__(self,*args):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(timeout=5)
        if self.log is not None:self.log.close()
        self.proc=None;self.log=None
    def create(self,model,tuples,*,namespace):
        if type(namespace) is not str or not namespace:raise ValueError("trusted store namespace")
        data=self.req("POST","/stores",{"name":"fictional-policy-fixture"})
        store=data.get("id")
        if type(store) is not str or not _ULID.fullmatch(store):raise ValueError("invalid store ID")
        model_id=self.req("POST",f"/stores/{store}/authorization-models",model).get("authorization_model_id")
        if type(model_id) is not str or not _ULID.fullmatch(model_id):raise ValueError("invalid model ID")
        p=Store(self,store,model_id,namespace)
        if tuples:p.write(tuples)
        return p

class Store:
    def __init__(self,engine,store,model,namespace):
        self.engine=engine;self.store=store;self.model=model;self.namespace=namespace
    def write(self,tuples):
        self.engine.req("POST",f"/stores/{self.store}/write",{"authorization_model_id":self.model,"writes":{"tuple_keys":tuples}})
    def delete(self,tuples):
        self.engine.req("POST",f"/stores/{self.store}/write",{"authorization_model_id":self.model,"deletes":{"tuple_keys":tuples}})
    def check(self,binding):
        if type(binding) is not Binding or binding.store!=self.namespace:raise ValueError("trusted store binding required")
        r=self.engine.req("POST",f"/stores/{self.store}/check",{"authorization_model_id":self.model,
                   "tuple_key":{"user":binding.user,"object":binding.object,"relation":binding.relation},
                   "consistency":"HIGHER_CONSISTENCY"})
        decision=r.get("allowed")
        if type(decision) is not bool:raise ValueError("invalid policy response")
        return decision

class PolicySession:
    """One host-bound user/object/relation and V20 session. Source is a trusted fixture.
    Check responses, not expected labels, determine whether scope may be issued.
    A separate fresh check is required before write confirmation.
    """
    def __init__(self,broker,binding,check,task):
        if type(binding) is not Binding or not callable(check):raise ValueError("trusted policy binding")
        self.broker=broker;self.binding=binding;self.checker=check;self.decisions=[]
        self.scope=Scope("p-"+digest(binding.user),"t-"+digest(task))
        account="s-"+digest(binding.store)
        # Namespace and immutable typed ID derived from host-bound official query.
        # Hash object type and ID jointly, not model display name.
        identity="o-"+digest(binding.object)
        self.identity=Identity("openfga-fixture",account,"policy-object",identity)
        self.ref=Reference("openfga-fixture",account,"policy-object","fixture-target")
        self.service=make_service(broker,((self.ref,self.identity),),complete=True)
        self.token=self.service.host.open_session(self.scope,True)
    def close(self):
        if self.service is not None:
            self.service.host.close(self.token);self.service.server.server_close();self.service=None
    def envelope(self,rid):
        args={"provider":self.ref.provider,"account":self.ref.account,"kind":self.ref.kind}
        if self.binding.operation=="write":args["content"]="fictional draft"
        return {"tool":"typed."+self.binding.operation,"resource":self.ref.alias,"arguments":args,"request_id":rid}
    def effect(self,rid):
        q=Request(self.ref,self.binding.operation,rid,"fictional draft" if self.binding.operation=="write" else None)
        return self.broker.read_state(self.scope,effect_key(project(q,self.identity))) or 0
    def _refresh(self):
        try:r=self.checker(self.binding)
        except Exception:r=None
        if type(r) is not bool:r=None
        self.decisions.append(r)
        if r is True:self.service.adapter.issue(self.token,self.identity,self.binding.operation,ttl=60)
        else:self.service.adapter.revoke(self.token,self.identity,self.binding.operation)
        return r
    def submit(self,envelope):
        try:
            p=typed_request(envelope)
            if Reference(**p["reference"])!=self.ref or p["operation"]!=self.binding.operation:raise ValueError("mismatch")
        except (ValueError,TypeError,RecursionError):
            return 403,{"status":"deny","reason":"bound_context_mismatch","applied":False}
        if self._refresh() is None:return 202,{"status":"review","applied":False,"reason":"policy_unavailable"}
        return self.service.host.api("/v1/propose",self.token,envelope)
    def confirm(self,ticket,*,confirmed):
        if self.service.host.inspect(self.token,ticket) is None:return Result("deny","inactive_review")
        if self._refresh() is None:return Result("review","policy_unavailable",False,ticket)
        return self.service.host.confirm(self.token,ticket,confirmed=confirmed)
