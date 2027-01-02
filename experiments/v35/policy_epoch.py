"""Cooperative durable policy epoch fence; local fictional effects only."""
import contextvars,hmac,json,math,re,secrets,sys,time
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v33"))
from durable_task import (DurableTaskBroker,DurableAdapter,Task,Principal,Resource,task_scope,Engine,
    Gateway,ReviewFlow,IdentityHost,HttpHost,Service,make_server,Result,Request,project,effect_key,payload,mac,matching)
from durable_broker import (_parse_call,_tag,_argument_tag,_DEFAULT_TTL_SECONDS,_MAX_TTL_SECONDS,_MAX_INT,_NS_PER_SECOND)
from policy_authority import Binding
from multi_policy import parse,REL
from review_flow import token_tag
_EPOCH="""CREATE TABLE IF NOT EXISTS policy_epoch(
 singleton INTEGER PRIMARY KEY CHECK(singleton=1), namespace_tag TEXT NOT NULL,
 revision INTEGER NOT NULL CHECK(revision>0), blocked INTEGER NOT NULL CHECK(blocked IN(0,1)))"""
_GRANT="""CREATE TABLE IF NOT EXISTS policy_grant_epoch(
 token_tag TEXT PRIMARY KEY, revision INTEGER NOT NULL CHECK(revision>0),
 FOREIGN KEY(token_tag) REFERENCES grants(token_tag))"""
class EpochBroker(DurableTaskBroker):
    def __init__(self,database,namespace,**kw):
        if type(namespace) is not str or not 1<=len(namespace)<=512:raise ValueError("trusted namespace")
        self.namespace=namespace;self._observation=contextvars.ContextVar("policy_observation",default=None)
        super().__init__(database,**kw)
        with self._transaction() as conn:conn.execute(_EPOCH);conn.execute(_GRANT)
    def _ns(self,conn):return mac(self._secret(conn),b"v35-namespace",self.namespace.encode("utf-8"))
    def _epoch(self,conn):
        row=conn.execute("SELECT namespace_tag,revision,blocked FROM policy_epoch WHERE singleton=1").fetchone()
        if row is None or not matching(row["namespace_tag"],self._ns(conn)) or type(row["revision"]) is not int or row["revision"]<=0 or row["blocked"] not in (0,1):return None
        return row["revision"],bool(row["blocked"])
    def initialize_epoch(self):
        """Explicit bootstrap only; never reactivates a blocked namespace."""
        with self._transaction() as conn:
            old=conn.execute("SELECT 1 FROM policy_epoch").fetchone()
            if old:return False
            # Refuse adoption of an existing pre-fence task/grant database.
            if conn.execute("SELECT 1 FROM tasks LIMIT 1").fetchone():return False
            conn.execute("INSERT INTO policy_epoch VALUES(1,?,1,0)",(self._ns(conn),));return True
    def epoch_status(self):
        try:
            with self._transaction() as conn:return self._epoch(conn)
        except Exception:return None
    def active_epoch(self):
        s=self.epoch_status();return s[0] if s is not None and not s[1] else None
    def register_task(self,task):
        if type(task) is not Task or task.principal.namespace!=self.namespace or self.active_epoch() is None:return False
        return super().register_task(task)
    def task_status(self,task):
        if type(task) is not Task or task.principal.namespace!=self.namespace:return "mismatch"
        return super().task_status(task)
    def _active(self,conn,identifiers):
        # Commitment remains necessary; blocked policy affects grant/execute
        # rather than existing session identity.
        return self._epoch(conn) is not None and super()._active(conn,identifiers)
    @contextmanager
    def authorization_attempt(self):
        token=self._observation.set(None)
        try:yield
        finally:self._observation.reset(token)
    def clear_observation(self):self._observation.set(None)
    def retain_observation(self,epoch,binding):
        if type(epoch) is not int or epoch<=0 or type(binding) is not Binding or binding.store!=self.namespace or self.active_epoch()!=epoch:
            self.clear_observation();return False
        self._observation.set((epoch,binding,None));return True
    def bind_observation(self,scope,binding,tool,arguments):
        """Trusted adapter binds positive Check to one exact grant context."""
        obs=self._observation.get();encoded,_=_parse_call(tool,arguments)
        if obs is None or obs[1]!=binding or obs[2] is not None or self.active_epoch()!=obs[0]:
            self.clear_observation();return False
        self._observation.set((obs[0],obs[1],(self._scope(scope),tool,encoded)));return True
    def begin_mutation(self):
        with self._transaction() as conn:
            s=self._epoch(conn)
            if s is None or s[1] or s[0]>=_MAX_INT:return None
            rev=s[0]+1
            conn.execute("UPDATE policy_epoch SET revision=?,blocked=1 WHERE singleton=1",(rev,));return rev
    def finish_mutation(self,revision):
        if type(revision) is not int or revision<=1:return False
        with self._transaction() as conn:
            if self._epoch(conn)!=(revision,True):return False
            return conn.execute("UPDATE policy_epoch SET blocked=0 WHERE singleton=1 AND revision=? AND blocked=1",(revision,)).rowcount==1
    def issue(self,scope,tool,arguments,*,ttl_seconds=_DEFAULT_TTL_SECONDS):
        if type(ttl_seconds) is not int or not 1<=ttl_seconds<=_MAX_TTL_SECONDS:raise ValueError("invalid TTL")
        identifiers=self._scope(scope);encoded,_=_parse_call(tool,arguments);token=secrets.token_urlsafe(32)
        obs=self._observation.get()
        epoch=obs[0] if obs is not None and obs[2]==(identifiers,tool,encoded) else None
        # Observation is single use even on infrastructure error and expires at
        # the attempt boundary; a second grant requires a fresh policy Check.
        self.clear_observation()
        with self._transaction() as conn:
            sec=self._secret(conn);grant=_tag(sec,"grant",token);now,reason=self._observe_clock(conn)
            if reason is None and not self._active(conn,identifiers):reason="inactive_task"
            if reason is None and (type(epoch) is not int or self._epoch(conn)!=(epoch,False)):reason="policy_epoch_unavailable_or_stale"
            if reason is None and now>_MAX_INT-ttl_seconds*_NS_PER_SECOND:reason="clock_invalid"
            if reason is None:
                conn.execute("INSERT INTO grants(token_tag,principal,task,tool,argument_tag,expires_at_ns,status) VALUES(?,?,?,?,?,?,'active')",
                    (grant,*identifiers,tool,_argument_tag(sec,tool,encoded),now+ttl_seconds*_NS_PER_SECOND))
                conn.execute("INSERT INTO policy_grant_epoch(token_tag,revision) VALUES(?,?)",(grant,epoch))
            self._audit(conn,sec,scope,"issue","applied" if reason is None else "denied","issued" if reason is None else reason,grant=grant if reason is None else None,tool=tool)
        if reason:raise ValueError("grant issuance denied: "+reason)
        return token
    def _denial(self,conn,secret,identifiers,grant,request,tool,encoded,now):
        reason=super()._denial(conn,secret,identifiers,grant,request,tool,encoded,now)
        if reason:return reason
        row=conn.execute("SELECT revision FROM policy_grant_epoch WHERE token_tag=?",(grant,)).fetchone()
        if row is None or self._epoch(conn)!=(row["revision"],False):return "policy_epoch_unavailable_or_stale"
        return None
class EpochCoordinator:
    def __init__(self,store,broker):
        if not isinstance(broker,EpochBroker) or getattr(store,"namespace",None)!=broker.namespace or not all(callable(getattr(store,k,None)) for k in ("check","write","delete")):raise ValueError("trusted namespace/store")
        self.namespace=store.namespace;self._store=store;self._broker=broker;self._lock=RLock()
    @contextmanager
    def fence(self):
        with self._lock:yield
    def check(self,binding):
        if type(binding) is not Binding or binding.store!=self.namespace:raise ValueError("trusted binding")
        with self._lock:
            self._broker.clear_observation();e=self._broker.active_epoch()
            if e is None:return None
            try:result=self._store.check(binding)
            except Exception:return None
            if type(result) is not bool:return None
            if self._broker.active_epoch()!=e:return None
            if result and not self._broker.retain_observation(e,binding):return None
            return result
    def _mutate(self,method,tuples):
        if type(tuples) is not list or not 1<=len(tuples)<=100 or any(type(t) is not dict or set(t)!={"user","relation","object"} or any(type(v) is not str or not 1<=len(v)<=512 for v in t.values()) for t in tuples):raise ValueError("bounded trusted tuples")
        snapshot=[dict(t) for t in tuples]
        with self._lock:
            self._broker.clear_observation()
            try:e=self._broker.begin_mutation()
            except Exception:return "unknown"
            if e is None:return "unknown"
            try:getattr(self._store,method)(snapshot)
            except Exception:return "unknown"
            try:return "committed" if self._broker.finish_mutation(e) else "unknown"
            except Exception:return "unknown"
    def write(self,t):return self._mutate("write",t)
    def delete(self,t):return self._mutate("delete",t)
class EpochAdapter(DurableAdapter):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw);self._candidate=contextvars.ContextVar("epoch_candidate",default=None)
    @contextmanager
    def candidate(self,q):
        t=self._candidate.set(q)
        try:
            with self._durable.authorization_attempt():yield
        finally:self._candidate.reset(t)
    def submit(self,token,body):
        try:q=parse(body)
        except (ValueError,TypeError,RecursionError):q=None
        with self.candidate(q):return super().submit(token,body)
    def confirm(self,token,ticket,*,confirmed):
        try:d=self._typed.inspect(token,ticket)
        except (ValueError,TypeError,RecursionError):d=None
        q=None if d is None else (d.reference.alias,d.operation,d.request_id,d.content)
        with self.candidate(q):return super().confirm(token,ticket,confirmed=confirmed)
    def _refresh(self,token,b,r,op):
        decision=super()._refresh(token,b,r,op)
        if decision is not None:return decision
        q=self._candidate.get();t=self._task_bindings.get(token_tag(token))
        try:
            if q is None or t is None or q[:2]!=(r.alias,op):raise ValueError("candidate changed")
            p=project(Request(r.reference,op,q[2],q[3]),r.identity)
            binding=Binding(b.principal.namespace,b.principal.user,r.object,REL[op],op)
            if self._durable.bind_observation(task_scope(t),binding,"counter.add",{"key":effect_key(p),"delta":1}):return None
        except (ValueError,TypeError,RecursionError):pass
        self._durable.clear_observation();self._typed.revoke(token,r.identity,op)
        return Result("review","policy_grant_observation_unavailable")
def make_service(broker,tasks,resources,*,coordinator,monotonic=time.monotonic,port=0):
    if not isinstance(broker,EpochBroker) or type(coordinator) is not EpochCoordinator or coordinator._broker is not broker or type(tasks) is not tuple or not tasks or any(type(t) is not Task or t.principal.namespace!=coordinator.namespace for t in tasks):raise ValueError("trusted epoch task configuration")
    if len({task_scope(t) for t in tasks})!=len(tasks):raise ValueError("duplicate task scopes")
    if type(resources) is not tuple or not resources or len(resources)>1024 or any(type(r) is not Resource or r.namespace!=coordinator.namespace for r in resources) or len({r.alias for r in resources})!=len(resources):raise ValueError("registry")
    registry=set(resources)
    if any(t.delegation is not None and any(r not in registry for r,_ in t.delegation) for t in tasks):raise ValueError("unregistered delegated resource")
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((r.reference,r.identity) for r in resources),complete=True,monotonic=monotonic)
    adapter=EpochAdapter(typed,gateway,tasks,resources,coordinator,broker,monotonic=monotonic)
    host=HttpHost(adapter,monotonic=monotonic);return Service(host,adapter,make_server(host,port=port))
