"""Host-only mediated policy mutation fence around local fictional effects.

This serializes only voluntarily mediated mutations in this process. It does
not make independently writable remote policy/service datastores atomic.
"""
from contextlib import contextmanager
from pathlib import Path
import sys
from threading import RLock
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v22"))
from live_policy import PolicyAdapter,Context,IdentityHost,Gateway,ReviewFlow,HttpHost,Service,make_server
from policy_authority import Binding

class Coordinator:
    def __init__(self,store):
        if type(getattr(store,"namespace",None)) is not str or not all(callable(getattr(store,m,None)) for m in ("check","write","delete")):
            raise ValueError("trusted local policy store")
        self._store=store;self.namespace=store.namespace;self._lock=RLock();self._epoch=0;self._healthy=True
    @property
    def epoch(self):
        with self._lock:return self._epoch
    @contextmanager
    def fence(self):
        with self._lock:yield self._epoch
    def check(self,binding):
        if type(binding) is not Binding or binding.store!=self.namespace:raise ValueError("trusted store binding")
        with self._lock:
            if not self._healthy:return None
            try:value=self._store.check(binding)
            except Exception:return None
            return value if type(value) is bool else None
    def _mutate(self,method,tuples):
        if type(tuples) is not list or not 1<=len(tuples)<=100:
            raise ValueError("bounded local relationship mutation")
        for t in tuples:
            if type(t) is not dict or set(t)!={"user","relation","object"} or any(type(v) is not str or not v or len(v)>512 for v in t.values()):
                raise ValueError("invalid fictional relationship tuple")
        # Freeze exact tuple before acquiring fence; no arbitrary adapter callbacks.
        snapshot=[dict(t) for t in tuples]
        with self._lock:
            if not self._healthy:return "unknown"
            try:getattr(self._store,method)(snapshot)
            except Exception:
                # The operation may have happened even when its response was lost.
                self._healthy=False;return "unknown"
            self._epoch+=1;return "committed"
    def write(self,tuples):return self._mutate("write",tuples)
    def delete(self,tuples):return self._mutate("delete",tuples)

class FencedAdapter(PolicyAdapter):
    def __init__(self,typed,gateway,contexts,coordinator,*,monotonic=time.monotonic):
        super().__init__(typed,gateway,contexts,monotonic=monotonic);self._coord=coordinator
    def submit(self,token,proposal):
        with self._coord.fence():return super().submit(token,proposal)
    def confirm(self,token,ticket,*,confirmed):
        with self._coord.fence():return super().confirm(token,ticket,confirmed=confirmed)

def make_service(broker,contexts,*,coordinator,monotonic=time.monotonic,port=0):
    if type(coordinator) is not Coordinator or type(contexts) is not tuple or not contexts:
        raise ValueError("trusted coordinator and contexts required")
    if any(type(c) is not Context or c.checker!=coordinator.check or c.binding.store!=coordinator.namespace for c in contexts):
        raise ValueError("every context must use the mediated policy coordinator")
    gateway=Gateway(broker,monotonic=monotonic);flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,tuple((c.reference,c.identity) for c in contexts),complete=True,monotonic=monotonic)
    adapter=FencedAdapter(typed,gateway,contexts,coordinator,monotonic=monotonic)
    host=HttpHost(adapter,monotonic=monotonic)
    return Service(host,adapter,make_server(host,port=port))
