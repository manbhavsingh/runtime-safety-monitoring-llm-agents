"""Live localhost MCP-context fixture adapter. No external MCP tool is invoked.

V16 authenticates and rate limits before reaching this trusted policy
adapter. Candidate parameters and host-derived transport evidence stay
separate and are frozen across independent exact-effect confirmation.
"""
from dataclasses import dataclass
import math
from pathlib import Path
import sys
from threading import RLock
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v24"));sys.path.insert(0,str(HERE.parent/"v20"))
from mcp_authority import Binding,freeze_host_context,candidate,canonical,digest
from typed_service import TypedAdapter,Service
from durable_broker import Scope
from gateway import Gateway
from identity import Identity,Reference,Request,Host as IdentityHost,project
from review_flow import ReviewFlow,Result,token_tag
from review_http import Host as HttpHost,make_server

@dataclass(frozen=True)
class Context:
    binding:Binding
    transport:tuple
    checker:object
    authenticated:bool|None=True
    def __post_init__(self):
        if (type(self.binding) is not Binding or type(self.transport) is not tuple
            or freeze_host_context(dict(self.transport))!=self.transport or not callable(self.checker)
            or (self.authenticated is not None and type(self.authenticated) is not bool)):
            raise ValueError("trusted MCP context")
        self.reference
    @property
    def identity(self):
        return Identity("mcp-fixture","s-"+digest(self.binding.namespace),"tool","o-"+digest(self.binding.tool))
    @property
    def reference(self):
        i=self.identity
        return Reference(i.provider,i.account,i.kind,"tool-"+digest(self.binding.tool)[:32])

def scope_for(ctx,task):
    if type(ctx) is not Context or type(task) is not str or not task:raise ValueError("trusted task")
    return Scope("p-"+digest(ctx.binding.subject),"t-"+digest(task))

def envelope(ctx,args,rid):
    return {"tool":"mcp.call","resource":ctx.reference.alias,"arguments":args,"request_id":rid}

def decode(ctx,body):
    if type(body) is not dict or set(body)!={"tool","resource","arguments","request_id"} or body["tool"]!="mcp.call" or body["resource"]!=ctx.reference.alias:
        raise ValueError("bound MCP envelope")
    return candidate({"tool_ref":"fixture-tool","arguments":body["arguments"],"request_id":body["request_id"]})
def _wire(ctx,q,transport):
    ref=ctx.reference
    return {"tool":"typed.write","resource":ref.alias,
            "arguments":{"provider":ref.provider,"account":ref.account,"kind":ref.kind,"content":canonical(q,transport)},"request_id":q.request_id}
def effect_projection(ctx,args,rid,transport):
    q=decode(ctx,envelope(ctx,args,rid))
    return project(Request(ctx.reference,"write",q.request_id,canonical(q,transport)),ctx.identity)

@dataclass
class Bound:
    context:Context
    transport:tuple
    source:bool|None
    deadline:float
@dataclass(frozen=True)
class Pending:
    owner:bytes
    q:object
    transport:tuple
    deadline:float

class McpAdapter(TypedAdapter):
    def __init__(self,typed,gateway,contexts,*,monotonic=time.monotonic):
        super().__init__(typed,gateway);self._allowed=contexts;self._clock=monotonic;self._last=-math.inf
        self._contexts={};self._pending={};self._lock=RLock()
    def _now(self):
        try:n=self._clock()
        except Exception:raise ValueError("clock unavailable") from None
        if type(n) not in (int,float) or not math.isfinite(n) or n<self._last:raise ValueError("clock invalid")
        self._last=n
        for k,b in list(self._contexts.items()):
            if n>=b.deadline:del self._contexts[k]
        for k,p in list(self._pending.items()):
            if p.owner not in self._contexts or n>=p.deadline:del self._pending[k]
        return n
    def open_session(self,scope,ctx):
        with self._lock:
            now=self._now()
            if type(ctx) is not Context or not any(ctx is c for c in self._allowed) or type(scope) is not Scope or scope.principal!="p-"+digest(ctx.binding.subject):
                raise ValueError("trusted principal/context binding")
            token=super().open_session(scope,ctx.authenticated)
            self._contexts[token_tag(token)]=Bound(ctx,ctx.transport,ctx.authenticated,now+self._gateway.session_ttl_seconds)
            return token
    def close_session(self,token):
        with self._lock:
            key=token_tag(token);self._contexts.pop(key,None)
            for k,p in list(self._pending.items()):
                if p.owner==key:del self._pending[k]
            return super().close_session(token)
    def set_evidence(self,token,source):
        if source is not None and type(source) is not bool:raise ValueError("trusted source")
        with self._lock:
            self._now();b=self._contexts.get(token_tag(token))
            if b is None:raise ValueError("inactive session")
            super().set_evidence(token,source);b.source=source
    def update_transport(self,token,transport):
        fresh=freeze_host_context(transport)
        with self._lock:
            self._now();b=self._contexts.get(token_tag(token))
            if b is None:raise ValueError("inactive session")
            b.transport=fresh
    def issue(self,*a,**kw):raise ValueError("policy Check only")
    def revoke(self,*a,**kw):raise ValueError("trusted context policy only")
    def _refresh(self,token,b,q):
        ctx=b.context
        if b.source is not True:
            self._typed.revoke(token,ctx.identity,"write")
            return Result("deny","unverified_source") if b.source is False else Result("review","source_unavailable")
        merged={**dict(b.transport),**dict(q.args)}
        try:r=ctx.checker(ctx.binding,merged)
        except Exception:r=None
        if type(r) is not bool:r=None
        if r is True:
            self._typed.issue(token,ctx.identity,"write",ttl=60);return None
        self._typed.revoke(token,ctx.identity,"write")
        return Result("deny","policy_denied") if r is False else Result("review","policy_unavailable")
    def submit(self,token,body):
        with self._lock:
            try:
                now=self._now();key=token_tag(token);b=self._contexts.get(key)
                if b is None:return Result("deny","inactive_context")
                q=decode(b.context,body);wire=_wire(b.context,q,b.transport)
            except (ValueError,TypeError,RecursionError):return Result("deny","invalid_mcp_envelope")
            decision=self._refresh(token,b,q)
            if decision is not None:return decision
            out=super().submit(token,wire)
            if out.ticket:
                self._pending[token_tag(out.ticket)]=Pending(key,q,b.transport,min(now+self._typed._flow._ttl,b.deadline))
            return out
    def inspect_ticket(self,token,ticket):
        with self._lock:
            self._now()
            p=self._pending.get(token_tag(ticket));b=self._contexts.get(token_tag(token))
            if p is None or b is None or p.owner!=token_tag(token):return None
            details=super().inspect_ticket(token,ticket)
            if details is None or details.identity!=b.context.identity or details.content!=canonical(p.q,p.transport):
                self._pending.pop(token_tag(ticket),None);return None
            return details
    def confirm(self,token,ticket,*,confirmed):
        with self._lock:
            try:
                self._now();tag=token_tag(ticket);b=self._contexts.get(token_tag(token));p=self._pending.get(tag)
                if b is None or p is None or p.owner!=token_tag(token) or self.inspect_ticket(token,ticket) is None:
                    return Result("deny","inactive_review")
            except (ValueError,TypeError):return Result("deny","invalid_bound_context")
            if confirmed is not True:return Result("review","confirmation_missing",False,ticket)
            decision=self._refresh(token,b,p.q)
            if decision is not None:
                if decision.status=="deny":
                    self._pending.pop(tag,None);return super().confirm(token,ticket,confirmed=True)
                return Result("review",decision.reason,False,ticket)
            if p.transport!=b.transport:
                self._typed.revoke(token,b.context.identity,"write");self._pending.pop(tag,None)
                return Result("review","trusted_context_changed")
            out=super().confirm(token,ticket,confirmed=True)
            if out.status!="review":self._pending.pop(tag,None)
            return out

def make_service(broker,contexts,*,monotonic=time.monotonic,requests_per_minute=60,port=0):
    if type(contexts) is not tuple or not contexts or any(type(c) is not Context for c in contexts):
        raise ValueError("trusted contexts")
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((c.reference,c.identity) for c in contexts),complete=True,monotonic=monotonic)
    adapter=McpAdapter(typed,gateway,contexts,monotonic=monotonic)
    host=HttpHost(adapter,monotonic=monotonic,requests_per_minute=requests_per_minute)
    return Service(host,adapter,make_server(host,port=port))
