"""Policy-aware local typed proposal API with trusted bound context.

Existing V16 HTTP authentication/rate limiting occurs before this adapter.
No policy/registry/confirmation/admin endpoints. Fictional effects only.
"""
from dataclasses import dataclass
import math
from pathlib import Path
import sys
from threading import RLock
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v21"))
sys.path.insert(0,str(HERE.parent/"v20"))
from typed_service import TypedAdapter,Service,typed_request
from policy_authority import Binding,digest
from durable_broker import Scope
from gateway import Gateway
from identity import Host as IdentityHost,Identity,Reference
from review_flow import ReviewFlow,Result,token_tag
from review_http import Host as HttpHost,make_server

@dataclass(frozen=True)
class Context:
    binding:Binding
    alias:str
    checker:object
    authenticated:bool|None=True
    def __post_init__(self):
        if type(self.binding) is not Binding or not callable(self.checker) or (self.authenticated is not None and type(self.authenticated) is not bool):
            raise ValueError("trusted context")
        self.reference  # enforce strict typed reference
    @property
    def identity(self):
        return Identity("openfga-fixture","s-"+digest(self.binding.store),"policy-object","o-"+digest(self.binding.object))
    @property
    def reference(self):
        i=self.identity
        return Reference(i.provider,i.account,i.kind,self.alias)

def scope_for(context,task):
    if type(context) is not Context or type(task) is not str or not task:raise ValueError("trusted task/context")
    return Scope("p-"+digest(context.binding.user),"t-"+digest(task))

def envelope(context,rid):
    ref=context.reference;op=context.binding.operation
    args={"provider":ref.provider,"account":ref.account,"kind":ref.kind}
    if op=="write":args["content"]="fictional draft"
    return {"tool":"typed."+op,"resource":ref.alias,"arguments":args,"request_id":rid}

@dataclass
class Bound:
    context:Context
    source:bool|None
    deadline:float

class PolicyAdapter(TypedAdapter):
    def __init__(self,typed,gateway,contexts,*,monotonic=time.monotonic):
        super().__init__(typed,gateway)
        self._allowed=tuple(contexts);self._contexts={};self._clock=monotonic;self._last=-math.inf;self._lock=RLock()
    def _now(self):
        try:n=self._clock()
        except Exception:raise ValueError("clock unavailable") from None
        if type(n) not in (int,float) or not math.isfinite(n) or n<self._last:raise ValueError("clock")
        self._last=n
        for k,c in list(self._contexts.items()):
            if n>=c.deadline:del self._contexts[k]
        return n
    def open_session(self,scope,context):
        with self._lock:
            now=self._now()
            if type(context) is not Context or not any(context is c for c in self._allowed) or type(scope) is not Scope or scope.principal!="p-"+digest(context.binding.user):
                raise ValueError("trusted principal/context binding")
            token=super().open_session(scope,context.authenticated)
            self._contexts[token_tag(token)]=Bound(context,context.authenticated,now+self._gateway.session_ttl_seconds)
            return token
    def close_session(self,token):
        with self._lock:
            self._contexts.pop(token_tag(token),None);return super().close_session(token)
    def set_evidence(self,token,source):
        if source is not None and type(source) is not bool:raise ValueError("trusted source required")
        with self._lock:
            self._now();b=self._contexts.get(token_tag(token))
            if b is None:raise ValueError("inactive context")
            super().set_evidence(token,source);b.source=source
    def issue(self,*args,**kwargs):raise ValueError("only current policy Check may issue capability")
    def revoke(self,*args,**kwargs):raise ValueError("revoke using trusted policy engine or close session")
    def _refresh(self,token,bound):
        source=bound.source
        if source is False:return Result("deny","unverified_source")
        if source is not True:return Result("review","source_unavailable")
        context=bound.context
        try:value=context.checker(context.binding)
        except Exception:value=None
        if type(value) is not bool:value=None
        if value is True:
            self._typed.issue(token,context.identity,context.binding.operation,ttl=60)
            return None
        self._typed.revoke(token,context.identity,context.binding.operation)
        if value is False:return Result("deny","policy_denied")
        return Result("review","policy_unavailable")
    def submit(self,token,proposal):
        with self._lock:
            try:
                self._now();b=self._contexts.get(token_tag(token))
                if b is None:return Result("deny","inactive_context")
                q=typed_request(proposal)
                if Reference(**q["reference"])!=b.context.reference or q["operation"]!=b.context.binding.operation:
                    return Result("deny","bound_context_mismatch")
            except (ValueError,TypeError,RecursionError):return Result("deny","invalid_bound_context")
            decision=self._refresh(token,b)
            if decision is not None:return decision
            return super().submit(token,proposal)
    def confirm(self,token,ticket,*,confirmed):
        with self._lock:
            try:
                self._now();b=self._contexts.get(token_tag(token))
                if b is None:return Result("deny","inactive_context")
                details=self._typed.inspect(token,ticket)
                if details is None or details.identity!=b.context.identity or details.reference!=b.context.reference or details.operation!=b.context.binding.operation:
                    return Result("deny","inactive_review")
            except (ValueError,TypeError):return Result("deny","invalid_bound_context")
            decision=self._refresh(token,b)
            if decision is not None:
                if decision.status=="deny":
                    # Explicit policy denial retired the capability; underlying
                    # typed confirm rechecks current grant and cannot apply.
                    return super().confirm(token,ticket,confirmed=confirmed)
                return Result("review",decision.reason,False,ticket)
            return super().confirm(token,ticket,confirmed=confirmed)

def make_service(broker,contexts,*,monotonic=time.monotonic,requests_per_minute=60,port=0):
    if type(contexts) is not tuple or not contexts or any(type(c) is not Context for c in contexts):
        raise ValueError("trusted contexts required")
    gateway=Gateway(broker,monotonic=monotonic)
    flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((c.reference,c.identity) for c in contexts),complete=True,monotonic=monotonic)
    adapter=PolicyAdapter(typed,gateway,contexts,monotonic=monotonic)
    host=HttpHost(adapter,monotonic=monotonic,requests_per_minute=requests_per_minute)
    return Service(host,adapter,make_server(host,port=port))
