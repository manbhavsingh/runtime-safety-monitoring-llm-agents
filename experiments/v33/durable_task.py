"""Durable immutable task-claim commitment in the same broker DB as effects.

All provisioning is trusted host-only. This is a versioned extension of the
fictional broker, not a second remote policy engine or a production service.
"""
import hashlib,hmac,json,re,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v32"))
from delegation import (Task,Principal,Resource,task_scope,DelegatedAdapter,Coordinator,Engine,
    DurableBroker,Gateway,ReviewFlow,IdentityHost,HttpHost,Service,make_server,Request,project,
    effect_key,Result,token_tag,payload)
_SCHEMA="""CREATE TABLE IF NOT EXISTS task_commitments(
 principal TEXT NOT NULL, task TEXT NOT NULL, claim_tag TEXT NOT NULL,
 seal TEXT NOT NULL, PRIMARY KEY(principal,task),
 FOREIGN KEY(principal,task) REFERENCES tasks(principal,task))"""
def encode(task):
    if type(task) is not Task:raise ValueError("trusted Task required")
    p=task.principal
    d=None if task.delegation is None else sorted((r.namespace,r.alias,r.object,op) for r,op in task.delegation)
    data=json.dumps([p.namespace,p.user,p.authenticated,task.task,d],separators=(",",":"),ensure_ascii=True).encode("ascii")
    if len(data)>131072:raise ValueError("trusted claim too large")
    return data
def mac(secret,domain,data):return hmac.new(secret,domain+b"\0"+data,hashlib.sha256).hexdigest()
def seal(secret,identifiers,claim):
    return mac(secret,b"v33-record",json.dumps([*identifiers,claim],separators=(",",":"),ensure_ascii=True).encode("ascii"))
_HEX=re.compile(r"[0-9a-f]{64}\Z")
def matching(value,expected):
    return type(value) is str and _HEX.fullmatch(value) is not None and hmac.compare_digest(value,expected)
class DurableTaskBroker(DurableBroker):
    def __init__(self,database,**kw):
        super().__init__(database,**kw)
        with self._transaction() as conn:conn.execute(_SCHEMA)
    def _record(self,conn,identifiers):
        return conn.execute("SELECT t.closed,c.claim_tag,c.seal FROM tasks t LEFT JOIN task_commitments c USING(principal,task) WHERE t.principal=? AND t.task=?",identifiers).fetchone()
    def _valid(self,conn,identifiers,row):
        if row is None:return False
        value=row["claim_tag"]
        return type(value) is str and _HEX.fullmatch(value) is not None and matching(row["seal"],seal(self._secret(conn),identifiers,value))
    def _active(self,conn,identifiers):
        row=self._record(conn,identifiers)
        return self._valid(conn,identifiers,row) and row["closed"]==0
    def register_task(self,task):
        """Explicit trusted enrollment, immutable and idempotent only if active."""
        scope=task_scope(task);identifiers=self._scope(scope);data=encode(task)
        with self._transaction() as conn:
            sec=self._secret(conn);claim=mac(sec,b"v33-claim",data);row=self._record(conn,identifiers)
            if row is None:
                conn.execute("INSERT INTO tasks(principal,task) VALUES(?,?)",identifiers)
                conn.execute("INSERT INTO task_commitments(principal,task,claim_tag,seal) VALUES(?,?,?,?)",
                    (*identifiers,claim,seal(sec,identifiers,claim)))
                ok=True;reason="claim_registered"
            else:
                ok=self._valid(conn,identifiers,row) and row["closed"]==0 and matching(row["claim_tag"],claim)
                reason="claim_unchanged" if ok else "claim_unavailable_or_closed"
            self._audit(conn,sec,scope,"register_task","applied" if ok else "denied",reason)
            return ok
    def task_status(self,task):
        scope=task_scope(task);identifiers=self._scope(scope);data=encode(task)
        try:
            with self._transaction() as conn:
                row=self._record(conn,identifiers)
                if not self._valid(conn,identifiers,row):return "unavailable"
                if not matching(row["claim_tag"],mac(self._secret(conn),b"v33-claim",data)):return "mismatch"
                return "active" if row["closed"]==0 else "closed"
        except Exception:return "unavailable"
    def open_task(self,scope):
        identifiers=self._scope(scope)
        with self._transaction() as conn:
            ok=self._active(conn,identifiers)
            self._audit(conn,self._secret(conn),scope,"open_task","applied" if ok else "denied","active_claim" if ok else "claim_unavailable_or_closed")
            return ok
class DurableAdapter(DelegatedAdapter):
    def __init__(self,typed,gateway,tasks,resources,coordinator,broker,*,monotonic=time.monotonic):
        super().__init__(typed,gateway,tasks,resources,coordinator,monotonic=monotonic);self._durable=broker
    def open_session(self,scope,t):
        with self._lock:
            if type(t) is not Task or not any(t is x for x in self._tasks) or scope!=task_scope(t) or self._durable.task_status(t)!="active":
                raise ValueError("durable task claim required")
            return super().open_session(scope,t)
    def revoke_task(self,token):
        with self._lock:
            self._now();t=self._task_bindings.get(token_tag(token))
            if t is None:raise ValueError("inactive task")
            # A durable close (and exact grant revocation) shares writer lock
            # with the broker's final effect transaction. No memory-only flag.
            return self._durable.close_task(task_scope(t))
    def _refresh(self,token,b,r,op):
        t=self._task_bindings.get(token_tag(token));state="unavailable" if t is None else self._durable.task_status(t)
        if state!="active":
            self._typed.revoke(token,r.identity,op)
            if state in ("closed","mismatch"):return Result("deny","durable_task_"+state)
            return Result("review","durable_task_unavailable")
        return super()._refresh(token,b,r,op)
def make_service(broker,tasks,resources,*,coordinator,monotonic=time.monotonic,port=0):
    if not isinstance(broker,DurableTaskBroker) or type(coordinator) is not Coordinator or type(tasks) is not tuple or not tasks or any(type(t) is not Task or t.principal.namespace!=coordinator.namespace for t in tasks):raise ValueError("trusted durable task configuration")
    if len({task_scope(t) for t in tasks})!=len(tasks):raise ValueError("duplicate task scopes")
    if type(resources) is not tuple or not resources or len(resources)>1024 or any(type(r) is not Resource or r.namespace!=coordinator.namespace for r in resources) or len({r.alias for r in resources})!=len(resources):raise ValueError("registry")
    registry=set(resources)
    if any(t.delegation is not None and any(r not in registry for r,_ in t.delegation) for t in tasks):raise ValueError("unregistered delegated resource")
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((r.reference,r.identity) for r in resources),complete=True,monotonic=monotonic)
    adapter=DurableAdapter(typed,gateway,tasks,resources,coordinator,broker,monotonic=monotonic)
    host=HttpHost(adapter,monotonic=monotonic);return Service(host,adapter,make_server(host,port=port))
