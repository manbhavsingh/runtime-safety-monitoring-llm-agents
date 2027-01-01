"""Trusted exact stage DAG and transactional local fictional receipts."""
from dataclasses import dataclass
import json,re,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v35"))
from policy_epoch import (EpochBroker,EpochAdapter,EpochCoordinator,Task,Principal,Resource,task_scope,Engine,
    Gateway,ReviewFlow,IdentityHost,HttpHost,Service,make_server,Result,Request,project,effect_key,payload,mac,matching,token_tag)
_STAGE=re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")
_HEX=re.compile(r"[0-9a-f]{64}\Z")
_SCHEMA=(
"""CREATE TABLE IF NOT EXISTS workflow_meta(principal TEXT NOT NULL,task TEXT NOT NULL,
 seal TEXT NOT NULL,PRIMARY KEY(principal,task),FOREIGN KEY(principal,task) REFERENCES tasks(principal,task))""",
"""CREATE TABLE IF NOT EXISTS workflow_stages(principal TEXT NOT NULL,task TEXT NOT NULL,
 stage_key TEXT NOT NULL,PRIMARY KEY(principal,task,stage_key),FOREIGN KEY(principal,task) REFERENCES workflow_meta(principal,task))""",
"""CREATE TABLE IF NOT EXISTS workflow_edges(principal TEXT NOT NULL,task TEXT NOT NULL,
 stage_key TEXT NOT NULL,prerequisite TEXT NOT NULL,PRIMARY KEY(principal,task,stage_key,prerequisite),
 FOREIGN KEY(principal,task,stage_key) REFERENCES workflow_stages(principal,task,stage_key),
 FOREIGN KEY(principal,task,prerequisite) REFERENCES workflow_stages(principal,task,stage_key))""")
@dataclass(frozen=True)
class Stage:
    label:str
    resource:Resource
    operation:str
    content:str|None
    after:tuple=()
    def __post_init__(self):
        if type(self.label) is not str or not _STAGE.fullmatch(self.label) or type(self.resource) is not Resource or self.operation not in ("read","write"):raise ValueError("trusted stage")
        if self.operation=="read" and self.content is not None or self.operation=="write" and (type(self.content) is not str or len(self.content)>1024):raise ValueError("trusted content")
        if type(self.after) is not tuple or not all(type(x) is str and _STAGE.fullmatch(x) for x in self.after) or len(set(self.after))!=len(self.after):raise ValueError("stage prerequisites")
    @property
    def key(self):return effect_key(project(Request(self.resource.reference,self.operation,"trusted-stage",self.content),self.resource.identity))
@dataclass(frozen=True)
class Workflow:
    task:Task
    stages:tuple
    def __post_init__(self):
        if type(self.task) is not Task or self.task.delegation is None or type(self.stages) is not tuple or not 1<=len(self.stages)<=64 or any(type(s) is not Stage or (s.resource,s.operation) not in self.task.delegation for s in self.stages):raise ValueError("trusted delegated workflow")
        labels={s.label:s for s in self.stages}
        if len(labels)!=len(self.stages) or len({s.key for s in self.stages})!=len(self.stages):raise ValueError("duplicate stage")
        if any(a not in labels for s in self.stages for a in s.after):raise ValueError("unknown prerequisite")
        pending=set(labels);done=set()
        while pending:
            ready={x for x in pending if set(labels[x].after)<=done}
            if not ready:raise ValueError("cyclic workflow")
            done|=ready;pending-=ready
    def graph(self):
        labels={s.label:s.key for s in self.stages}
        return tuple(sorted((s.key,tuple(sorted(labels[x] for x in s.after))) for s in self.stages))
def signature(sec,scope,graph):
    return mac(sec,b"v36-graph",json.dumps([*scope,graph],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii"))
class WorkflowBroker(EpochBroker):
    def __init__(self,database,namespace,**kw):
        super().__init__(database,namespace,**kw)
        with self._transaction() as conn:
            for stmt in _SCHEMA:conn.execute(stmt)
    def _graph(self,conn,ids):
        m=conn.execute("SELECT seal FROM workflow_meta WHERE principal=? AND task=?",ids).fetchone()
        if m is None:return None
        nodes=[r["stage_key"] for r in conn.execute("SELECT stage_key FROM workflow_stages WHERE principal=? AND task=? ORDER BY stage_key",ids)]
        if not 1<=len(nodes)<=64 or any(type(k) is not str or not _HEX.fullmatch(k) for k in nodes):return None
        deps={k:[] for k in nodes}
        for r in conn.execute("SELECT stage_key,prerequisite FROM workflow_edges WHERE principal=? AND task=?",ids):
            if r["stage_key"] not in deps or r["prerequisite"] not in deps:return None
            deps[r["stage_key"]].append(r["prerequisite"])
        graph=tuple((k,tuple(sorted(deps[k]))) for k in nodes)
        if not matching(m["seal"],signature(self._secret(conn),ids,graph)):return None
        return graph
    def _active(self,conn,ids):
        return super()._active(conn,ids) and self._graph(conn,ids) is not None
    def register_workflow(self,w):
        if type(w) is not Workflow:raise ValueError("trusted workflow")
        scope=task_scope(w.task);ids=self._scope(scope);graph=w.graph()
        if not self.register_task(w.task):return False
        with self._transaction() as conn:
            sec=self._secret(conn);old=conn.execute("SELECT 1 FROM workflow_meta WHERE principal=? AND task=?",ids).fetchone()
            if old:return self._graph(conn,ids)==graph and super()._active(conn,ids)
            if not super()._active(conn,ids):return False
            if conn.execute("SELECT 1 FROM grants WHERE principal=? AND task=? LIMIT 1",ids).fetchone() or conn.execute("SELECT 1 FROM simulated_state WHERE principal=? AND task=? LIMIT 1",ids).fetchone():return False
            conn.execute("INSERT INTO workflow_meta VALUES(?,?,?)",(*ids,signature(sec,ids,graph)))
            for k,_ in graph:conn.execute("INSERT INTO workflow_stages VALUES(?,?,?)",(*ids,k))
            for k,deps in graph:
                for d in deps:conn.execute("INSERT INTO workflow_edges VALUES(?,?,?,?)",(*ids,k,d))
            self._audit(conn,sec,scope,"register_workflow","applied","graph_registered")
            return True
    def workflow_matches(self,w):
        if type(w) is not Workflow:return False
        ids=self._scope(task_scope(w.task))
        try:
            with self._transaction() as conn:return self._graph(conn,ids)==w.graph()
        except Exception:return False
    @staticmethod
    def _receipt(conn,ids,key):
        row=conn.execute("SELECT value_json FROM simulated_state WHERE principal=? AND task=? AND item_key=?",(*ids,key)).fetchone()
        if row is None:return 0
        try:v=json.loads(row["value_json"])
        except Exception:return None
        return 1 if type(v) is int and v==1 else None
    def _stage_status(self,conn,ids,key):
        g=self._graph(conn,ids)
        if g is None:return "workflow_unavailable"
        deps=dict(g)
        if type(key) is not str or key not in deps:return "unknown_stage"
        own=self._receipt(conn,ids,key)
        if own is None:return "receipt_unavailable"
        if own==1:return "stage_completed"
        receipts=[self._receipt(conn,ids,d) for d in deps[key]]
        if any(x is None for x in receipts):return "receipt_unavailable"
        if any(x!=1 for x in receipts):return "prerequisite_unmet"
        return "ready"
    def stage_status(self,scope,key):
        try:
            with self._transaction() as conn:return self._stage_status(conn,self._scope(scope),key)
        except Exception:return "workflow_unavailable"
    def _denial(self,conn,secret,ids,grant,request,tool,encoded,now):
        reason=super()._denial(conn,secret,ids,grant,request,tool,encoded,now)
        if reason:return reason
        if tool!="counter.add":return "unsupported_stage_effect"
        try:a=json.loads(encoded)
        except Exception:return "unsupported_stage_effect"
        if type(a.get("delta")) is not int or a["delta"]!=1:return "unsupported_stage_effect"
        status=self._stage_status(conn,ids,a.get("key"))
        return None if status=="ready" else status
class WorkflowAdapter(EpochAdapter):
    def __init__(self,*args,workflows,**kw):
        super().__init__(*args,**kw);self._workflows=workflows
    def open_session(self,scope,t):
        w=next((w for w in self._workflows if w.task is t),None)
        if w is None or not self._durable.workflow_matches(w):raise ValueError("durable workflow binding")
        return super().open_session(scope,t)
    def _refresh(self,token,b,r,op):
        if b.source is not True:
            self._durable.clear_observation();self._typed.revoke(token,r.identity,op)
            return Result("deny","unverified_source") if b.source is False else Result("review","source_unavailable")
        q=self._candidate.get();t=self._task_bindings.get(token_tag(token))
        try:
            if q is None or t is None or q[:2]!=(r.alias,op):raise ValueError("candidate")
            key=effect_key(project(Request(r.reference,op,q[2],q[3]),r.identity))
            status=self._durable.stage_status(task_scope(t),key)
        except Exception:status="workflow_unavailable"
        if status!="ready":
            self._durable.clear_observation();self._typed.revoke(token,r.identity,op)
            return Result("review" if status in ("workflow_unavailable","receipt_unavailable") else "deny",status)
        return super()._refresh(token,b,r,op)
def make_service(broker,workflows,resources,*,coordinator,monotonic=time.monotonic,port=0):
    if not isinstance(broker,WorkflowBroker) or type(coordinator) is not EpochCoordinator or coordinator._broker is not broker or type(workflows) is not tuple or not workflows or any(type(w) is not Workflow or w.task.principal.namespace!=coordinator.namespace for w in workflows):raise ValueError("trusted workflow configuration")
    tasks=tuple(w.task for w in workflows)
    if len({task_scope(t) for t in tasks})!=len(tasks):raise ValueError("duplicate task scopes")
    if type(resources) is not tuple or not resources or len(resources)>1024 or any(type(r) is not Resource or r.namespace!=coordinator.namespace for r in resources) or len({r.alias for r in resources})!=len(resources):raise ValueError("registry")
    registry=set(resources)
    if any(any(r not in registry for r,_ in t.delegation) for t in tasks):raise ValueError("unregistered delegated resource")
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((r.reference,r.identity) for r in resources),complete=True,monotonic=monotonic)
    adapter=WorkflowAdapter(typed,gateway,tasks,resources,coordinator,broker,monotonic=monotonic,workflows=workflows)
    host=HttpHost(adapter,monotonic=monotonic);return Service(host,adapter,make_server(host,port=port))
