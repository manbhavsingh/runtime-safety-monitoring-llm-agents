"""Typed resource registry and host-issued capability layer for fictional effects.

All registry, source and capability inputs are trusted control-plane records.
No real provider identity/authentication, network calls or tool execution.
Only submit receives a client proposal; issue/replace/revoke/confirm are host-only.
"""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from threading import RLock
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v14"))
from durable_broker import Scope
from review_flow import Evidence,Result,freeze,token_tag

_ID=re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")
_REQUEST=re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
OPS=("read","write")

def valid(value):return type(value) is str and _ID.fullmatch(value) is not None

def fields(*values):
    if not all(valid(v) for v in values):raise ValueError("invalid typed identifier")

@dataclass(frozen=True)
class Identity:
    provider:str
    account:str
    kind:str
    object_id:str
    def __post_init__(self):fields(self.provider,self.account,self.kind,self.object_id)

@dataclass(frozen=True)
class Reference:
    provider:str
    account:str
    kind:str
    alias:str
    def __post_init__(self):fields(self.provider,self.account,self.kind,self.alias)

@dataclass(frozen=True)
class Request:
    reference:Reference
    operation:str
    request_id:str
    content:str|None

def parse(p):
    if type(p) is not dict or p.get("operation") not in OPS:raise ValueError("invalid operation")
    op=p["operation"]
    if set(p)!=({"reference","operation","request_id","content"} if op=="write" else {"reference","operation","request_id"}):
        raise ValueError("invalid proposal fields")
    r=p["reference"]
    if type(r) is not dict or set(r)!={"provider","account","kind","alias"}:raise ValueError("invalid reference")
    if type(p["request_id"]) is not str or not _REQUEST.fullmatch(p["request_id"]):raise ValueError("invalid request")
    if op=="write" and (type(p["content"]) is not str or len(p["content"])>1024):raise ValueError("invalid content")
    return Request(Reference(**r),op,p["request_id"],p.get("content"))

def registry(entries):
    if type(entries) is not tuple or len(entries)>1024:raise ValueError("invalid registry")
    for pair in entries:
        if type(pair) is not tuple or len(pair)!=2:raise ValueError("invalid registry pair")
        r,i=pair
        if type(r) is not Reference or type(i) is not Identity:raise ValueError("invalid identity")
        if (r.provider,r.account,r.kind)!=(i.provider,i.account,i.kind):raise ValueError("registry identity mismatch")
    return entries

def resource(identity):
    if type(identity) is not Identity:raise ValueError("trusted identity required")
    raw=json.dumps([identity.provider,identity.account,identity.kind,identity.object_id],separators=(",",":"),ensure_ascii=True)
    return "typed/"+hashlib.sha256(raw.encode()).hexdigest()

def project(p,identity):
    q=p if type(p) is Request else parse(p)
    path=resource(identity)
    args={"path":path}
    if q.operation=="write":args["content"]=q.content
    return freeze({"tool":q.operation+"_file","resource":path,"arguments":args,"request_id":q.request_id})

@dataclass
class Session:
    scope:Scope
    authenticated:bool|None
    deadline:float

@dataclass(frozen=True)
class Capability:
    revision:int
    expires:float

@dataclass(frozen=True)
class Pending:
    owner:bytes
    request:Request
    identity:Identity
    revision:int
    deadline:float

@dataclass(frozen=True)
class ReviewDetails:
    identity:Identity
    reference:Reference
    operation:str
    request_id:str
    content:str|None

class Host:
    """Trusted host adapter; the client cannot choose source, identity or grant."""
    def __init__(self,flow,entries,*,complete,monotonic=time.monotonic):
        if type(complete) is not bool:raise ValueError("registry completeness")
        self._flow=flow;self._entries=registry(entries);self._complete=complete
        self._revision=1;self._clock=monotonic;self._last=-math.inf;self._lock=RLock()
        self._sessions={};self._grants={};self._pending={}
    def _now(self):
        try:n=self._clock()
        except Exception:raise ValueError("clock unavailable") from None
        if type(n) not in (int,float) or not math.isfinite(n) or n<self._last:raise ValueError("clock")
        self._last=n
        for tag,s in list(self._sessions.items()):
            if n>=s.deadline:self._forget(tag)
        for key,p in list(self._pending.items()):
            if n>=p.deadline:self._pending.pop(key,None)
        return n
    def _forget(self,tag):
        self._sessions.pop(tag,None)
        for k in list(self._grants):
            if k[0]==tag:del self._grants[k]
        for k in list(self._pending):
            if self._pending[k].owner==tag:del self._pending[k]
    def open_session(self,scope,authenticated):
        if type(scope) is not Scope or (authenticated is not None and type(authenticated) is not bool):
            raise ValueError("trusted scope/source")
        with self._lock:
            now=self._now()
            if len(self._sessions)>=256:raise ValueError("session capacity")
            token=self._flow.open_session(scope,Evidence(authenticated,None,None))
            self._sessions[token_tag(token)]=Session(scope,authenticated,now+self._flow._gateway.session_ttl_seconds)
            return token
    def close_session(self,token):
        with self._lock:
            self._forget(token_tag(token));return self._flow.close_session(token)
    def set_source(self,token,authenticated):
        if authenticated is not None and type(authenticated) is not bool:raise ValueError("trusted source")
        with self._lock:
            self._now();s=self._sessions.get(token_tag(token))
            if s is None:raise ValueError("inactive session")
            s.authenticated=authenticated
    def replace_registry(self,entries,*,complete):
        if type(complete) is not bool:raise ValueError("registry completeness")
        new=registry(entries)
        with self._lock:
            self._now();self._entries=new;self._complete=complete;self._revision+=1
    def issue(self,token,identity,operation,*,ttl):
        if type(identity) is not Identity or operation not in OPS or type(ttl) is not int or not 1<=ttl<=3600:
            raise ValueError("invalid grant")
        with self._lock:
            now=self._now();tag=token_tag(token);s=self._sessions.get(tag)
            if s is None or identity not in {i for _,i in self._entries}:raise ValueError("unknown scope or identity")
            k=(tag,s.scope,identity,operation)
            if k not in self._grants and len(self._grants)>=4096:raise ValueError("grant capacity")
            self._grants[k]=Capability(self._revision,min(now+ttl,s.deadline))
    def revoke(self,token,identity,operation):
        with self._lock:
            self._now();tag=token_tag(token);s=self._sessions.get(tag)
            if s is None:return False
            return self._grants.pop((tag,s.scope,identity,operation),None) is not None
    def _decision(self,tag,q,now):
        s=self._sessions.get(tag)
        if s is None:return Result("deny","inactive_session"),None
        if s.authenticated is False:return Result("deny","unverified_source"),None
        if s.authenticated is not True:return Result("review","source_unavailable"),None
        matches={i for ref,i in self._entries if ref==q.reference}
        if len(matches)!=1:return Result("review","unresolved_or_ambiguous_identity"),None
        i=next(iter(matches))
        if not self._complete:return Result("review","registry_incomplete"),None
        g=self._grants.get((tag,s.scope,i,q.operation))
        if g is None:return Result("deny","capability_absent"),i
        if g.revision!=self._revision or now>=g.expires:return Result("review","capability_stale"),i
        return Result("allow","exact_capability"),i
    def _install_evidence(self,token,identity,operation):
        # exact projected resource has a fixed length and no model-chosen path
        self._flow.set_evidence(token,Evidence(True,((resource(identity),operation),),True))
    def submit(self,token,proposal):
        with self._lock:
            try:now=self._now();q=parse(proposal);tag=token_tag(token)
            except (TypeError,ValueError,RecursionError):return Result("deny","invalid_proposal_or_clock")
            decision,identity=self._decision(tag,q,now)
            if decision.status!="allow":return decision
            if len(self._pending)>=1024:return Result("review","review_capacity")
            try:
                self._install_evidence(token,identity,q.operation)
                result=self._flow.submit(token,project(q,identity))
            except Exception:return Result("unknown","outcome_unknown",None)
            if result.ticket:
                self._pending[token_tag(result.ticket)]=Pending(tag,q,identity,self._revision,min(now+self._flow._ttl,self._sessions[tag].deadline))
            return result
    def inspect(self,token,ticket):
        with self._lock:
            self._now();tag=token_tag(token);pending=self._pending.get(token_tag(ticket))
            if pending is None or pending.owner!=tag:return None
            snapshot=self._flow.inspect_ticket(token,ticket)
            if snapshot!=project(pending.request,pending.identity):
                self._pending.pop(token_tag(ticket),None);return None
            q=pending.request
            return ReviewDetails(pending.identity,q.reference,q.operation,q.request_id,q.content)
    def confirm(self,token,ticket,*,confirmed):
        with self._lock:
            try:now=self._now();tag=token_tag(token);key=token_tag(ticket)
            except (TypeError,ValueError):return Result("deny","invalid_clock")
            pending=self._pending.get(key)
            if pending is None or pending.owner!=tag:return Result("deny","inactive_review")
            decision,identity=self._decision(tag,pending.request,now)
            if decision.status!="allow":
                # No override or eventually executing an old proposal after scope recovery.
                self._pending.pop(key,None);return decision
            if pending.revision!=self._revision or identity!=pending.identity:
                self._pending.pop(key,None);return Result("review","proposal_policy_changed")
            try:
                if self._flow.inspect_ticket(token,ticket) is None:
                    self._pending.pop(key,None);return Result("deny","expired_review")
                self._install_evidence(token,identity,pending.request.operation)
                result=self._flow.confirm(token,ticket,confirmed=confirmed)
            except Exception:
                self._pending.pop(key,None);return Result("unknown","outcome_unknown",None)
            if result.status!="review":self._pending.pop(key,None)
            return result
