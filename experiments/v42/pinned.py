"""Exact trusted local OpenFGA authority binding, composed with V38.

Logical namespace is not a provider identity. Do not adopt an unpinned
database or rotate actual store/model in place. All data/effects fictional.
"""
from dataclasses import dataclass
from pathlib import Path
import json,re,sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v38"))
from recovery import (RecoverWorkflowBroker,RecoveryCoordinator,Intent,Task,Resource,Workflow,
    WorkflowAdapter,Gateway,ReviewFlow,IdentityHost,HttpHost,Service,make_server,
    task_scope,Engine,Binding,mac,matching)
from policy_authority import Store

_ULID=re.compile(r"[0-9A-Z]{26}\Z")
_SCHEMA="""CREATE TABLE IF NOT EXISTS authority_pin(
 singleton INTEGER PRIMARY KEY CHECK(singleton=1),
 authority_tag TEXT NOT NULL, seal TEXT NOT NULL)"""

@dataclass(frozen=True)
class Authority:
    namespace:str
    store_id:str
    model_id:str
    def __post_init__(self):
        if type(self.namespace) is not str or not 1<=len(self.namespace)<=512 or any(
            type(x) is not str or not _ULID.fullmatch(x) for x in (self.store_id,self.model_id)):
            raise ValueError("trusted exact authority identity")
    @classmethod
    def from_store(cls,store):
        if type(store) is not Store or type(store.engine) is not Engine:
            raise ValueError("trusted official local Store")
        return cls(store.namespace,store.store,store.model)
    def encode(self):
        return json.dumps([self.namespace,self.store_id,self.model_id],ensure_ascii=True,separators=(",",":")).encode("ascii")

@dataclass(frozen=True)
class _FrozenStore:
    engine:Engine
    store:str
    model:str
    namespace:str
    check=Store.check
    write=Store.write
    delete=Store.delete

class PinnedBroker(RecoverWorkflowBroker):
    def __init__(self,database,authority,**kw):
        if type(authority) is not Authority:raise ValueError("trusted exact authority")
        self._authority=authority
        super().__init__(database,authority.namespace,**kw)
        with self._transaction() as c:c.execute(_SCHEMA)
    def _pin_tag(self,c):
        return mac(self._secret(c),b"v42-authority",self._authority.encode())
    @staticmethod
    def _seal(sec,tag):
        return mac(sec,b"v42-authority-pin",tag.encode("ascii"))
    def _pinned(self,c):
        row=c.execute("SELECT authority_tag,seal FROM authority_pin WHERE singleton=1").fetchone()
        if row is None:return False
        return matching(row["authority_tag"],self._pin_tag(c)) and matching(
            row["seal"],self._seal(self._secret(c),row["authority_tag"]))
    def _epoch(self,c):
        if not self._pinned(c):return None
        return super()._epoch(c)
    def initialize_epoch(self):
        return False
    def initialize_authority(self):
        """Fresh only, atomically write pin + initial epoch. No repair/clobber."""
        with self._transaction() as c:
            if any(c.execute("SELECT 1 FROM "+t+" LIMIT 1").fetchone() is not None
                for t in ("authority_pin","policy_epoch","tasks","grants","policy_mutation_receipts")):
                return False
            tag=self._pin_tag(c)
            c.execute("INSERT INTO authority_pin VALUES(1,?,?)",(tag,self._seal(self._secret(c),tag)))
            c.execute("INSERT INTO policy_epoch VALUES(1,?,1,0)",(self._ns(c),))
            return True
    def authority_matches(self,authority):
        if type(authority) is not Authority or authority!=self._authority:return False
        return self.epoch_status() is not None
    def retain_observation(self,epoch,binding,*,authority=None):
        # Legacy namespace-only coordinator cannot establish positive evidence.
        if not self.authority_matches(authority):
            self.clear_observation();return False
        return super().retain_observation(epoch,binding)
    def _same_intent(self,intent):
        return type(intent) is Intent and (intent.namespace,intent.store_id,intent.model_id)==(
            self._authority.namespace,self._authority.store_id,self._authority.model_id)
    def begin_intent(self,intent):
        if not self._same_intent(intent):return None
        return super().begin_intent(intent)
    def pending_intent(self,intent):
        if not self._same_intent(intent):return None
        return super().pending_intent(intent)
    def _finish_intent(self,intent,rev,*,status):
        if not self._same_intent(intent):return False
        return super()._finish_intent(intent,rev,status=status)

class PinnedCoordinator(RecoveryCoordinator):
    def __init__(self,store,broker):
        authority=Authority.from_store(store)
        if not isinstance(broker,PinnedBroker) or not broker.authority_matches(authority):
            raise ValueError("store/model mismatch or unavailable pin")
        # The caller's descriptor is mutable; capture its exact identity.
        self._authority=authority
        frozen=_FrozenStore(store.engine,authority.store_id,authority.model_id,authority.namespace)
        super().__init__(frozen,broker)
    def check(self,binding):
        if type(binding) is not Binding or binding.store!=self.namespace:raise ValueError("trusted binding")
        with self._lock:
            self._broker.clear_observation()
            e=self._broker.active_epoch()
            if e is None or not self._broker.authority_matches(self._authority):return None
            try:decision=self._store.check(binding)
            except Exception:return None
            if type(decision) is not bool or self._broker.active_epoch()!=e:return None
            if decision and not self._broker.retain_observation(e,binding,authority=self._authority):return None
            return decision

def make_service(broker,workflows,resources,*,coordinator,monotonic=time.monotonic,port=0):
    if not isinstance(broker,PinnedBroker) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not broker or not broker.authority_matches(coordinator._authority):
        raise ValueError("pinned authority required")
    if type(workflows) is not tuple or not workflows or any(type(w) is not Workflow or w.task.principal.namespace!=coordinator.namespace for w in workflows):
        raise ValueError("trusted workflow configuration")
    tasks=tuple(w.task for w in workflows)
    if len({task_scope(t) for t in tasks})!=len(tasks):raise ValueError("duplicate scope")
    if type(resources) is not tuple or not resources or len(resources)>1024 or any(type(r) is not Resource or r.namespace!=coordinator.namespace for r in resources) or len({r.alias for r in resources})!=len(resources):
        raise ValueError("trusted registry")
    if any(any(r not in set(resources) for r,_ in t.delegation) for t in tasks):raise ValueError("unregistered resource")
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((r.reference,r.identity) for r in resources),complete=True,monotonic=monotonic)
    adapter=WorkflowAdapter(typed,gateway,tasks,resources,coordinator,broker,monotonic=monotonic,workflows=workflows)
    host=HttpHost(adapter,monotonic=monotonic);return Service(host,adapter,make_server(host,port=port))
