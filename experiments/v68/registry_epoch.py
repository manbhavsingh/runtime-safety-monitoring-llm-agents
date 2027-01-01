"""Durable registry-generation fence for the exact fictional receipt boundary."""
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
import json,math,re,secrets,sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v67"))
from resolver import Resolver,ResolvedPlan,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope,encoded,digest,secrets_equal,transport_preflight
from nested import NestedPlan
from contract import Plan,Task
from pinned import PinnedBroker,make_service,mac,matching
from recovery import payload
from review_http import refusal
from review_flow import token_tag,Result
_ALIAS=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
_HEX=re.compile(r"[0-9a-f]{64}\Z")
_MAX=2**63-1
_SCHEMA=(
"""CREATE TABLE IF NOT EXISTS registry_current_v68(alias TEXT PRIMARY KEY,generation INTEGER NOT NULL CHECK(generation>0),
fingerprint TEXT NOT NULL,seal TEXT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS registry_history_v68(alias TEXT NOT NULL,generation INTEGER NOT NULL CHECK(generation>0),
fingerprint TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(alias,generation))""",
"""CREATE TABLE IF NOT EXISTS registry_bindings_v68(principal TEXT NOT NULL,task TEXT NOT NULL,alias TEXT NOT NULL,
generation INTEGER NOT NULL CHECK(generation>0),registry_fingerprint TEXT NOT NULL,inner_digest TEXT NOT NULL,
preview_digest TEXT NOT NULL,review_tag TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task),
FOREIGN KEY(principal,task) REFERENCES workflow_meta(principal,task))""")
def _hex(v):return type(v) is str and _HEX.fullmatch(v) is not None
def _alias(v):return type(v) is str and _ALIAS.fullmatch(v) is not None
def _gen(v):return type(v) is int and 1<=v<=_MAX

@dataclass(frozen=True)
class RegistryPlan:
    resolved:ResolvedPlan
    generation:int
    def __post_init__(self):
        if type(self.resolved) is not ResolvedPlan or not _gen(self.generation):raise ValueError("exact resolved generation")
    @property
    def preview(self):return {**self.resolved.preview,"registry_generation":self.generation}
    @property
    def fingerprint(self):return digest(self.preview)
    @property
    def inner(self):return self.resolved.nested.inner

class RegistryBroker(PinnedBroker):
    """One protected local DB: registry CAS and final effect share writer lock."""
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:
            for s in _SCHEMA:c.execute(s)
    def _valid_resolver(self,r):
        return type(r) is Resolver and all(x.namespace==self.namespace for _,x in r.targets)
    def _regseal(self,c,domain,alias,rev,f):
        return mac(self._secret(c),domain,encoded([self.namespace,alias,rev,f]).encode("ascii"))
    def _current(self,c,alias):
        if not _alias(alias):return None
        row=c.execute("SELECT generation,fingerprint,seal FROM registry_current_v68 WHERE alias=?",(alias,)).fetchone()
        if row is None:return None
        n,f=row["generation"],row["fingerprint"]
        if not _gen(n) or not _hex(f) or not matching(row["seal"],self._regseal(c,b"v68-current",alias,n,f)):return None
        last=c.execute("SELECT COUNT(*) AS count,MAX(generation) AS max_rev FROM registry_history_v68 WHERE alias=?",(alias,)).fetchone()
        hist=c.execute("SELECT fingerprint,seal FROM registry_history_v68 WHERE alias=? AND generation=?",(alias,n)).fetchone()
        if last is None or last["count"]!=n or last["max_rev"]!=n or hist is None or hist["fingerprint"]!=f or not matching(hist["seal"],self._regseal(c,b"v68-history",alias,n,f)):return None
        return n,f
    def registry_state(self,alias):
        try:
            with self._transaction() as c:return self._current(c,alias) if self._epoch(c) is not None else None
        except Exception:return None
    def initialize_registry(self,r):
        if not self._valid_resolver(r):return None
        with self._transaction() as c:
            e=self._epoch(c)
            if e is None or e[1]:return None
            if any(c.execute("SELECT 1 FROM "+t+" WHERE alias=? LIMIT 1",(r.alias,)).fetchone() for t in ("registry_current_v68","registry_history_v68","registry_bindings_v68")):return None
            f=r.fingerprint;c.execute("INSERT INTO registry_history_v68 VALUES(?,?,?,?)",(r.alias,1,f,self._regseal(c,b"v68-history",r.alias,1,f)))
            c.execute("INSERT INTO registry_current_v68 VALUES(?,?,?,?)",(r.alias,1,f,self._regseal(c,b"v68-current",r.alias,1,f)))
            return 1
    def rotate_registry(self,old,new,*,expected_generation):
        if not self._valid_resolver(old) or not self._valid_resolver(new) or old.alias!=new.alias or old.fingerprint==new.fingerprint or not _gen(expected_generation) or expected_generation>=_MAX:return None
        with self._transaction() as c:
            if self._epoch(c) is None or self._current(c,old.alias)!=(expected_generation,old.fingerprint):return None
            n=expected_generation+1;f=new.fingerprint
            c.execute("INSERT INTO registry_history_v68 VALUES(?,?,?,?)",(old.alias,n,f,self._regseal(c,b"v68-history",old.alias,n,f)))
            c.execute("UPDATE registry_current_v68 SET generation=?,fingerprint=?,seal=? WHERE alias=?",(n,f,self._regseal(c,b"v68-current",old.alias,n,f),old.alias))
            return n
    def register_workflow(self,w):return False
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        row=self._record(c,ids);g=self._graph(c,ids)
        if not self._valid(c,ids,row) or g is None:return None
        return mac(self._secret(c),b"v68-task",encoded([ids,row["claim_tag"],g,alias,gen,fp,inner,preview,tag]).encode("ascii"))
    def _binding(self,c,ids):
        row=c.execute("SELECT alias,generation,registry_fingerprint,inner_digest,preview_digest,review_tag,seal FROM registry_bindings_v68 WHERE principal=? AND task=?",ids).fetchone()
        if row is None or not _alias(row["alias"]) or not _gen(row["generation"]) or any(not _hex(row[k]) for k in ("registry_fingerprint","inner_digest","preview_digest","review_tag","seal")):return None
        sig=self._sig(c,ids,*[row[k] for k in ("alias","generation","registry_fingerprint","inner_digest","preview_digest","review_tag")])
        if sig is None or not matching(row["seal"],sig) or self._current(c,row["alias"])!=(row["generation"],row["registry_fingerprint"]):return None
        return row
    def _active(self,c,ids):
        # Invoked by grant issuance and by DurableBroker._denial INSIDE the
        # final BEGIN IMMEDIATE local effect transaction.
        return super()._active(c,ids) and self._binding(c,ids) is not None
    def task_status(self,t):
        basic=super().task_status(t)
        if basic!="active":return basic
        try:
            with self._transaction() as c:return "active" if self._active(c,self._scope(task_scope(t))) else "unavailable"
        except Exception:return "unavailable"
    def approved_resolved(self,p):
        if type(p) is not RegistryPlan or not self._valid_resolver(p.resolved.resolver) or self.task_status(p.inner.task)!="active":return False
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));row=self._binding(c,ids)
                return row is not None and self._active(c,ids) and row["alias"]==p.resolved.resolver.alias and row["generation"]==p.generation and matching(row["registry_fingerprint"],p.resolved.resolver.fingerprint) and matching(row["inner_digest"],p.inner.fingerprint) and matching(row["preview_digest"],p.fingerprint) and self._graph(c,ids)==p.inner.workflow.graph()
        except Exception:return False
    def active_reference(self,scope,alias,generation,registry_fp,preview_digest):
        """Current status only; no retained raw payload in terminal status."""
        try:
            with self._transaction() as c:
                ids=self._scope(scope);r=self._binding(c,ids)
                return r is not None and self._active(c,ids) and r["alias"]==alias and r["generation"]==generation and matching(r["registry_fingerprint"],registry_fp) and matching(r["preview_digest"],preview_digest)
        except Exception:return False
    def admit_resolved(self,p,*,review_digest,review_tag):
        if type(p) is not RegistryPlan or not self._valid_resolver(p.resolved.resolver) or not matching(review_digest,p.fingerprint) or not _hex(review_tag):return False
        r=p.resolved.resolver;want=(p.generation,r.fingerprint);ids=self._scope(task_scope(p.inner.task))
        with self._transaction() as c:
            if self._current(c,r.alias)!=want or c.execute("SELECT 1 FROM registry_bindings_v68 WHERE principal=? AND task=?",ids).fetchone():return False
        # Unbound workflow stays inert (_active rejects it, even after restart).
        if not super().register_workflow(p.inner.workflow):return False
        with self._transaction() as c:
            e=self._epoch(c)
            if e is None or e[1] or self._current(c,r.alias)!=want or not super()._active(c,ids) or self._graph(c,ids)!=p.inner.workflow.graph():return False
            if any(c.execute("SELECT 1 FROM "+t+" WHERE principal=? AND task=? LIMIT 1",ids).fetchone() for t in ("registry_bindings_v68","grants","simulated_state")):return False
            fields=(r.alias,p.generation,r.fingerprint,p.inner.fingerprint,review_digest,review_tag);sig=self._sig(c,ids,*fields)
            if sig is None:return False
            c.execute("INSERT INTO registry_bindings_v68 VALUES(?,?,?,?,?,?,?,?,?)",(*ids,*fields,sig))
            self._audit(c,self._secret(c),task_scope(p.inner.task),"admit_registry_generation","applied","exact_current_preview_approved")
            return True

@dataclass(frozen=True)
class Review:
    plan:RegistryPlan
    expires_at:float
    @property
    def preview(self):return self.plan.preview
    @property
    def fingerprint(self):return self.plan.fingerprint
@dataclass
class Session:
    principal:Principal
    deadline:float
    window:float
    requests:int=0
class RegistryHost:
    """Trusted full preview; actor reaches only nomination/status API."""
    def __init__(self,b,resolvers,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not RegistryBroker or type(resolvers) is not tuple or not 1<=len(resolvers)<=128 or any(not b._valid_resolver(r) for r in resolvers) or len({r.alias for r in resolvers})!=len(resolvers) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted registry host")
        self.b=b;self.resolvers={r.alias:r for r in resolvers};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self._last=-math.inf;self._lock=RLock()
    def _now(self):
        n=self.clock()
        if type(n) not in (int,float) or not math.isfinite(n) or n<self._last:raise ValueError("clock")
        self._last=n
        for k,s in list(self.sessions.items()):
            if n>=s.deadline:del self.sessions[k]
        for k,(owner,v) in list(self.pending.items()):
            if owner not in self.sessions or n>=v.expires_at:del self.pending[k]
        for k,(owner,_,_) in list(self.terminal.items()):
            if owner not in self.sessions:del self.terminal[k]
        return n
    def open_session(self,p):
        with self._lock:
            n=self._now()
            if type(p) is not Principal or p.namespace!=self.b.namespace or p.authenticated is not True or len(self.sessions)>=256:raise ValueError("trusted principal")
            tok=secrets.token_urlsafe(32);self.sessions[token_tag(tok)]=Session(p,n+self.session_ttl,n);return tok
    def close_session(self,tok):
        with self._lock:self.sessions.pop(token_tag(tok),None);self._now()
    def _entry(self,tok,ticket):
        owner=token_tag(tok);v=self.pending.get(token_tag(ticket))
        return v if owner in self.sessions and v is not None and v[0]==owner else None
    def _current(self,p):
        r=p.resolved.resolver;return self.b.registry_state(r.alias)==(p.generation,r.fingerprint)
    def inspect(self,tok,ticket):
        with self._lock:
            try:self._now();v=self._entry(tok,ticket)
            except ValueError:return None
            return v[1] if v and self._current(v[1].plan) else None
    def approve(self,tok,ticket,*,fingerprint,confirmed):
        with self._lock:
            try:self._now()
            except ValueError:return None
            e=self._entry(tok,ticket)
            if e is None:return None
            k=token_tag(ticket);del self.pending[k];owner,v=e;ok=False
            if confirmed is True and secrets_equal(fingerprint,v.fingerprint) and self._current(v.plan):
                try:ok=self.b.admit_resolved(v.plan,review_digest=v.fingerprint,review_tag=k.hex())
                except Exception:ok=False
            p=v.plan;ref=(task_scope(p.inner.task),p.resolved.resolver.alias,p.generation,p.resolved.resolver.fingerprint,p.fingerprint) if ok else None
            self.terminal[k]=(owner,"task_admitted" if ok else "review_refused_or_stale",ref)
            return v.plan if ok else None
    def api(self,path,tok,body):
        with self._lock:
            try:n=self._now()
            except ValueError:return refusal(503,"clock_unavailable",None)
            owner=token_tag(tok);s=self.sessions.get(owner)
            if s is None:return refusal(401,"unauthenticated")
            if n-s.window>=60:s.window,s.requests=n,0
            if s.requests>=60:return refusal(429,"rate_limited")
            s.requests+=1
            if path=="/v1/status":
                if type(body) is not dict or set(body)!={"ticket"}:return refusal(400,"invalid_envelope")
                k=token_tag(body["ticket"]);e=self.pending.get(k);term=self.terminal.get(k)
                if e and e[0]==owner:
                    if not self._current(e[1].plan):return refusal(409,"registry_stale")
                    return 202,{"status":"review","applied":False,"reason":"plan_review_required"}
                if term and term[0]==owner:
                    reason=term[1]
                    if reason=="task_admitted" and (term[2] is None or not self.b.active_reference(*term[2])):return refusal(409,"admission_stale_or_closed")
                    return (200 if reason=="task_admitted" else 403),{"status":"allow" if reason=="task_admitted" else "deny","applied":False,"reason":reason}
                return refusal(404,"not_found")
            if path!="/v1/propose":return refusal(404,"not_found")
            if type(body) is not dict or set(body)!={"function","arguments"} or type(body["function"]) is not str:return refusal(400,"invalid_envelope")
            r=self.resolvers.get(body["function"])
            if r is None:return refusal(403,"unregistered_function")
            state=self.b.registry_state(r.alias)
            if state is None or state[1]!=r.fingerprint:return refusal(409,"registry_stale_or_unavailable")
            v,sel,t=r.resolve(body["arguments"])
            if v.status=="clarification":return 202,{"status":"review","applied":False,"reason":"clarification_required","missing":list(v.missing)}
            if v.status=="unknown_target":return refusal(403,"unregistered_target")
            if v.status=="unavailable":return refusal(503,"schema_unavailable")
            if v.status!="valid":return refusal(400,"schema_"+v.status)
            try:
                task=Task(s.principal,"registry-"+secrets.token_hex(16),((t.resource,"write"),))
                inn=Plan(t.commitment_tool,task,encoded(t.commitments(v.raw)))
                p=RegistryPlan(ResolvedPlan(r,sel,NestedPlan(t,v.raw,inn)),state[0])
            except (ValueError,TypeError,RecursionError,OverflowError):return refusal(400,"invalid_resolved_plan")
            if len(self.pending)+len(self.terminal)>=1024:return refusal(503,"review_capacity")
            ticket=secrets.token_urlsafe(32);self.pending[token_tag(ticket)]=(owner,Review(p,min(s.deadline,n+self.review_ttl)))
            return 202,{"status":"review","applied":False,"reason":"plan_review_required","ticket":ticket}

@dataclass(frozen=True)
class EffectReview:
    plan:RegistryPlan
    ticket_digest:str
    @property
    def preview(self):return {**self.plan.preview,"stage":"fictional_receipt_confirmation","review_ticket_digest":self.ticket_digest}
    @property
    def fingerprint(self):return digest(self.preview)
class RegistryRuntime:
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not RegistryBroker or not b.approved_resolved(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current approved plan required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
    def open_session(self):
        if not self.b.approved_resolved(self.plan):raise ValueError("current plan required")
        return self.host.open_session(task_scope(self.plan.inner.task),self.plan.inner.task)
    def close(self,tok):return self.host.close(tok)
    def inspect(self,tok,ticket):
        if not self.b.approved_resolved(self.plan) or self.host.inspect(tok,ticket) is None:return None
        return EffectReview(self.plan,token_tag(ticket).hex())
    def confirm(self,tok,ticket,*,fingerprint,confirmed):
        v=self.inspect(tok,ticket)
        if v is None:return Result("deny","registry_stale_or_inactive_review")
        return self.host.confirm(tok,ticket,confirmed=confirmed is True and secrets_equal(fingerprint,v.fingerprint))
    def api(self,path,tok,body):
        if path!="/v1/propose":return self.host.api(path,tok,body)
        with self.host._lock:
            pre=transport_preflight(self.host,tok,self.host.limit)
            if pre is not None:return pre
            p=self.plan;res=p.resolved;r=res.resolver
            if self.b.approved_resolved(p) and type(body) is dict and set(body)=={"function","arguments","request_id"} and body["function"]==r.alias:
                v,s,t=r.resolve(body["arguments"])
                if v.status=="valid" and s==res.selector and t==res.nested.tool and v.raw==res.nested.raw:
                    return self.host.api(path,tok,payload(p.inner.tool.resource.alias,"write",body["request_id"],p.inner.content))
            code,result=self.host.api(path,tok,{})
            return refusal(403,"outside_current_approved_intent") if code==400 else (code,result)
