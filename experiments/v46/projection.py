"""Bounded host-owned field projection; all records and effects fictional."""
from dataclasses import dataclass
import json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v43"))
from dataflow import DataflowBroker,FlowSpec,encoded,seal,exact_key,valid_value,task_scope,matching
from durable_broker import DurableBroker
_FIELD=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
_SCHEMA="""CREATE TABLE IF NOT EXISTS projection_meta(
 principal TEXT NOT NULL,task TEXT NOT NULL,fields_json TEXT NOT NULL,seal TEXT NOT NULL,
 PRIMARY KEY(principal,task),FOREIGN KEY(principal,task) REFERENCES dataflow_meta(principal,task))"""
def fields(xs):
    if type(xs) is not tuple or not 1<=len(xs)<=32 or any(type(x) is not str or not _FIELD.fullmatch(x) for x in xs) or len(set(xs))!=len(xs):
        raise ValueError("explicit unique field list")
    return tuple(sorted(xs))
def record_json(v):
    if type(v) is not dict or not 1<=len(v)<=32 or any(type(k) is not str or not _FIELD.fullmatch(k) or type(x) is not str or len(x)>512 for k,x in v.items()):
        raise ValueError("bounded flat fictional record")
    raw=json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"))
    if not valid_value(raw):raise ValueError("record too large")
    return raw
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate field")
        out[k]=v
    return out
def parse_record(raw):
    if not valid_value(raw):raise ValueError("bounded record")
    r=json.loads(raw,object_pairs_hook=unique)
    if record_json(r)!=raw:raise ValueError("noncanonical record")
    return r
def project_record(raw,allow):
    try:
        r=parse_record(raw)
        if any(k not in r for k in allow):return None
        return record_json({k:r[k] for k in allow})
    except (ValueError,TypeError,RecursionError):return None

@dataclass(frozen=True)
class ProjectionSpec:
    flow:FlowSpec
    allowed_fields:tuple
    def __post_init__(self):
        if type(self.flow) is not FlowSpec:raise ValueError("trusted flow")
        object.__setattr__(self,"allowed_fields",fields(self.allowed_fields))

class ProjectionBroker(DataflowBroker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:c.execute(_SCHEMA)
    def _field_seal(self,c,ids,cfg,raw):
        read,dst=cfg
        return seal(self._secret(c),b"v46-projection",ids,read,dst.namespace,dst.alias,dst.object,raw)
    def _fields(self,c,ids):
        cfg=self._config(c,ids);r=c.execute("SELECT fields_json,seal FROM projection_meta WHERE principal=? AND task=?",ids).fetchone()
        if cfg is None or r is None or type(r["fields_json"]) is not str or len(r["fields_json"])>2304:return None
        raw=r["fields_json"]
        if not matching(r["seal"],self._field_seal(c,ids,cfg,raw)):return None
        try:
            values=json.loads(raw)
            if type(values) is not list:return None
            out=fields(tuple(values))
            return out if encoded(out)==raw else None
        except (ValueError,TypeError,RecursionError):return None
    def _active(self,c,ids):
        return super()._active(c,ids) and self._fields(c,ids) is not None
    def register_projection(self,p):
        if type(p) is not ProjectionSpec:raise ValueError("trusted projection")
        if not super().register_flow(p.flow):return False
        scope=task_scope(p.flow.task);ids=self._scope(scope)
        with self._transaction() as c:
            cfg=self._config(c,ids)
            if cfg!=(p.flow.read_key,p.flow.destination) or not super()._active(c,ids):return False
            old=c.execute("SELECT 1 FROM projection_meta WHERE principal=? AND task=?",ids).fetchone()
            if old:return self._fields(c,ids)==p.allowed_fields
            if c.execute("SELECT 1 FROM grants WHERE principal=? AND task=? LIMIT 1",ids).fetchone() or c.execute("SELECT 1 FROM simulated_state WHERE principal=? AND task=? LIMIT 1",ids).fetchone():return False
            raw=encoded(p.allowed_fields)
            c.execute("INSERT INTO projection_meta VALUES(?,?,?,?)",(*ids,raw,self._field_seal(c,ids,cfg,raw)))
            self._audit(c,self._secret(c),scope,"register_projection","applied","fields_registered");return True
    def seed_source(self,*a,**kw):
        raise ValueError("trusted typed record required")
    def seed_record(self,p,record):
        if type(p) is not ProjectionSpec:raise ValueError("trusted projection")
        raw=record_json(record);ids=self._scope(task_scope(p.flow.task))
        with self._transaction() as c:
            state=self._epoch(c)
            if state is None or state[1] or not self._active(c,ids) or self._fields(c,ids)!=p.allowed_fields or self._config(c,ids)!=(p.flow.read_key,p.flow.destination):return False
            sig=seal(self._secret(c),b"v43-source",ids,p.flow.read_key,raw)
            c.execute("INSERT INTO dataflow_source VALUES(?,?,?,?) ON CONFLICT(principal,task) DO UPDATE SET value=excluded.value,seal=excluded.seal",(*ids,raw,sig))
            return True
    def _snapshot(self,c,ids,cfg):
        base=super()._snapshot(c,ids,cfg);allow=self._fields(c,ids)
        if base is None or allow is None:return None
        # Projection is validated as the canonical selected-only record.
        return base if project_record(base[1],allow)==base[1] else None
    def _stage_status(self,c,ids,key):
        allow=self._fields(c,ids);cfg=self._config(c,ids)
        if allow is None or cfg is None:return "workflow_unavailable"
        status=super()._stage_status(c,ids,key)
        if key==cfg[0] and status=="ready" and project_record(self._source(c,ids,key),allow) is None:return "receipt_unavailable"
        return status
    def _apply(self,c,ids,tool,args):
        cfg=self._config(c,ids);allow=self._fields(c,ids)
        if cfg is None or allow is None:raise ValueError("projection unavailable")
        key,dst=cfg
        if args["key"]==key:
            value=project_record(self._source(c,ids,key),allow);state=self._epoch(c)
            if value is None or state is None or state[1]:raise ValueError("source projection unavailable")
            wk=exact_key(dst,value);vals=(key,dst.namespace,dst.alias,dst.object,state[0],value,wk)
            c.execute("INSERT INTO dataflow_snapshots VALUES(?,?,?,?,?,?)",(*ids,state[0],value,wk,seal(self._secret(c),b"v43-snapshot",ids,*vals)))
        # DurableBroker's actual counter change shares the snapshot transaction.
        DurableBroker._apply(c,ids,tool,args)
