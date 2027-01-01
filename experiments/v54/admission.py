"""Task nomination and independent explicit admission for fictional workflows.

The untrusted loopback service only proposes/reads review status. Approval
is a trusted method, never exposed to the candidate transport. All local
policy and execution constraints remain independent.
"""
from dataclasses import dataclass
import hashlib,hmac,json,math,re,secrets,sys,time
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v46"))
from projection import ProjectionBroker,ProjectionSpec,fields
from dataflow import FlowSpec,encoded,seal,matching,task_scope
from pinned import Task,Resource
from recovery import Principal
from review_http import make_server as make_admission_server,refusal
from review_flow import token_tag

_HEX=re.compile(r"[0-9a-f]{64}\Z")
_SCHEMA="""CREATE TABLE IF NOT EXISTS task_admissions(
 principal TEXT NOT NULL,task TEXT NOT NULL,preview_digest TEXT NOT NULL,review_tag TEXT NOT NULL,seal TEXT NOT NULL,
 PRIMARY KEY(principal,task),FOREIGN KEY(principal,task) REFERENCES projection_meta(principal,task))"""

def preview(p):
    if type(p) is not ProjectionSpec:raise ValueError("trusted projection")
    f=p.flow;principal=f.task.principal
    return {"principal":principal.user,"namespace":principal.namespace,"task":f.task.task,
        "source":f.source.alias,"source_object":f.source.object,"destination":f.destination.alias,
        "destination_object":f.destination.object,"fields":list(p.allowed_fields),
        "operations":["read_source","write_projected_destination"]}
def fingerprint(p):
    return hashlib.sha256(json.dumps(preview(p),sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")).hexdigest()

class AdmittedProjectionBroker(ProjectionBroker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:c.execute(_SCHEMA)
    def _admission_seal(self,c,ids,review_digest,review_tag):
        cfg=self._config(c,ids);fs=self._fields(c,ids);task_record=self._record(c,ids)
        if cfg is None or fs is None or not self._valid(c,ids,task_record):return None
        rk,dst=cfg
        return seal(self._secret(c),b"v54-admission",ids,task_record["claim_tag"],rk,dst.namespace,dst.alias,dst.object,encoded(fs),review_digest,review_tag)
    def _admission(self,c,ids):
        row=c.execute("SELECT preview_digest,review_tag,seal FROM task_admissions WHERE principal=? AND task=?",ids).fetchone()
        if row is None or any(type(row[k]) is not str or not _HEX.fullmatch(row[k]) for k in ("preview_digest","review_tag","seal")):return None
        expected=self._admission_seal(c,ids,row["preview_digest"],row["review_tag"])
        return row if expected is not None and matching(row["seal"],expected) else None
    def _active(self,c,ids):
        return super()._active(c,ids) and self._admission(c,ids) is not None
    def register_projection(self,p):
        """No ordinary admission through the old projection interface."""
        return False
    def task_status(self,t):
        basic=super().task_status(t)
        if basic!="active":return basic
        try:
            with self._transaction() as c:return "active" if self._active(c,self._scope(task_scope(t))) else "unavailable"
        except Exception:return "unavailable"
    def approved(self,p):
        if type(p) is not ProjectionSpec or self.task_status(p.flow.task)!="active":return False
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.flow.task));row=self._admission(c,ids)
                return row is not None and self._active(c,ids) and matching(row["preview_digest"],fingerprint(p)) and self._config(c,ids)==(p.flow.read_key,p.flow.destination) and self._fields(c,ids)==p.allowed_fields
        except Exception:return False
    def admit_projection(self,p,*,review_digest,review_tag):
        """Trusted host only; registration before durable admission receipt.

        If interrupted after partial metadata, task remains inert. No
        automatic migration or reapproval of a completed review.
        """
        if type(p) is not ProjectionSpec or p.flow.task.principal.authenticated is not True or not matching(review_digest,fingerprint(p)) or type(review_tag) is not str or not _HEX.fullmatch(review_tag):
            return False
        scope=task_scope(p.flow.task);ids=self._scope(scope)
        with self._transaction() as c:
            if c.execute("SELECT 1 FROM task_admissions WHERE principal=? AND task=?",ids).fetchone():return False
        if not super().register_projection(p):return False
        with self._transaction() as c:
            e=self._epoch(c)
            if e is None or e[1] or not super()._active(c,ids) or self._config(c,ids)!=(p.flow.read_key,p.flow.destination) or self._fields(c,ids)!=p.allowed_fields:return False
            if any(c.execute("SELECT 1 FROM "+table+" WHERE principal=? AND task=? LIMIT 1",ids).fetchone() for table in ("task_admissions","grants","simulated_state")):return False
            sig=self._admission_seal(c,ids,review_digest,review_tag)
            if sig is None:return False
            c.execute("INSERT INTO task_admissions VALUES(?,?,?,?,?)",(*ids,review_digest,review_tag,sig))
            self._audit(c,self._secret(c),scope,"admit_projection","applied","independent_plan_approved")
            return True

@dataclass(frozen=True)
class Review:
    spec:ProjectionSpec
    fingerprint:str
    expires_at:float
    def preview(self):return preview(self.spec)

@dataclass
class Session:
    principal:Principal
    deadline:float
    window:float
    requests:int=0

@dataclass
class Pending:
    owner:bytes
    review:Review

class AdmissionHost:
    """Protected host/user review UI seam; client only reaches api()."""
    def __init__(self,broker,resources,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if not isinstance(broker,AdmittedProjectionBroker) or type(resources) is not tuple or not 1<=len(resources)<=1024 or any(type(r) is not Resource or r.namespace!=broker.namespace for r in resources) or len({r.alias for r in resources})!=len(resources):raise ValueError("trusted registry")
        if type(session_ttl) is not int or not 1<=session_ttl<=86400 or type(review_ttl) is not int or not 1<=review_ttl<=session_ttl or not callable(monotonic):raise ValueError("review bounds")
        self.b=broker;self.registry={r.alias:r for r in resources};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self._last=-math.inf;self._lock=RLock()
    def _now(self):
        n=self.clock()
        if type(n) not in (float,int) or not math.isfinite(n) or n<self._last:raise ValueError("clock")
        self._last=n
        expired=[k for k,s in self.sessions.items() if n>=s.deadline]
        for k in expired:self.sessions.pop(k,None)
        for k,p in list(self.pending.items()):
            if p.owner not in self.sessions or n>=p.review.expires_at:del self.pending[k]
        for k,(owner,_) in list(self.terminal.items()):
            if owner not in self.sessions:del self.terminal[k]
        return n
    def open_session(self,principal):
        with self._lock:
            n=self._now()
            if type(principal) is not Principal or principal.namespace!=self.b.namespace or principal.authenticated is not True or len(self.sessions)>=256:raise ValueError("trusted authenticated principal")
            tok=secrets.token_urlsafe(32);self.sessions[token_tag(tok)]=Session(principal,n+self.session_ttl,n);return tok
    def close_session(self,token):
        with self._lock:
            self.sessions.pop(token_tag(token),None);self._now()
    def _pending(self,token,ticket):
        owner=token_tag(token);p=self.pending.get(token_tag(ticket))
        return p if owner in self.sessions and p is not None and p.owner==owner else None
    def inspect(self,token,ticket):
        with self._lock:
            try:self._now()
            except ValueError:return None
            p=self._pending(token,ticket);return p.review if p else None
    def approve(self,token,ticket,*,fingerprint,confirmed):
        """Only a trusted reviewer calls this method after viewing preview."""
        with self._lock:
            try:self._now()
            except ValueError:return None
            entry=self._pending(token,ticket)
            if entry is None:return None
            tag=token_tag(ticket);del self.pending[tag]
            r=entry.review
            if confirmed is not True or type(fingerprint) is not str or not matching(fingerprint,r.fingerprint):
                self.terminal[tag]=(entry.owner,"review_refused");return None
            try:admitted=self.b.admit_projection(r.spec,review_digest=r.fingerprint,review_tag=tag.hex())
            except Exception:admitted=False
            self.terminal[tag]=(entry.owner,"task_admitted" if admitted else "admission_unavailable")
            return r.spec if admitted else None
    def api(self,path,token,body):
        with self._lock:
            try:n=self._now()
            except ValueError:return refusal(503,"clock_unavailable",None)
            owner=token_tag(token);s=self.sessions.get(owner)
            if s is None:return refusal(401,"unauthenticated")
            if n-s.window>=60:s.window,s.requests=n,0
            if s.requests>=60:return refusal(429,"rate_limited")
            s.requests+=1
            if path=="/v1/status":
                if type(body) is not dict or set(body)!={"ticket"}:return refusal(400,"invalid_envelope")
                tag=token_tag(body["ticket"]);entry=self.pending.get(tag);term=self.terminal.get(tag)
                if entry is not None and entry.owner==owner:return 202,{"status":"review","applied":False,"reason":"plan_review_required"}
                if term is not None and term[0]==owner:
                    reason=term[1];return (200 if reason=="task_admitted" else 403),{"status":"allow" if reason=="task_admitted" else "deny","applied":False,"reason":reason}
                return refusal(404,"not_found")
            if path!="/v1/propose":return refusal(404,"not_found")
            if len(self.pending)+len(self.terminal)>=1024:return refusal(503,"review_capacity")
            try:
                if type(body) is not dict or set(body)!={"source","destination","fields"} or type(body["source"]) is not str or type(body["destination"]) is not str or type(body["fields"]) is not list:raise ValueError("plan envelope")
                src=self.registry.get(body["source"]);dst=self.registry.get(body["destination"])
                if src is None or dst is None:raise ValueError("unknown registry alias")
                t=Task(s.principal,"admission-"+secrets.token_hex(16),((src,"read"),(dst,"write")))
                p=ProjectionSpec(FlowSpec(t,src,dst),fields(tuple(body["fields"])))
            except (ValueError,TypeError,RecursionError):return refusal(400,"invalid_plan")
            ticket=secrets.token_urlsafe(32);self.pending[token_tag(ticket)]=Pending(owner,Review(p,fingerprint(p),min(s.deadline,n+self.review_ttl)))
            return 202,{"status":"review","applied":False,"reason":"plan_review_required","ticket":ticket}
