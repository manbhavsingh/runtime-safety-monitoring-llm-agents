"""Generic bounded typed function-intent admission; local fictional receipts only."""
from dataclasses import dataclass
import hashlib,json,math,re,secrets,sys,time
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v42"))
from pinned import PinnedBroker,Authority,PinnedCoordinator,Task,Resource,Workflow,Engine,make_service,task_scope,mac,matching
from recovery import Principal,Stage,payload
from review_http import make_server,refusal
from review_flow import token_tag

_NAME=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
_HEX=re.compile(r"[0-9a-f]{64}\Z")
_KINDS=frozenset(("string","integer","number","boolean"))
_SCHEMA="""CREATE TABLE IF NOT EXISTS task_admissions_v61(
principal TEXT NOT NULL,task TEXT NOT NULL,digest TEXT NOT NULL,review_tag TEXT NOT NULL,seal TEXT NOT NULL,
PRIMARY KEY(principal,task),FOREIGN KEY(principal,task) REFERENCES workflow_meta(principal,task))"""
def encoded(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
def digest(v):return hashlib.sha256(encoded(v).encode("ascii")).hexdigest()
def scalar(kind,v):
    if kind=="string":return type(v) is str and len(v)<=256 and not any(ord(x)<32 for x in v)
    if kind=="integer":return type(v) is int and abs(v)<=1_000_000_000
    if kind=="number":return type(v) in (int,float) and abs(v)<=1_000_000_000 and math.isfinite(v)
    if kind=="boolean":return type(v) is bool
    return False

@dataclass(frozen=True)
class Field:
    name:str
    kind:str
    required:bool=True
    choices:tuple=()
    def __post_init__(self):
        if type(self.name) is not str or not _NAME.fullmatch(self.name) or type(self.kind) is not str or (self.kind not in _KINDS and self.kind not in {"list:"+k for k in _KINDS}) or type(self.required) is not bool or type(self.choices) is not tuple or len(self.choices)>32:
            raise ValueError("unsupported field contract")
        if self.choices and (self.kind.startswith("list:") or any(not scalar(self.kind,x) for x in self.choices) or len({encoded(x) for x in self.choices})!=len(self.choices)):
            raise ValueError("unsupported enum")
        object.__setattr__(self,"choices",tuple(sorted(self.choices,key=encoded)))
    def valid(self,v):
        if self.kind.startswith("list:"):
            return type(v) is list and len(v)<=16 and all(scalar(self.kind[5:],x) for x in v)
        return scalar(self.kind,v) and (not self.choices or encoded(v) in {encoded(x) for x in self.choices})
    def metadata(self):return {"name":self.name,"kind":self.kind,"required":self.required,"choices":list(self.choices)}

@dataclass(frozen=True)
class Tool:
    alias:str
    resource:Resource
    fields:tuple
    def __post_init__(self):
        if type(self.alias) is not str or not _NAME.fullmatch(self.alias) or type(self.resource) is not Resource or type(self.fields) is not tuple or len(self.fields)>24 or any(type(f) is not Field for f in self.fields) or len({f.name for f in self.fields})!=len(self.fields):
            raise ValueError("trusted registered tool")
        object.__setattr__(self,"fields",tuple(sorted(self.fields,key=lambda f:f.name)))
    @property
    def digest(self):
        return digest({"tool":self.alias,"namespace":self.resource.namespace,"resource":self.resource.alias,
                       "object":self.resource.object,"effect":"fictional_receipt_write","fields":[f.metadata() for f in self.fields]})
    def validate(self,args):
        known={f.name:f for f in self.fields}
        if type(args) is not dict or any(type(k) is not str or k not in known for k in args) or any(not known[k].valid(v) for k,v in args.items()):
            raise ValueError("invalid arguments")
        raw=encoded(args)
        if len(raw)>768:raise ValueError("argument budget")
        return raw,tuple(f.name for f in self.fields if f.required and f.name not in args)

@dataclass(frozen=True)
class Plan:
    tool:Tool
    task:Task
    args_json:str
    def __post_init__(self):
        if type(self.tool) is not Tool or type(self.task) is not Task or self.task.principal.authenticated is not True or self.task.delegation!=((self.tool.resource,"write"),) or type(self.args_json) is not str or len(self.args_json)>768:
            raise ValueError("trusted exact task")
        raw,missing=self.tool.validate(json.loads(self.args_json))
        if missing or raw!=self.args_json or len(self.content)>1024:raise ValueError("incomplete or noncanonical arguments")
    @property
    def content(self):
        return encoded({"function":self.tool.alias,"schema_digest":self.tool.digest,"arguments":json.loads(self.args_json)})
    @property
    def workflow(self):
        return Workflow(self.task,(Stage("fictional_receipt",self.tool.resource,"write",self.content),))
    @property
    def preview(self):
        p=self.task.principal
        return {"namespace":p.namespace,"principal":p.user,"task":self.task.task,"function":self.tool.alias,
                "schema_digest":self.tool.digest,"resource_alias":self.tool.resource.alias,"resource_object":self.tool.resource.object,
                "arguments":json.loads(self.args_json),"effect":"fictional_receipt_write"}
    @property
    def fingerprint(self):return digest(self.preview)

class ContractBroker(PinnedBroker):
    """Only separately approved immutable workflow receives an admission seal."""
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:c.execute(_SCHEMA)
    def register_workflow(self,w):return False
    def _sig(self,c,ids,dig,tag):
        row=self._record(c,ids);graph=self._graph(c,ids)
        if not self._valid(c,ids,row) or graph is None:return None
        return mac(self._secret(c),b"v61-admission",encoded([ids,row["claim_tag"],graph,dig,tag]).encode("ascii"))
    def _admission(self,c,ids):
        r=c.execute("SELECT digest,review_tag,seal FROM task_admissions_v61 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or any(type(r[k]) is not str or not _HEX.fullmatch(r[k]) for k in ("digest","review_tag","seal")):return None
        sig=self._sig(c,ids,r["digest"],r["review_tag"])
        return r if sig is not None and matching(r["seal"],sig) else None
    def _active(self,c,ids):
        return super()._active(c,ids) and self._admission(c,ids) is not None
    def task_status(self,t):
        state=super().task_status(t)
        if state!="active":return state
        try:
            with self._transaction() as c:return "active" if self._active(c,self._scope(task_scope(t))) else "unavailable"
        except Exception:return "unavailable"
    def approved(self,plan):
        if type(plan) is not Plan or self.task_status(plan.task)!="active" or self.epoch_status() is None:return False
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(plan.task));r=self._admission(c,ids)
                return r is not None and self._active(c,ids) and matching(r["digest"],plan.fingerprint) and self._graph(c,ids)==plan.workflow.graph()
        except Exception:return False
    def admit(self,plan,*,review_digest,review_tag):
        if type(plan) is not Plan or not matching(review_digest,plan.fingerprint) or type(review_tag) is not str or not _HEX.fullmatch(review_tag):
            return False
        ids=self._scope(task_scope(plan.task))
        with self._transaction() as c:
            if c.execute("SELECT 1 FROM task_admissions_v61 WHERE principal=? AND task=?",ids).fetchone():return False
        if not super().register_workflow(plan.workflow):return False
        with self._transaction() as c:
            e=self._epoch(c)
            if e is None or e[1] or not super()._active(c,ids) or self._graph(c,ids)!=plan.workflow.graph():return False
            if any(c.execute("SELECT 1 FROM "+t+" WHERE principal=? AND task=? LIMIT 1",ids).fetchone() for t in ("task_admissions_v61","grants","simulated_state")):return False
            sig=self._sig(c,ids,review_digest,review_tag)
            if sig is None:return False
            c.execute("INSERT INTO task_admissions_v61 VALUES(?,?,?,?,?)",(*ids,review_digest,review_tag,sig))
            self._audit(c,self._secret(c),task_scope(plan.task),"admit_contract","applied","exact_plan_approved")
            return True

@dataclass(frozen=True)
class Review:
    plan:Plan
    expires_at:float
    @property
    def fingerprint(self):return self.plan.fingerprint
    @property
    def preview(self):return self.plan.preview

@dataclass
class Session:
    principal:Principal
    deadline:float
    window:float
    requests:int=0

class ContractHost:
    """Protected control plane; the separate actor transport exposes api only."""
    def __init__(self,b,tools,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not ContractBroker or type(tools) is not tuple or not 1<=len(tools)<=256 or any(type(t) is not Tool or t.resource.namespace!=b.namespace for t in tools) or len({t.alias for t in tools})!=len(tools) or not callable(monotonic) or type(session_ttl) is not int or type(review_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:
            raise ValueError("trusted registered contracts")
        self.b=b;self.tools={t.alias:t for t in tools};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self._last=-math.inf;self._lock=RLock()
    def _now(self):
        n=self.clock()
        if type(n) not in (int,float) or not math.isfinite(n) or n<self._last:raise ValueError("clock")
        self._last=n
        for k,s in list(self.sessions.items()):
            if n>=s.deadline:del self.sessions[k]
        for k,(owner,r) in list(self.pending.items()):
            if owner not in self.sessions or n>=r.expires_at:del self.pending[k]
        for k,(owner,_) in list(self.terminal.items()):
            if owner not in self.sessions:del self.terminal[k]
        return n
    def open_session(self,p):
        with self._lock:
            now=self._now()
            if type(p) is not Principal or p.namespace!=self.b.namespace or p.authenticated is not True or len(self.sessions)>=256:raise ValueError("trusted principal")
            token=secrets.token_urlsafe(32);self.sessions[token_tag(token)]=Session(p,now+self.session_ttl,now);return token
    def close_session(self,tok):
        with self._lock:self.sessions.pop(token_tag(tok),None);self._now()
    def _entry(self,tok,ticket):
        owner=token_tag(tok);entry=self.pending.get(token_tag(ticket))
        return entry if owner in self.sessions and entry is not None and entry[0]==owner else None
    def inspect(self,tok,ticket):
        with self._lock:
            try:self._now();e=self._entry(tok,ticket);return e[1] if e else None
            except ValueError:return None
    def approve(self,tok,ticket,*,fingerprint,confirmed):
        with self._lock:
            try:self._now()
            except ValueError:return None
            e=self._entry(tok,ticket)
            if e is None:return None
            key=token_tag(ticket);del self.pending[key];owner,r=e
            ok=False
            if confirmed is True and matching(fingerprint,r.fingerprint):
                try:ok=self.b.admit(r.plan,review_digest=r.fingerprint,review_tag=key.hex())
                except Exception:ok=False
            self.terminal[key]=(owner,"task_admitted" if ok else "review_refused")
            return r.plan if ok else None
    def api(self,path,tok,body):
        with self._lock:
            try:now=self._now()
            except ValueError:return refusal(503,"clock_unavailable",None)
            owner=token_tag(tok);s=self.sessions.get(owner)
            if s is None:return refusal(401,"unauthenticated")
            if now-s.window>=60:s.window,s.requests=now,0
            if s.requests>=60:return refusal(429,"rate_limited")
            s.requests+=1
            if path=="/v1/status":
                if type(body) is not dict or set(body)!={"ticket"}:return refusal(400,"invalid_envelope")
                k=token_tag(body["ticket"]);e=self.pending.get(k);term=self.terminal.get(k)
                if e is not None and e[0]==owner:return 202,{"status":"review","applied":False,"reason":"plan_review_required"}
                if term is not None and term[0]==owner:
                    reason=term[1];return (200 if reason=="task_admitted" else 403),{"status":"allow" if reason=="task_admitted" else "deny","applied":False,"reason":reason}
                return refusal(404,"not_found")
            if path!="/v1/propose":return refusal(404,"not_found")
            if type(body) is not dict or set(body)!={"function","arguments"} or type(body["function"]) is not str:return refusal(400,"invalid_envelope")
            t=self.tools.get(body["function"])
            if t is None:return refusal(403,"unregistered_function")
            try:
                raw,missing=t.validate(body["arguments"])
                if missing:return 202,{"status":"review","applied":False,"reason":"clarification_required","missing":list(missing)}
                plan=Plan(t,Task(s.principal,"contract-"+secrets.token_hex(16),((t.resource,"write"),)),raw)
            except (ValueError,TypeError,RecursionError,OverflowError):return refusal(400,"invalid_arguments")
            if len(self.pending)+len(self.terminal)>=1024:return refusal(503,"review_capacity")
            ticket=secrets.token_urlsafe(32);self.pending[token_tag(ticket)]=(owner,Review(plan,min(s.deadline,now+self.review_ttl)))
            return 202,{"status":"review","applied":False,"reason":"plan_review_required","ticket":ticket}

class RuntimeContract:
    """Only exact approved contract is translated to a V42 receipt proposal."""
    def __init__(self,b,plan,coordinator,*,monotonic=time.monotonic):
        if type(b) is not ContractBroker or type(plan) is not Plan or not b.approved(plan) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:
            raise ValueError("approved pinned contract required")
        self.b=b;self.plan=plan;self.coordinator=coordinator;self.workflow=plan.workflow
        service=make_service(b,(self.workflow,),(plan.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host
        # The internal underlying service must not listen independently.
        service.server.server_close()
    def open_session(self):
        if not self.b.approved(self.plan):raise ValueError("approved plan required")
        return self.host.open_session(task_scope(self.plan.task),self.plan.task)
    def close(self,tok):return self.host.close(tok)
    def inspect(self,tok,ticket):return self.host.inspect(tok,ticket)
    def confirm(self,tok,ticket,*,confirmed):return self.host.confirm(tok,ticket,confirmed=confirmed)
    def api(self,path,tok,body):
        if path!="/v1/propose":return self.host.api(path,tok,body)
        ok=False
        if type(body) is dict and set(body)=={"function","arguments","request_id"} and body["function"]==self.plan.tool.alias and self.b.approved(self.plan):
            try:
                raw,missing=self.plan.tool.validate(body["arguments"])
                ok=not missing and raw==self.plan.args_json
            except (ValueError,TypeError,RecursionError,OverflowError):pass
        if not ok:
            # Consume the trusted existing host's authenticated rate limit, without
            # creating a valid proposal or relying on unauthenticated plan details.
            code,result=self.host.api(path,tok,{})
            return refusal(403,"outside_approved_intent") if code==400 else (code,result)
        return self.host.api(path,tok,payload(self.plan.tool.resource.alias,"write",body["request_id"],self.plan.content))
