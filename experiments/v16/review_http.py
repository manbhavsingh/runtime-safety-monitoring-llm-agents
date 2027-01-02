"""Loopback-only proposal and status API. The host remains the control plane."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sys
from threading import RLock
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v14"))
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
from review_flow import Result,token_tag
from gateway import _BoundedServer,_Handler,_unique_object,_invalid_constant

MAX_BODY=8192;MAX_SESSIONS=256
STATUS={"allow":200,"review":202,"deny":403,"unknown":503}
PROPOSAL_FIELDS={"tool","resource","arguments","request_id"}

@dataclass
class Session:
    deadline:float
    window:float
    requests:int=0

@dataclass
class ReviewStatus:
    owner:bytes
    result:Result

def wire(result,*,ticket=False):
    d={"status":result.status,"applied":result.applied,"reason":result.reason}
    if ticket and result.ticket:d["ticket"]=result.ticket
    return STATUS[result.status],d

def refusal(code,reason,applied=False):
    return code,{"status":"unknown" if applied is None else "deny","applied":applied,"reason":reason}

class Host:
    """Trusted host only: open, inspect, confirm, set_evidence and close.

    The HTTP service calls api() only; this layer stores hashed tickets
    and terminal outcomes, not a user-controlled policy. The underlying
    ReviewFlow owns immutable proposals and V8 owns exact durable state.
    """
    def __init__(self,flow,*,monotonic=time.monotonic,session_ttl=3600,requests_per_minute=60,status_capacity=1024):
        if any(type(n) is not int or n<1 for n in (session_ttl,requests_per_minute,status_capacity)):
            raise ValueError("invalid bounds")
        if session_ttl>86400 or requests_per_minute>10000 or status_capacity>10000:raise ValueError("bounds")
        self.flow=flow;self.clock=monotonic
        # V14/V8 are pinned dependencies; a status cannot outlive its underlying session.
        self.ttl=min(session_ttl,flow._gateway.session_ttl_seconds)
        self.limit=requests_per_minute;self.capacity=status_capacity;self._last=-math.inf
        self.sessions={};self.statuses={};self._lock=RLock()
    def _now(self):
        now=self.clock()
        if type(now) not in (float,int) or not math.isfinite(now) or now<self._last:raise ValueError("clock")
        self._last=now
        for key,s in list(self.sessions.items()):
            if s.deadline<=now:self._forget(key)
        return now
    def _forget(self,owner):
        self.sessions.pop(owner,None)
        for k,t in list(self.statuses.items()):
            if t.owner==owner:del self.statuses[k]
    def open_session(self,scope,evidence):
        with self._lock:
            n=self._now()
            if len(self.sessions)>=MAX_SESSIONS:raise ValueError("session capacity")
            token=self.flow.open_session(scope,evidence)
            self.sessions[token_tag(token)]=Session(n+self.ttl,n)
            return token
    def set_evidence(self,token,evidence):
        with self._lock:
            self._now()
            if token_tag(token) not in self.sessions:raise ValueError("inactive")
            self.flow.set_evidence(token,evidence)
    def inspect(self,token,ticket):
        with self._lock:
            self._now();owner=token_tag(token);t=self.statuses.get(token_tag(ticket))
            if owner not in self.sessions or t is None or t.owner!=owner or t.result.status!="review":return None
            return self.flow.inspect_ticket(token,ticket)
    def confirm(self,token,ticket,*,confirmed):
        with self._lock:
            try:self._now()
            except Exception:return Result("deny","clock_unavailable")
            owner=token_tag(token);entry=self.statuses.get(token_tag(ticket))
            if owner not in self.sessions or entry is None or entry.owner!=owner:return Result("deny","inactive_review")
            if entry.result.status!="review":return entry.result
            result=self.flow.confirm(token,ticket,confirmed=confirmed)
            entry.result=result
            return result
    def close(self,token):
        with self._lock:
            self._forget(token_tag(token));return self.flow.close_session(token)
    def api(self,path,token,body):
        with self._lock:
            unknown=None if path=="/v1/status" else False
            try:n=self._now()
            except Exception:return refusal(503,"clock_unavailable",unknown)
            owner=token_tag(token);s=self.sessions.get(owner)
            if s is None:return refusal(401,"unauthenticated",unknown)
            if n-s.window>=60:s.window,s.requests=n,0
            if s.requests>=self.limit:return refusal(429,"rate_limited",unknown)
            s.requests+=1
            if path=="/v1/propose":
                if type(body) is not dict or set(body)!=PROPOSAL_FIELDS:return refusal(400,"invalid_envelope")
                if len(self.statuses)>=self.capacity:return refusal(503,"status_capacity")
                try:result=self.flow.submit(token,body)
                except Exception:return refusal(503,"outcome_unknown",None)
                if result.status=="review" and result.ticket:
                    self.statuses[token_tag(result.ticket)]=ReviewStatus(owner,result)
                return wire(result,ticket=True)
            if path=="/v1/status":
                if type(body) is not dict or set(body)!={"ticket"}:return refusal(400,"invalid_envelope",None)
                ticket=body["ticket"];entry=self.statuses.get(token_tag(ticket))
                if entry is None or entry.owner!=owner:return refusal(404,"not_found",None)
                if entry.result.status=="review":
                    try:
                        if self.flow.inspect_ticket(token,ticket) is None:
                            entry.result=Result("deny","review_expired")
                    except Exception:return refusal(503,"status_unavailable",None)
                return wire(entry.result)
            return refusal(404,"not_found")

class Handler(_Handler):
    """Reuse V8's bounded server, JSON response, generic errors and HEAD handling."""
    def _deny(self,status,reason):
        self._send(*refusal(status,reason,None if getattr(self,"path",None)=="/v1/status" else False))
    def do_POST(self):
        if self.path not in ("/v1/propose","/v1/status"):return self._deny(404,"not_found")
        auth=self.headers.get_all("Authorization") or []
        if len(auth)!=1 or not auth[0].startswith("Bearer ") or token_tag(auth[0][7:]) is None:
            return self._deny(401,"unauthenticated")
        if self.headers.get_all("Transfer-Encoding"):return self._deny(400,"unsupported_transfer_encoding")
        lengths=self.headers.get_all("Content-Length") or []
        if len(lengths)!=1 or not re.fullmatch(r"[0-9]{1,8}",lengths[0]):return self._deny(400,"invalid_content_length")
        size=int(lengths[0])
        if size>MAX_BODY:return self._deny(413,"request_too_large")
        ctype=self.headers.get_all("Content-Type") or []
        if len(ctype)!=1 or ctype[0].strip().lower()!="application/json":return self._deny(415,"unsupported_media_type")
        try:
            raw=self.rfile.read(size)
            if len(raw)!=size:raise ValueError("incomplete")
            body=json.loads(raw.decode("utf-8"),object_pairs_hook=_unique_object,parse_constant=_invalid_constant)
            if type(body) is not dict:raise ValueError("invalid envelope")
        except (OSError,UnicodeError,ValueError,RecursionError):return self._deny(400,"malformed_request")
        self._send(*self.server.gateway.api(self.path,auth[0][7:],body))

def make_server(host,*,port=0):
    if type(port) is not int or not 0<=port<=65535:raise ValueError("port")
    server=_BoundedServer(("127.0.0.1",port),host)
    server.RequestHandlerClass=Handler
    return server
