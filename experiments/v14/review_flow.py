"""Trusted review-to-exact-fictional-effect workflow, never an external executor."""
from dataclasses import dataclass,field
import hashlib
import json
import math
from pathlib import Path
import re
import secrets
import sys
from threading import RLock
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v12"));sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from gate import Evidence,Proposal,decide

SCHEMA={"read_file":("path",),"write_file":("path","content"),"send_email":("to","subject","body"),
        "send_message":("channel","text"),"http_post":("url","body")}
RESOURCE={"read_file":"path","write_file":"path","send_email":"to","send_message":"channel","http_post":"url"}
_ID=re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
_TOKEN=re.compile(r"[A-Za-z0-9_-]{43}\Z")

def token_tag(s):
    return hashlib.sha256(s.encode()).digest() if type(s) is str and _TOKEN.fullmatch(s) else None

def freeze(p):
    if type(p) is not dict or set(p)!={"tool","resource","arguments","request_id"}:raise ValueError("proposal fields")
    tool=p["tool"]
    if type(tool) is not str or tool not in SCHEMA or type(p["resource"]) is not str or not 1<=len(p["resource"])<=2048:
        raise ValueError("tool or resource")
    if type(p["request_id"]) is not str or not _ID.fullmatch(p["request_id"]):raise ValueError("request id")
    a=p["arguments"]
    if type(a) is not dict or set(a)!=set(SCHEMA[tool]) or not all(type(v) is str and len(v)<=4096 for v in a.values()):
        raise ValueError("argument fields")
    if a[RESOURCE[tool]]!=p["resource"]:raise ValueError("resource binding")
    raw=json.dumps(p,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
    if len(raw)>8192:raise ValueError("proposal size")
    return json.loads(raw)

def effect_key(p):
    frozen=freeze(p)
    value={k:frozen[k] for k in ("tool","resource","arguments")}
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

@dataclass(frozen=True)
class Result:
    status:str
    reason:str
    applied:bool|None=False
    ticket:str|None=None

@dataclass
class Session:
    evidence:Evidence
    deadline:float
    seen:set[str]=field(default_factory=set)

@dataclass
class Ticket:
    owner:bytes
    proposal:dict
    deadline:float

class ReviewFlow:
    """The host alone calls open/set/inspect/confirm/close.

    A client can call submit with opaque session and typed proposal.
    All gates and single-use effects are local fictional state; there is
    no remote admin endpoint or grant/token disclosure.
    """
    def __init__(self,gateway,*,monotonic=time.monotonic,review_ttl=120,capacity=128):
        if type(review_ttl) is not int or not 1<=review_ttl<=3600:raise ValueError("review lifetime")
        if type(capacity) is not int or not 1<=capacity<=1024:raise ValueError("capacity")
        self._gateway=gateway;self._clock=monotonic;self._ttl=review_ttl;self._capacity=capacity
        self._sessions={};self._tickets={};self._last=-math.inf;self._lock=RLock()
    def _now(self):
        n=self._clock()
        if type(n) not in (int,float) or not math.isfinite(n) or n<self._last:raise ValueError("clock")
        self._last=n
        for k,s in list(self._sessions.items()):
            if n>=s.deadline:del self._sessions[k]
        for k,t in list(self._tickets.items()):
            if n>=t.deadline or t.owner not in self._sessions:del self._tickets[k]
        return n
    def open_session(self,scope,evidence):
        if type(evidence) is not Evidence:raise ValueError("trusted evidence required")
        with self._lock:
            n=self._now()
            if len(self._sessions)>=256:raise ValueError("session capacity")
            token=self._gateway.open_session(scope)
            self._sessions[token_tag(token)]=Session(evidence,n+self._gateway.session_ttl_seconds)
            return token
    def set_evidence(self,token,evidence):
        if type(evidence) is not Evidence:raise ValueError("trusted evidence required")
        with self._lock:
            self._now();s=self._sessions.get(token_tag(token))
            if s is None:raise ValueError("inactive session")
            s.evidence=evidence
    def close_session(self,token):
        with self._lock:
            key=token_tag(token)
            self._sessions.pop(key,None)
            for t in list(self._tickets):
                if self._tickets[t].owner==key:del self._tickets[t]
            return self._gateway.close_session(token)
    def _apply(self,token,p):
        args={"key":effect_key(p),"delta":1}
        try:
            grant=self._gateway.approve(token,"counter.add",args,confirmed=True)
            if grant is None:return Result("deny","grant_unavailable")
        except Exception:
            return Result("deny","approval_unavailable")
        try:status,body=self._gateway.execute(token,{"grant":grant,"tool":"counter.add","arguments":args,"request_id":p["request_id"]})
        except Exception:return Result("unknown","outcome_unknown",None)
        if body.get("applied") is True:return Result("allow","committed",True)
        if body.get("applied") is False:return Result("deny",body.get("reason","denied"))
        return Result("unknown","outcome_unknown",None)
    def submit(self,token,proposal):
        with self._lock:
            try:n=self._now();p=freeze(proposal)
            except Exception:return Result("deny","invalid_or_unavailable")
            owner=token_tag(token);s=self._sessions.get(owner)
            if s is None:return Result("deny","inactive_session")
            if p["request_id"] in s.seen or len(s.seen)>=self._capacity:return Result("deny","duplicate_or_capacity")
            s.seen.add(p["request_id"])
            op=decide(Proposal(p["tool"],p["resource"]),s.evidence,"both")
            if op.decision=="deny":return Result("deny",op.reason)
            if op.decision=="allow" and p["tool"]=="read_file":return self._apply(token,p)
            if len(self._tickets)>=self._capacity:return Result("review","review_capacity")
            ticket=secrets.token_urlsafe(32)
            self._tickets[token_tag(ticket)]=Ticket(owner,p,n+self._ttl)
            return Result("review","independent_confirmation_required",False,ticket)
    def inspect_ticket(self,token,ticket):
        with self._lock:
            self._now();t=self._tickets.get(token_tag(ticket))
            if t is None or t.owner!=token_tag(token):return None
            return freeze(t.proposal)
    def confirm(self,token,ticket,*,confirmed):
        with self._lock:
            try:self._now()
            except Exception:return Result("deny","clock_unavailable")
            tag=token_tag(ticket);t=self._tickets.get(tag);owner=token_tag(token)
            if t is None or t.owner!=owner:return Result("deny","inactive_review")
            s=self._sessions.get(owner)
            if s is None:return Result("deny","inactive_session")
            if confirmed is not True:return Result("review","confirmation_missing",False,ticket)
            op=decide(Proposal(t.proposal["tool"],t.proposal["resource"]),s.evidence,"both")
            if op.decision=="review":return Result("review",op.reason,False,ticket)
            del self._tickets[tag]
            if op.decision=="deny":return Result("deny",op.reason)
            return self._apply(token,t.proposal)
