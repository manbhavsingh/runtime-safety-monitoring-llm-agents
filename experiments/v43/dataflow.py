"""Runtime-derived exact COPY lineage over pinned local fictional authority.

Source content is a trusted simulated application record. It is not supplied
by the agent or stored in the registered task literal. The receipt and read
counter commit together. No real provider data or effect.
"""
from dataclasses import dataclass
import json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v42"))
from pinned import PinnedBroker,Task,Resource,Workflow,task_scope,mac,matching
from recovery import Stage,Request,project,effect_key
HEX=re.compile(r"[0-9a-f]{64}\Z")
_SCHEMA=(
"""CREATE TABLE IF NOT EXISTS dataflow_meta(
 principal TEXT NOT NULL,task TEXT NOT NULL,read_key TEXT NOT NULL,destination TEXT NOT NULL,seal TEXT NOT NULL,
 PRIMARY KEY(principal,task),FOREIGN KEY(principal,task) REFERENCES workflow_meta(principal,task))""",
"""CREATE TABLE IF NOT EXISTS dataflow_source(
 principal TEXT NOT NULL,task TEXT NOT NULL,value TEXT NOT NULL,seal TEXT NOT NULL,
 PRIMARY KEY(principal,task),FOREIGN KEY(principal,task) REFERENCES dataflow_meta(principal,task))""",
"""CREATE TABLE IF NOT EXISTS dataflow_snapshots(
 principal TEXT NOT NULL,task TEXT NOT NULL,revision INTEGER NOT NULL,value TEXT NOT NULL,
 write_key TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task),
 FOREIGN KEY(principal,task) REFERENCES dataflow_meta(principal,task))""")
def encoded(x):
    return json.dumps(x,ensure_ascii=True,separators=(",",":"))
def seal(sec,domain,ids,*values):
    return mac(sec,domain,encoded([*ids,*values]).encode("ascii"))
def valid_value(v):return type(v) is str and len(v)<=1024
def exact_key(dst,value):
    return effect_key(project(Request(dst.reference,"write","dataflow-copy",value),dst.identity))

@dataclass(frozen=True)
class FlowSpec:
    task:Task
    source:Resource
    destination:Resource
    def __post_init__(self):
        if type(self.task) is not Task or type(self.source) is not Resource or type(self.destination) is not Resource or self.source.identity==self.destination.identity or self.source.alias==self.destination.alias or self.task.delegation is None or set(self.task.delegation)!={(self.source,"read"),(self.destination,"write")}:
            raise ValueError("explicit distinct read and copy destination")
    def workflow(self):
        return Workflow(self.task,(Stage("source",self.source,"read",None),))
    @property
    def read_key(self):return self.workflow().stages[0].key
    @property
    def destination_json(self):
        r=self.destination;return encoded([r.namespace,r.alias,r.object])

class DataflowBroker(PinnedBroker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:
            for sql in _SCHEMA:c.execute(sql)
    def _config(self,c,ids):
        row=c.execute("SELECT * FROM dataflow_meta WHERE principal=? AND task=?",ids).fetchone()
        if row is None:return None
        key=row["read_key"];raw=row["destination"]
        if type(key) is not str or not HEX.fullmatch(key) or type(raw) is not str or len(raw)>4096:return None
        if not matching(row["seal"],seal(self._secret(c),b"v43-flow",ids,key,raw)):return None
        try:
            a=json.loads(raw)
            if type(a) is not list or len(a)!=3 or a[0]!=self.namespace:return None
            dst=Resource(*a)
        except (ValueError,TypeError,RecursionError):return None
        if self._graph(c,ids)!=((key,()),):return None
        return key,dst
    def _active(self,c,ids):
        return super()._active(c,ids) and self._config(c,ids) is not None
    def register_flow(self,f):
        if type(f) is not FlowSpec:raise ValueError("trusted flow")
        if not super().register_workflow(f.workflow()):return False
        scope=task_scope(f.task);ids=self._scope(scope)
        with self._transaction() as c:
            existing=c.execute("SELECT 1 FROM dataflow_meta WHERE principal=? AND task=?",ids).fetchone()
            if existing:return self._config(c,ids)==(f.read_key,f.destination) and super()._active(c,ids)
            if not super()._active(c,ids):return False
            if c.execute("SELECT 1 FROM grants WHERE principal=? AND task=? LIMIT 1",ids).fetchone() or c.execute("SELECT 1 FROM simulated_state WHERE principal=? AND task=? LIMIT 1",ids).fetchone():return False
            sec=self._secret(c);raw=f.destination_json
            c.execute("INSERT INTO dataflow_meta VALUES(?,?,?,?,?)",(*ids,f.read_key,raw,seal(sec,b"v43-flow",ids,f.read_key,raw)))
            self._audit(c,sec,scope,"register_dataflow","applied","copy_registered")
            return True
    def seed_source(self,f,value):
        """Trusted local fixture update, not agent data or a real connector."""
        if type(f) is not FlowSpec or not valid_value(value):raise ValueError("trusted fixture value")
        ids=self._scope(task_scope(f.task))
        with self._transaction() as c:
            state=self._epoch(c)
            if state is None or state[1] or not self._active(c,ids) or self._config(c,ids)!=(f.read_key,f.destination):return False
            sig=seal(self._secret(c),b"v43-source",ids,f.read_key,value)
            c.execute("INSERT INTO dataflow_source VALUES(?,?,?,?) ON CONFLICT(principal,task) DO UPDATE SET value=excluded.value,seal=excluded.seal",(*ids,value,sig))
            return True
    def _source(self,c,ids,key):
        r=c.execute("SELECT value,seal FROM dataflow_source WHERE principal=? AND task=?",ids).fetchone()
        if r is None or not valid_value(r["value"]):return None
        return r["value"] if matching(r["seal"],seal(self._secret(c),b"v43-source",ids,key,r["value"])) else None
    def _snapshot(self,c,ids,config):
        if config is None:return None
        read_key,dst=config
        r=c.execute("SELECT * FROM dataflow_snapshots WHERE principal=? AND task=?",ids).fetchone()
        if r is None or type(r["revision"]) is not int or r["revision"]<=0 or not valid_value(r["value"]):return None
        key=exact_key(dst,r["value"])
        if not matching(r["write_key"],key):return None
        vals=(read_key,dst.namespace,dst.alias,dst.object,r["revision"],r["value"],key)
        if not matching(r["seal"],seal(self._secret(c),b"v43-snapshot",ids,*vals)):return None
        if self._receipt(c,ids,read_key)!=1:return None
        return r["revision"],r["value"],key
    def read_result(self,scope):
        """Trusted host only. Return actual committed fictional snapshot."""
        try:
            with self._transaction() as c:
                ids=self._scope(scope);state=self._epoch(c)
                if state is None or state[1] or not self._active(c,ids):return None
                snap=self._snapshot(c,ids,self._config(c,ids))
                return snap[1] if snap is not None and state==(snap[0],False) else None
        except Exception:return None
    def _stage_status(self,c,ids,key):
        cfg=self._config(c,ids)
        if cfg is None:return "workflow_unavailable"
        read_key,_=cfg
        if key==read_key:
            prior=super()._stage_status(c,ids,key)
            if prior=="ready" and self._source(c,ids,read_key) is None:return "receipt_unavailable"
            return prior
        receipt=self._receipt(c,ids,read_key)
        if receipt==0:return "prerequisite_unmet"
        if receipt!=1:return "receipt_unavailable"
        snap=self._snapshot(c,ids,cfg)
        if snap is None:return "receipt_unavailable"
        state=self._epoch(c)
        if state is None or state[1]:return "workflow_unavailable"
        if state[0]!=snap[0]:return "stale_dataflow_epoch"
        if key!=snap[2]:return "unknown_stage"
        own=self._receipt(c,ids,key)
        if own is None:return "receipt_unavailable"
        return "stage_completed" if own==1 else "ready"
    def _apply(self,c,ids,tool,args):
        cfg=self._config(c,ids)
        if cfg is None:raise ValueError("flow unavailable")
        key,dst=cfg
        if args["key"]==key:
            value=self._source(c,ids,key);state=self._epoch(c)
            if value is None or state is None or state[1]:raise ValueError("source unavailable")
            wk=exact_key(dst,value)
            vals=(key,dst.namespace,dst.alias,dst.object,state[0],value,wk)
            c.execute("INSERT INTO dataflow_snapshots VALUES(?,?,?,?,?,?)",(*ids,state[0],value,wk,seal(self._secret(c),b"v43-snapshot",ids,*vals)))
        super()._apply(c,ids,tool,args)
