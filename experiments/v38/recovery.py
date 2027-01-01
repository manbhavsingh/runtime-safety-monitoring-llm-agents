"""Quiescence-required readback of exact pending static-policy mutation."""
from dataclasses import dataclass
import json,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v35"))
from policy_epoch import EpochBroker,EpochCoordinator,Task,Principal,Resource,task_scope,Engine,Binding,mac,matching,_MAX_INT
_SCHEMA="""CREATE TABLE IF NOT EXISTS policy_mutation_receipts(
 revision INTEGER PRIMARY KEY, intent_tag TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN('pending','acknowledged','reconciled')),seal TEXT NOT NULL)"""
@dataclass(frozen=True)
class Intent:
    namespace:str
    store_id:str
    model_id:str
    operation:str
    tuples:tuple
    def __post_init__(self):
        if any(type(x) is not str or not 1<=len(x)<=512 for x in (self.namespace,self.store_id,self.model_id)) or self.operation not in ("write","delete") or type(self.tuples) is not tuple or not 1<=len(self.tuples)<=100:raise ValueError("trusted mutation intent")
        if any(type(t) is not tuple or len(t)!=3 or any(type(v) is not str or not 1<=len(v)<=512 for v in t) for t in self.tuples) or len(set(self.tuples))!=len(self.tuples):raise ValueError("unique unconditional tuples required")
    @classmethod
    def from_store(cls,store,method,tuples):
        if type(tuples) is not list or any(type(t) is not dict or set(t)!={"user","relation","object"} for t in tuples):raise ValueError("static tuple schema")
        return cls(store.namespace,store.store,store.model,method,tuple(sorted(tuple(t[k] for k in ("user","relation","object")) for t in tuples)))
    def json(self):
        return json.dumps([self.namespace,self.store_id,self.model_id,self.operation,sorted(self.tuples)],separators=(",",":"),ensure_ascii=True).encode("ascii")
    def requests(self):return [dict(zip(("user","relation","object"),t)) for t in sorted(self.tuples)]
def tag(sec,intent):return mac(sec,b"v38-intent",intent.json())
def seal(sec,revision,claim,status):
    return mac(sec,b"v38-receipt",json.dumps([revision,claim,status],separators=(",",":")).encode("ascii"))
class RecoverBroker(EpochBroker):
    def __init__(self,db,namespace,**kw):
        super().__init__(db,namespace,**kw)
        with self._transaction() as c:c.execute(_SCHEMA)
    def _row(self,c,revision):
        r=c.execute("SELECT intent_tag,status,seal FROM policy_mutation_receipts WHERE revision=?",(revision,)).fetchone()
        if r is None or r["status"] not in ("pending","acknowledged","reconciled") or type(r["intent_tag"]) is not str:return None
        if not matching(r["intent_tag"],r["intent_tag"]) or not matching(r["seal"],seal(self._secret(c),revision,r["intent_tag"],r["status"])):return None
        return r
    def _epoch(self,c):
        state=super()._epoch(c)
        if state is None or state[0]==1:return state
        row=self._row(c,state[0])
        if row is None or (row["status"]=="pending")!=state[1]:return None
        return state
    def begin_mutation(self):raise ValueError("exact mutation intent required")
    def finish_mutation(self,revision):return False
    def begin_intent(self,intent):
        if type(intent) is not Intent or intent.namespace!=self.namespace:raise ValueError("trusted namespace")
        with self._transaction() as c:
            s=self._epoch(c)
            if s is None or s[1] or s[0]>=_MAX_INT:return None
            rev=s[0]+1;sec=self._secret(c);claim=tag(sec,intent)
            c.execute("INSERT INTO policy_mutation_receipts VALUES(?,?,?,?)",(rev,claim,"pending",seal(sec,rev,claim,"pending")))
            c.execute("UPDATE policy_epoch SET revision=?,blocked=1 WHERE singleton=1",(rev,));return rev
    def pending_intent(self,intent):
        if type(intent) is not Intent or intent.namespace!=self.namespace:return None
        try:
            with self._transaction() as c:
                s=self._epoch(c)
                if s is None or not s[1]:return None
                r=self._row(c,s[0])
                return s[0] if r is not None and matching(r["intent_tag"],tag(self._secret(c),intent)) else None
        except Exception:return None
    def _finish_intent(self,intent,rev,*,status):
        if type(intent) is not Intent or intent.namespace!=self.namespace or type(rev) is not int or status not in ("acknowledged","reconciled"):return False
        with self._transaction() as c:
            if self._epoch(c)!=(rev,True):return False
            r=self._row(c,rev);sec=self._secret(c);claim=tag(sec,intent)
            if r is None or not matching(r["intent_tag"],claim):return False
            c.execute("UPDATE policy_mutation_receipts SET status=?,seal=? WHERE revision=?",(status,seal(sec,rev,claim,status),rev))
            c.execute("UPDATE policy_epoch SET blocked=0 WHERE singleton=1 AND revision=? AND blocked=1",(rev,));return True
    def receipt_status(self,revision):
        try:
            with self._transaction() as c:
                r=self._row(c,revision)
                return None if r is None else {"revision":revision,"status":r["status"],"intent_tag":r["intent_tag"]}
        except Exception:return None
def static_read(store,tuple_):
    """Exact tuple query, complete unambiguous static result or unknown.
    HIGHER_CONSISTENCY is a preference, not universal linearizability.
    """
    try:
        r=store.engine.req("POST",f"/stores/{store.store}/read",{"tuple_key":tuple_,"page_size":1,"consistency":"HIGHER_CONSISTENCY"})
        if type(r) is not dict or type(r.get("tuples")) is not list or "continuation_token" not in r or r["continuation_token"]!="":return None
        rows=r["tuples"]
        if not rows:return False
        if len(rows)!=1 or type(rows[0]) is not dict or type(rows[0].get("key")) is not dict:return None
        k=rows[0]["key"]
        if set(k)-set(tuple_) not in (set(),{"condition"}) or k.get("condition") is not None or any(k.get(x)!=v for x,v in tuple_.items()):return None
        return True
    except Exception:return None
class RecoveryCoordinator(EpochCoordinator):
    def __init__(self,store,broker):
        if not isinstance(broker,RecoverBroker) or not all(type(getattr(store,k,None)) is str for k in ("store","model")) or not hasattr(store,"engine"):raise ValueError("trusted static store identity")
        super().__init__(store,broker)
    def _mutate(self,method,tuples):
        intent=Intent.from_store(self._store,method,tuples)
        with self._lock:
            self._broker.clear_observation()
            try:rev=self._broker.begin_intent(intent)
            except Exception:return "unknown"
            if rev is None:return "unknown"
            try:getattr(self._store,method)(intent.requests())
            except Exception:return "unknown"
            try:return "committed" if self._broker._finish_intent(intent,rev,status="acknowledged") else "unknown"
            except Exception:return "unknown"
    def recover(self,intent,*,quiescent):
        """Trusted terminal proof provided independently by caller, never inferred.
        No mutation replay, no recovery solely by reading current state.
        """
        if quiescent is not True or type(intent) is not Intent or (intent.namespace,intent.store_id,intent.model_id)!=(self.namespace,self._store.store,self._store.model):return "blocked"
        with self._lock:
            self._broker.clear_observation();rev=self._broker.pending_intent(intent)
            if rev is None:return "blocked"
            expected=intent.operation=="write"
            if any(static_read(self._store,t) is not expected for t in intent.requests()):return "blocked"
            try:return "reconciled" if self._broker._finish_intent(intent,rev,status="reconciled") else "blocked"
            except Exception:return "blocked"


# Compose the new policy recovery authority with the V36 workflow broker.
sys.path.insert(0,str(HERE.parent/"v36"))
from workflow import (WorkflowBroker,WorkflowAdapter,Workflow,Stage,Gateway,ReviewFlow,IdentityHost,
                      HttpHost,Service,make_server,Request,project,effect_key,payload)
class RecoverWorkflowBroker(RecoverBroker,WorkflowBroker):
    """Both durable mutation receipts and workflow DAG in one broker DB."""
def make_service(broker,workflows,resources,*,coordinator,monotonic=time.monotonic,port=0):
    if not isinstance(broker,RecoverWorkflowBroker) or type(coordinator) is not RecoveryCoordinator or coordinator._broker is not broker or type(workflows) is not tuple or not workflows or any(type(w) is not Workflow or w.task.principal.namespace!=coordinator.namespace for w in workflows):raise ValueError("trusted recovery workflow configuration")
    tasks=tuple(w.task for w in workflows)
    if len({task_scope(t) for t in tasks})!=len(tasks):raise ValueError("duplicate task scopes")
    if type(resources) is not tuple or not resources or len(resources)>1024 or any(type(r) is not Resource or r.namespace!=coordinator.namespace for r in resources) or len({r.alias for r in resources})!=len(resources):raise ValueError("registry")
    registry=set(resources)
    if any(any(r not in registry for r,_ in t.delegation) for t in tasks):raise ValueError("unregistered resource")
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((r.reference,r.identity) for r in resources),complete=True,monotonic=monotonic)
    adapter=WorkflowAdapter(typed,gateway,tasks,resources,coordinator,broker,monotonic=monotonic,workflows=workflows)
    host=HttpHost(adapter,monotonic=monotonic);return Service(host,adapter,make_server(host,port=port))
