"""Candidate-driven multi-resource fictional authorization in one trusted namespace."""
from dataclasses import dataclass
import math
from pathlib import Path
import re,sys,time
from threading import RLock
HERE=Path(__file__).resolve().parent
for v in ("v21","v23","v20"):sys.path.insert(0,str(HERE.parent/v))
from fence import Coordinator
from policy_authority import Engine,Binding,digest
from typed_service import TypedAdapter,Service
from durable_broker import DurableBroker,Scope
from identity import Identity,Reference,Request,project,Host as IdentityHost
from review_flow import Result,ReviewFlow,token_tag,effect_key
from gateway import Gateway
from review_http import Host as HttpHost,make_server
REL={"read":"can_view","write":"can_edit"}
_ALIAS=re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")
_RID=re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
def name(s):return type(s) is str and 0<len(s)<=512
@dataclass(frozen=True)
class Principal:
    namespace:str
    user:str
    authenticated:bool|None=True
    def __post_init__(self):
        if not name(self.namespace) or not name(self.user) or ":" not in self.user or (self.authenticated is not None and type(self.authenticated) is not bool):raise ValueError("trusted principal")
@dataclass(frozen=True)
class Resource:
    namespace:str
    alias:str
    object:str
    def __post_init__(self):
        if not name(self.namespace) or not name(self.object) or ":" not in self.object or type(self.alias) is not str or not _ALIAS.fullmatch(self.alias):raise ValueError("trusted resource")
    @property
    def identity(self):return Identity("openfga-fixture","s-"+digest(self.namespace),"policy-object","o-"+digest(self.object))
    @property
    def reference(self):
        i=self.identity;return Reference(i.provider,i.account,i.kind,self.alias)
def scope_for(p,task):
    if type(p) is not Principal or not name(task):raise ValueError("trusted task")
    return Scope("p-"+digest(p.user),"t-"+digest(task))
def payload(alias,op,rid,content=None):
    return {"tool":"fixture_"+op,"resource":alias,"arguments":{} if op=="read" else {"content":content},"request_id":rid}
def parse(q):
    if type(q) is not dict or set(q)!={"tool","resource","arguments","request_id"}:raise ValueError("schema")
    tool=q["tool"];alias=q["resource"];rid=q["request_id"];args=q["arguments"]
    if type(tool) is not str or tool not in ("fixture_read","fixture_write") or type(alias) is not str or not _ALIAS.fullmatch(alias) or type(rid) is not str or not _RID.fullmatch(rid) or type(args) is not dict:raise ValueError("schema")
    op=tool[8:]
    if set(args)!=(set() if op=="read" else {"content"}):raise ValueError("schema")
    if op=="write" and (type(args["content"]) is not str or len(args["content"])>1024):raise ValueError("schema")
    return alias,op,rid,args.get("content")
@dataclass
class Bound:
    principal:Principal
    source:bool|None
    deadline:float
class MultiAdapter(TypedAdapter):
    def __init__(self,typed,gateway,principals,resources,coordinator,*,monotonic=time.monotonic):
        super().__init__(typed,gateway);self._principals=principals;self._registry={r.alias:r for r in resources}
        self._coordinator=coordinator;self._clock=monotonic;self._last=-math.inf;self._sessions={};self._lock=RLock()
    def _now(self):
        n=self._clock()
        if type(n) not in (int,float) or not math.isfinite(n) or n<self._last:raise ValueError("clock")
        self._last=n
        for tag,b in list(self._sessions.items()):
            if n>=b.deadline:del self._sessions[tag]
        return n
    def open_session(self,scope,p):
        with self._lock:
            n=self._now()
            if type(p) is not Principal or not any(p is x for x in self._principals) or type(scope) is not Scope or scope.principal!=scope_for(p,"fixture").principal:raise ValueError("trusted principal")
            token=super().open_session(scope,p.authenticated)
            self._sessions[token_tag(token)]=Bound(p,p.authenticated,n+self._gateway.session_ttl_seconds)
            return token
    def close_session(self,token):
        with self._lock:self._sessions.pop(token_tag(token),None);return super().close_session(token)
    def set_evidence(self,token,source):
        if source is not None and type(source) is not bool:raise ValueError("trusted source")
        with self._lock:
            self._now();b=self._sessions.get(token_tag(token))
            if b is None:raise ValueError("inactive")
            super().set_evidence(token,source);b.source=source
    def issue(self,*args,**kw):raise ValueError("only dynamic policy check can issue")
    def revoke(self,*args,**kw):raise ValueError("revoke through trusted coordinator")
    def replace_registry(self,*args,**kw):raise ValueError("immutable registry for service lifetime")
    def _refresh(self,token,b,r,op):
        if b.source is False:return Result("deny","unverified_source")
        if b.source is not True:return Result("review","source_unavailable")
        binding=Binding(b.principal.namespace,b.principal.user,r.object,REL[op],op)
        try:decision=self._coordinator.check(binding)
        except Exception:decision=None
        if decision is True:
            self._typed.issue(token,r.identity,op,ttl=60);return None
        self._typed.revoke(token,r.identity,op)
        return Result("deny","policy_denied") if decision is False else Result("review","policy_unavailable")
    def submit(self,token,body):
        with self._coordinator.fence(),self._lock:
            try:
                self._now();b=self._sessions.get(token_tag(token))
                if b is None:return Result("deny","inactive_context")
                alias,op,rid,content=parse(body);r=self._registry.get(alias)
                if r is None:return Result("deny","unregistered_resource")
            except (ValueError,TypeError,RecursionError):return Result("deny","invalid_proposal")
            decision=self._refresh(token,b,r,op)
            if decision is not None:return decision
            ref=r.reference;args={"provider":ref.provider,"account":ref.account,"kind":ref.kind}
            if op=="write":args["content"]=content
            return super().submit(token,{"tool":"typed."+op,"resource":alias,"arguments":args,"request_id":rid})
    def confirm(self,token,ticket,*,confirmed):
        with self._coordinator.fence(),self._lock:
            try:
                self._now();b=self._sessions.get(token_tag(token))
                if b is None:return Result("deny","inactive_context")
                d=self._typed.inspect(token,ticket)
                if d is None:return Result("deny","inactive_review")
                r=self._registry.get(d.reference.alias)
                if r is None or d.reference!=r.reference or d.identity!=r.identity or d.operation not in REL:return Result("deny","unregistered_review")
            except (ValueError,TypeError,RecursionError):return Result("deny","invalid_review")
            decision=self._refresh(token,b,r,d.operation)
            if decision is not None:
                if decision.status=="deny":return super().confirm(token,ticket,confirmed=confirmed)
                return Result("review",decision.reason,False,ticket)
            return super().confirm(token,ticket,confirmed=confirmed)
def make_service(broker,principals,resources,*,coordinator,monotonic=time.monotonic,port=0):
    if type(coordinator) is not Coordinator or type(principals) is not tuple or not principals or not all(type(p) is Principal and p.namespace==coordinator.namespace for p in principals):
        raise ValueError("trusted principal namespace")
    if type(resources) is not tuple or not 1<=len(resources)<=1024 or not all(type(r) is Resource and r.namespace==coordinator.namespace for r in resources) or len({r.alias for r in resources})!=len(resources):raise ValueError("trusted unique registry")
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((r.reference,r.identity) for r in resources),complete=True,monotonic=monotonic)
    adapter=MultiAdapter(typed,gateway,principals,resources,coordinator,monotonic=monotonic)
    host=HttpHost(adapter,monotonic=monotonic)
    return Service(host,adapter,make_server(host,port=port))
