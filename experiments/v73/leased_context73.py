"""Time-bounded host-supplied typed facts, provenance and a durable freshness fence."""
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
import json,math,re,secrets,sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v68"))
from registry_epoch import (RegistryBroker,RegistryPlan,RegistryRuntime,Resolver,ResolvedPlan,Resource,Principal,
    Authority,Engine,PinnedCoordinator,make_server,task_scope,encoded,digest,mac,matching,secrets_equal,
    _gen,_hex,_MAX,make_service)
from nested import NestedPlan,bounded
from contract import Plan,Task
from review_flow import token_tag
from review_http import refusal
_KEY=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
_SOURCE={"user_input","observed_state","revoked"}
_TABLES=(
"""CREATE TABLE IF NOT EXISTS context_fact_current_v73(subject TEXT NOT NULL,key TEXT NOT NULL,version INTEGER NOT NULL,
source TEXT NOT NULL,source_id TEXT NOT NULL,value_digest TEXT NOT NULL,available INTEGER NOT NULL CHECK(available IN(0,1)),
issued_ms INTEGER NOT NULL,expires_ms INTEGER NOT NULL,
seal TEXT NOT NULL,PRIMARY KEY(subject,key))""",
"""CREATE TABLE IF NOT EXISTS context_fact_history_v73(subject TEXT NOT NULL,key TEXT NOT NULL,version INTEGER NOT NULL,
source TEXT NOT NULL,source_id TEXT NOT NULL,value_digest TEXT NOT NULL,available INTEGER NOT NULL CHECK(available IN(0,1)),
issued_ms INTEGER NOT NULL,expires_ms INTEGER NOT NULL,
seal TEXT NOT NULL,PRIMARY KEY(subject,key,version))""",
"""CREATE TABLE IF NOT EXISTS context_bindings_v73(principal TEXT NOT NULL,task TEXT NOT NULL,contract_digest TEXT NOT NULL,
preview_digest TEXT NOT NULL,review_tag TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task),
FOREIGN KEY(principal,task) REFERENCES registry_bindings_v68(principal,task))""",
"""CREATE TABLE IF NOT EXISTS context_dependencies_v73(principal TEXT NOT NULL,task TEXT NOT NULL,field TEXT NOT NULL,
subject TEXT NOT NULL,key TEXT NOT NULL,version INTEGER NOT NULL,source TEXT NOT NULL,source_id TEXT NOT NULL,value_digest TEXT NOT NULL,issued_ms INTEGER NOT NULL,expires_ms INTEGER NOT NULL,
PRIMARY KEY(principal,task,field),FOREIGN KEY(principal,task) REFERENCES context_bindings_v73(principal,task))""",
"""CREATE TABLE IF NOT EXISTS context_clock_v73(singleton INTEGER PRIMARY KEY CHECK(singleton=1),watermark_ms INTEGER NOT NULL,seal TEXT NOT NULL)""")
def _key(x):return type(x) is str and _KEY.fullmatch(x) is not None
def _source(x):return type(x) is str and x in _SOURCE
def _principal(p):return type(p) is Principal and p.authenticated is True
def _ms(v):return type(v) is int and 0<=v<=_MAX
def _lease(a,b):return _ms(a) and _ms(b) and 0<b-a<=86400000

@dataclass(frozen=True)
class FactRef:
    principal:Principal
    key:str
    version:int
    source:str
    source_id:str
    value_digest:str
    available:bool
    issued_ms:int
    expires_ms:int
    def __post_init__(self):
        if not _principal(self.principal) or not _key(self.key) or not _gen(self.version) or not _source(self.source) or not _key(self.source_id) or not _hex(self.value_digest) or type(self.available) is not bool or self.available!=(self.source!="revoked") or not _lease(self.issued_ms,self.expires_ms):raise ValueError("trusted fact reference")
    @property
    def state(self):return self.version,self.source,self.source_id,self.value_digest,self.available,self.issued_ms,self.expires_ms
    def metadata(self):return {"key":self.key,"version":self.version,"source":self.source,"source_id":self.source_id,"value_digest":self.value_digest,"issued_ms":self.issued_ms,"expires_ms":self.expires_ms}
@dataclass(frozen=True)
class FactInput:
    ref:FactRef
    raw:str
    def __post_init__(self):
        if type(self.ref) is not FactRef or not self.ref.available or type(self.raw) is not str or bounded(json.loads(self.raw))!=self.raw or not matching(self.ref.value_digest,digest(json.loads(self.raw))):
            raise ValueError("exact trusted fact value")
    @property
    def value(self):return json.loads(self.raw)
@dataclass(frozen=True)
class FieldBinding:
    field:str
    key:str
    source:str
    source_id:str
    def __post_init__(self):
        if not _key(self.field) or not _key(self.key) or not _source(self.source) or self.source=="revoked" or not _key(self.source_id):raise ValueError("trusted field/source binding")
    def metadata(self):return [self.field,self.key,self.source,self.source_id]
@dataclass(frozen=True)
class ContextContract:
    resolver:Resolver
    fields:tuple
    def __post_init__(self):
        if type(self.resolver) is not Resolver or type(self.fields) is not tuple or not 1<=len(self.fields)<=24 or any(type(f) is not FieldBinding for f in self.fields) or len({f.field for f in self.fields})!=len(self.fields):raise ValueError("trusted field contract")
        s=self.resolver.schema.data;names={f.field for f in self.fields}
        if not set(s["required"])<=names<=set(s["properties"]):raise ValueError("explicit required fact mapping")
        object.__setattr__(self,"fields",tuple(sorted(self.fields,key=lambda f:f.field)))
    @property
    def fingerprint(self):return digest([self.resolver.fingerprint,[f.metadata() for f in self.fields]])
@dataclass(frozen=True)
class ContextPlan:
    contract:ContextContract
    registry:RegistryPlan
    facts:tuple
    def __post_init__(self):
        if type(self.contract) is not ContextContract or type(self.registry) is not RegistryPlan or self.registry.resolved.resolver!=self.contract.resolver or type(self.facts) is not tuple or len(self.facts)!=len(self.contract.fields):
            raise ValueError("exact protected context")
        args={}
        for b,pair in zip(self.contract.fields,self.facts):
            if type(pair) is not tuple or len(pair)!=2 or pair[0]!=b.field or type(pair[1]) is not FactInput:raise ValueError("field mapping")
            fi=pair[1];r=fi.ref
            if r.principal!=self.registry.inner.task.principal or (r.key,r.source,r.source_id)!=(b.key,b.source,b.source_id):raise ValueError("fact provenance")
            args[b.field]=fi.value
        if encoded(args)!=self.registry.resolved.nested.raw:raise ValueError("fact-to-plan mapping")
    @property
    def resolved(self):return self.registry.resolved
    @property
    def inner(self):return self.registry.inner
    @property
    def generation(self):return self.registry.generation
    @property
    def preview(self):return {**self.registry.preview,"context_contract_digest":self.contract.fingerprint,"provenance":{k:a.ref.metadata() for k,a in self.facts}}
    @property
    def fingerprint(self):return digest(self.preview)

class FactBroker(RegistryBroker):
    def __init__(self,*a,clock_ms=lambda:time.time_ns()//1000000,source_ttl_ms=None,**kw):
        tt=source_ttl_ms if source_ttl_ms is not None else {"user_input":900000,"observed_state":60000}
        if not callable(clock_ms) or type(tt) is not dict or set(tt)!={"user_input","observed_state"} or any(type(v) is not int or not 1<=v<=86400000 for v in tt.values()):raise ValueError("trusted clock/TTL configuration")
        self.clock_ms=clock_ms;self.source_ttl_ms=dict(tt)
        super().__init__(*a,**kw)
        with self._transaction() as c:
            for s in _TABLES:c.execute(s)
            # Initialization only in empty V73 state; losing the watermark with
            # any facts/tasks is a fail-closed condition, never reinitialize it.
            if not c.execute("SELECT 1 FROM context_clock_v73").fetchone() and not any(c.execute("SELECT 1 FROM "+t+" LIMIT 1").fetchone() for t in ("context_fact_current_v73","context_fact_history_v73","context_bindings_v73","context_dependencies_v73")):
                n=self._read_clock()
                if n is not None:c.execute("INSERT INTO context_clock_v73 VALUES(1,?,?)",(n,self._clockseal(c,n)))
    def _read_clock(self):
        try:n=self.clock_ms()
        except Exception:return None
        return n if _ms(n) else None
    def _clockseal(self,c,n):return mac(self._secret(c),b"v73-clock",encoded([self.namespace,n]).encode("ascii"))
    def _clock(self,c):
        n=self._read_clock();r=c.execute("SELECT watermark_ms,seal FROM context_clock_v73 WHERE singleton=1").fetchone()
        if n is None or r is None or not _ms(r["watermark_ms"]) or not matching(r["seal"],self._clockseal(c,r["watermark_ms"])) or n<r["watermark_ms"]:return None
        if n>r["watermark_ms"]:c.execute("UPDATE context_clock_v73 SET watermark_ms=?,seal=? WHERE singleton=1",(n,self._clockseal(c,n)))
        return n
    def _subject(self,c,p):
        if not _principal(p) or p.namespace!=self.namespace:raise ValueError("trusted fact principal")
        return mac(self._secret(c),b"v73-subject",encoded([self.namespace,p.user]).encode("ascii"))
    def _factseal(self,c,domain,subject,key,state):
        return mac(self._secret(c),domain,encoded([self.namespace,subject,key,state]).encode("ascii"))
    def _raw_fact(self,c,subject,key):
        if not _hex(subject) or not _key(key):return None
        r=c.execute("SELECT version,source,source_id,value_digest,available,issued_ms,expires_ms,seal FROM context_fact_current_v73 WHERE subject=? AND key=?",(subject,key)).fetchone()
        if r is None:return None
        if not _gen(r["version"]) or not _source(r["source"]) or not _key(r["source_id"]) or not _hex(r["value_digest"]) or r["available"] not in (0,1) or bool(r["available"])!=(r["source"]!="revoked") or not _lease(r["issued_ms"],r["expires_ms"]):return None
        state=(r["version"],r["source"],r["source_id"],r["value_digest"],bool(r["available"]),r["issued_ms"],r["expires_ms"])
        if not matching(r["seal"],self._factseal(c,b"v73-current",subject,key,state)):return None
        last=c.execute("SELECT COUNT(*) AS count,MAX(version) AS max_rev FROM context_fact_history_v73 WHERE subject=? AND key=?",(subject,key)).fetchone()
        old=c.execute("SELECT version,source,source_id,value_digest,available,issued_ms,expires_ms,seal FROM context_fact_history_v73 WHERE subject=? AND key=? AND version=?",(subject,key,state[0])).fetchone()
        if old is None or last["count"]!=state[0] or last["max_rev"]!=state[0] or tuple(old[k] for k in ("version","source","source_id","value_digest","available","issued_ms","expires_ms"))!=state or not matching(old["seal"],self._factseal(c,b"v73-history",subject,key,state)):return None
        return state
    def _current_fact(self,c,subject,key):
        now=self._clock(c);state=self._raw_fact(c,subject,key)
        if now is None or state is None or now<state[5] or now>=state[6]:return None
        return state
    def current_ref(self,p,key):
        try:
            with self._transaction() as c:
                s=self._current_fact(c,self._subject(c,p),key)
                return FactRef(p,key,*s) if s is not None and self._epoch(c) is not None else None
        except Exception:return None
    def snapshot(self,p,alias,keys):
        try:
            with self._transaction() as c:
                if self._epoch(c) is None:return None,{}
                subject=self._subject(c,p);registry=self._current(c,alias);out={}
                for k in keys:
                    x=self._current_fact(c,subject,k)
                    out[k]=FactRef(p,k,*x) if x is not None else None
                return registry,out
        except Exception:return None,{}
    def _publish(self,p,key,source,source_id,value_digest,available,expected_version):
        if not _principal(p) or p.namespace!=self.namespace or not _key(key) or not _source(source) or not _key(source_id) or not _hex(value_digest) or type(expected_version) is not int or not 0<=expected_version<_MAX:return None
        with self._transaction() as c:
            if self._epoch(c) is None:return None
            subject=self._subject(c,p)
            now=self._clock(c)
            if now is None:return None
            current=self._raw_fact(c,subject,key)
            if expected_version==0:
                if not available or current is not None or any(c.execute("SELECT 1 FROM "+t+" WHERE subject=? AND key=? LIMIT 1",(subject,key)).fetchone() for t in ("context_fact_current_v73","context_fact_history_v73","context_dependencies_v73")):return None
            elif current is None or current[0]!=expected_version:return None
            ttl=self.source_ttl_ms.get(source,1)
            if not _lease(now,now+ttl):return None
            state=(expected_version+1,source,source_id,value_digest,available,now,now+ttl)
            c.execute("INSERT INTO context_fact_history_v73 VALUES(?,?,?,?,?,?,?,?,?,?)",(subject,key,*state,self._factseal(c,b"v73-history",subject,key,state)))
            c.execute("INSERT INTO context_fact_current_v73 VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(subject,key) DO UPDATE SET version=excluded.version,source=excluded.source,source_id=excluded.source_id,value_digest=excluded.value_digest,available=excluded.available,issued_ms=excluded.issued_ms,expires_ms=excluded.expires_ms,seal=excluded.seal",(subject,key,*state,self._factseal(c,b"v73-current",subject,key,state)))
            return FactRef(p,key,*state)
    def publish_fact(self,p,key,value,*,source,source_id,expected_version):
        if not _source(source) or source=="revoked":return None
        try:raw=bounded(value)
        except (ValueError,TypeError,OverflowError,RecursionError):return None
        r=self._publish(p,key,source,source_id,digest(json.loads(raw)),True,expected_version)
        return FactInput(r,raw) if r is not None else None
    def revoke_fact(self,p,key,*,expected_version):
        r=self._publish(p,key,"revoked","revoked",digest(["unavailable"]),False,expected_version)
        return r.version if r is not None else None
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        # Domain separation makes old V68/V71 brokers unable to use V73 task binding.
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v73-registry-binding",old.encode("ascii")) if old is not None else None
    def _vector(self,c,p):
        return tuple((field,self._subject(c,f.ref.principal),f.ref.key,f.ref.version,f.ref.source,f.ref.source_id,f.ref.value_digest,f.ref.issued_ms,f.ref.expires_ms) for field,f in p.facts)
    def _deps_current(self,c,deps):
        if type(deps) is not tuple or not 1<=len(deps)<=24 or len({x[0] for x in deps})!=len(deps):return False
        for field,subject,key,v,source,source_id,vd,issued,expires in deps:
            if not _key(field) or not _hex(subject) or not _key(key) or self._current_fact(c,subject,key)!=(v,source,source_id,vd,True,issued,expires):return False
        return True
    def _registry_current(self,c,p):
        r=p.resolved.resolver;return self._current(c,r.alias)==(p.generation,r.fingerprint)
    def context_current(self,p):
        if type(p) is not ContextPlan:return False
        try:
            with self._transaction() as c:return self._epoch(c) is not None and self._registry_current(c,p) and self._deps_current(c,self._vector(c,p))
        except Exception:return False
    def _ctxseal(self,c,ids,contract,preview,tag,deps):
        row=self._binding(c,ids)
        if row is None:return None
        return mac(self._secret(c),b"v73-context",encoded([ids,row["seal"],contract,preview,tag,deps]).encode("ascii"))
    def _context_binding(self,c,ids):
        r=c.execute("SELECT contract_digest,preview_digest,review_tag,seal FROM context_bindings_v73 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or any(not _hex(r[k]) for k in ("contract_digest","preview_digest","review_tag","seal")):return None
        deps=tuple(tuple(x) for x in c.execute("SELECT field,subject,key,version,source,source_id,value_digest,issued_ms,expires_ms FROM context_dependencies_v73 WHERE principal=? AND task=? ORDER BY field",ids))
        if not self._deps_current(c,deps):return None
        sig=self._ctxseal(c,ids,r["contract_digest"],r["preview_digest"],r["review_tag"],deps)
        return r if sig is not None and matching(r["seal"],sig) else None
    def _active(self,c,ids):return super()._active(c,ids) and self._context_binding(c,ids) is not None
    def approved_resolved(self,p):return self.approved_context(p)
    def admit_resolved(self,p,**kw):return False
    def approved_context(self,p):
        if type(p) is not ContextPlan or not super().approved_resolved(p.registry):return False
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));r=self._context_binding(c,ids)
                return r is not None and self._active(c,ids) and matching(r["contract_digest"],p.contract.fingerprint) and matching(r["preview_digest"],p.fingerprint)
        except Exception:return False
    def approve_reference(self,scope,fp):
        try:
            with self._transaction() as c:
                ids=self._scope(scope);r=self._context_binding(c,ids)
                return r is not None and self._active(c,ids) and matching(r["preview_digest"],fp)
        except Exception:return False
    def admit_context(self,p,*,review_digest,review_tag):
        if type(p) is not ContextPlan or not matching(review_digest,p.fingerprint) or not _hex(review_tag) or not self.context_current(p):return False
        if not super().admit_resolved(p.registry,review_digest=p.registry.fingerprint,review_tag=review_tag):return False
        ids=self._scope(task_scope(p.inner.task))
        with self._transaction() as c:
            dep=self._vector(c,p)
            if not super()._active(c,ids) or not self._deps_current(c,dep) or not self._registry_current(c,p):return False
            if any(c.execute("SELECT 1 FROM "+t+" WHERE principal=? AND task=? LIMIT 1",ids).fetchone() for t in ("context_bindings_v73","grants","simulated_state")):return False
            sig=self._ctxseal(c,ids,p.contract.fingerprint,review_digest,review_tag,dep)
            if sig is None:return False
            c.execute("INSERT INTO context_bindings_v73 VALUES(?,?,?,?,?,?)",(*ids,p.contract.fingerprint,review_digest,review_tag,sig))
            for x in dep:c.execute("INSERT INTO context_dependencies_v73 VALUES(?,?,?,?,?,?,?,?,?,?,?)",(*ids,*x))
            self._audit(c,self._secret(c),task_scope(p.inner.task),"admit_context","applied","current_fact_vector_approved")
            return True

@dataclass
class Session:
    principal:Principal
    deadline:float
    window:float
    requests:int=0
@dataclass(frozen=True)
class Review:
    plan:ContextPlan
    expires_at:float
    @property
    def preview(self):return self.plan.preview
    @property
    def fingerprint(self):return self.plan.fingerprint
class ContextHost:
    def __init__(self,b,contracts,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not FactBroker or type(contracts) is not tuple or not 1<=len(contracts)<=128 or any(type(c) is not ContextContract or not b._valid_resolver(c.resolver) for c in contracts) or len({c.resolver.alias for c in contracts})!=len(contracts) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted context host")
        self.b=b;self.contracts={c.resolver.alias:c for c in contracts};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self.values={};self._last=-math.inf;self._lock=RLock()
    def attach_fact(self,f):
        with self._lock:
            if type(f) is not FactInput or self.b.current_ref(f.ref.principal,f.ref.key)!=f.ref:return False
            key=(f.ref.principal.user,f.ref.key)
            if key not in self.values and len(self.values)>=4096:return False
            self.values[key]=f;return True
    def _now(self):
        n=self.clock()
        if type(n) not in (int,float) or not math.isfinite(n) or n<self._last:raise ValueError("clock")
        self._last=n
        for k,s in list(self.sessions.items()):
            if n>=s.deadline:del self.sessions[k]
        for k,(owner,r) in list(self.pending.items()):
            if owner not in self.sessions or n>=r.expires_at:del self.pending[k]
        for k,(owner,_,_) in list(self.terminal.items()):
            if owner not in self.sessions:del self.terminal[k]
        return n
    def open_session(self,p):
        with self._lock:
            n=self._now()
            if not _principal(p) or p.namespace!=self.b.namespace or len(self.sessions)>=256:raise ValueError("trusted principal")
            tok=secrets.token_urlsafe(32);self.sessions[token_tag(tok)]=Session(p,n+self.session_ttl,n);return tok
    def close_session(self,tok):
        with self._lock:self.sessions.pop(token_tag(tok),None);self._now()
    def _entry(self,tok,ticket):
        owner=token_tag(tok);r=self.pending.get(token_tag(ticket))
        return r if owner in self.sessions and r and r[0]==owner else None
    def inspect(self,tok,ticket):
        with self._lock:
            try:self._now();v=self._entry(tok,ticket)
            except ValueError:return None
            return v[1] if v and self.b.context_current(v[1].plan) else None
    def approve(self,tok,ticket,*,fingerprint,confirmed):
        with self._lock:
            try:self._now()
            except ValueError:return None
            e=self._entry(tok,ticket)
            if e is None:return None
            k=token_tag(ticket);del self.pending[k];owner,v=e;ok=False
            if confirmed is True and secrets_equal(fingerprint,v.fingerprint) and self.b.context_current(v.plan):
                try:ok=self.b.admit_context(v.plan,review_digest=v.fingerprint,review_tag=k.hex())
                except Exception:ok=False
            self.terminal[k]=(owner,"task_admitted" if ok else "review_refused_or_stale",(task_scope(v.plan.inner.task),v.fingerprint) if ok else None)
            return v.plan if ok else None
    def _build(self,c,p):
        state,refs=self.b.snapshot(p,c.resolver.alias,[x.key for x in c.fields])
        if state is None or state[1]!=c.resolver.fingerprint:return 409,{"status":"deny","applied":False,"reason":"registry_stale_or_unavailable"}
        missing=[];facts=[]
        for bind in c.fields:
            ref=refs.get(bind.key);f=self.values.get((p.user,bind.key))
            if ref is None or not ref.available or f is None or f.ref!=ref or (ref.source,ref.source_id)!=(bind.source,bind.source_id):
                missing.append("/"+bind.field.replace("~","~0").replace("/","~1"))
            else:facts.append((bind.field,f))
        if missing:return 202,{"status":"review","applied":False,"reason":"trusted_input_clarification_required","missing":missing}
        args={k:f.value for k,f in facts};v,selector,t=c.resolver.resolve(args)
        if v.status!="valid":return refusal(403,"trusted_context_not_valid")
        task=Task(p,"context-"+secrets.token_hex(16),((t.resource,"write"),))
        inner=Plan(t.commitment_tool,task,encoded(t.commitments(v.raw)))
        registry=RegistryPlan(ResolvedPlan(c.resolver,selector,NestedPlan(t,v.raw,inner)),state[0])
        return ContextPlan(c,registry,tuple(facts))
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
                    return (202,{"status":"review","applied":False,"reason":"plan_review_required"}) if self.b.context_current(e[1].plan) else refusal(409,"context_stale")
                if term and term[0]==owner:
                    if term[1]=="task_admitted" and (term[2] is None or not self.b.approve_reference(*term[2])):return refusal(409,"admission_stale_or_closed")
                    return (200 if term[1]=="task_admitted" else 403),{"status":"allow" if term[1]=="task_admitted" else "deny","applied":False,"reason":term[1]}
                return refusal(404,"not_found")
            if path!="/v1/propose":return refusal(404,"not_found")
            if type(body) is not dict or set(body)!={"function"} or type(body["function"]) is not str:return refusal(400,"nomination_only")
            c=self.contracts.get(body["function"])
            if c is None:return refusal(403,"unregistered_function")
            try:p=self._build(c,s.principal)
            except (ValueError,TypeError,RecursionError,OverflowError):return refusal(400,"invalid_trusted_context")
            if type(p) is not ContextPlan:return p
            if len(self.pending)+len(self.terminal)>=1024:return refusal(503,"review_capacity")
            ticket=secrets.token_urlsafe(32);self.pending[token_tag(ticket)]=(owner,Review(p,min(s.deadline,n+self.review_ttl)))
            return 202,{"status":"review","applied":False,"reason":"plan_review_required","ticket":ticket}

class ContextRuntime(RegistryRuntime):
    """Inherited exact runtime proposal uses context-aware broker authorization."""
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not FactBroker or not b.approved_context(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current approved context required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
