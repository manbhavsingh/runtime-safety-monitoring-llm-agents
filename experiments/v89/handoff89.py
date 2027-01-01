"""Trusted host cancellation of exact fictional handoff with terminal verification."""
import json,math,sys,time
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
for v in ("v83","v79","v84","v88"):sys.path.insert(0,str(HERE.parent/v))
from observation83 import Host as ObservedHost,Runtime as ObservedRuntime,read_request,observe_http
from unify84 import Broker as PriorBroker
from provider88 import Provider,serve,submit,lookup,request_cancel,cancel_http,verify_cancellation
from outbox75 import provider_preview,Binding,valid_ticket,valid_value,verify_receipt,deny,unknown
from leased_context73 import ContextContract,ContextPlan,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,make_service,task_scope,encoded,digest,mac,matching,_hex,_lease,_principal
class Broker(PriorBroker):
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v89-handoff-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):
        return mac(self._secret(c),b"v89-provider-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):
        return mac(self._secret(c),b"v89-provider-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _reviewseal(self,c,ids,preview,receipt):
        return mac(self._secret(c),b"v89-observation-review",encoded([ids,preview,receipt]).encode("ascii"))
    def _handoff_seal(self,c,ids,preview,env,epoch,status):
        return mac(self._secret(c),b"v89-delivery",encoded([ids,preview,env,epoch,status]).encode("ascii"))
    def _historical_handoff(self,c,ids,p):
        r=self._handoff_row(c,ids);t=self._exact_outbox(c,ids,p);record=self._record(c,ids);obs=self._historical_observation(c,p)
        if r is None or t is None or obs is None or not self._valid(c,ids,record) or record["closed"]!=1 or self._obs_review(c,ids) is None or not matching(r["envelope_digest"],digest(t)) or not matching(r["preview"],self._preview(p,t,r["epoch"],obs)["fingerprint"]):return None
        return r,t
    def historical_ticket(self,p):
        if type(p) is not ContextPlan:return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._historical_handoff(c,ids,p)
                return x[1] if x is not None else None
        except Exception:return None
    def cancelled_ticket(self,p,*,fingerprint):
        if type(p) is not ContextPlan or not _hex(fingerprint):return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._historical_handoff(c,ids,p)
                return x[1] if x is not None and x[0]["status"]=="cancelled" and matching(x[0]["preview"],fingerprint) else None
        except Exception:return None
class Host(ObservedHost):
    def __init__(self,b,contracts,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not Broker or type(contracts) is not tuple or not 1<=len(contracts)<=128 or any(type(c) is not ContextContract or not b._valid_resolver(c.resolver) for c in contracts) or len({c.resolver.alias for c in contracts})!=len(contracts) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted handoff host")
        self.b=b;self.contracts={c.resolver.alias:c for c in contracts};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self.values={};self._last=-math.inf;self._lock=RLock()
class Runtime(ObservedRuntime):
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not Broker or not b.approved_context(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current approved context required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
def fetch(b,co,p,resource,port,*,expected_version):
    if type(b) is not Broker or type(co) is not PinnedCoordinator or co._broker is not b or not _principal(p) or p.namespace!=b.namespace or type(resource) is not Resource or resource.namespace!=p.namespace:return None
    try:
        target=b.provider_resources.get(resource.object);epoch=b.active_epoch()
        if target is None or epoch is None:return None
        ans=co.check(Binding(p.namespace,p.user,resource.object,"can_view","read"));b.clear_observation()
        if ans is not True:return None
        with b._transaction() as c:
            n=b._clock(c)
            if n is None or b._epoch(c)!=(epoch,False) or not _lease(n,n+b.source_ttl_ms["observed_state"]):return None
            req=read_request(b.provider_key,b.provider,target,digest([p.namespace,p.user]),epoch,n+b.source_ttl_ms["observed_state"])
        x=observe_http(port,req);receipt=x.get("receipt")
        f=b.import_observation(p,resource,req,receipt,expected_version=expected_version)
        return {"fact":f,"request":req,"receipt":receipt} if f is not None else None
    except Exception:return None
def worker(b,p,co,port,value):
    if type(b) is not Broker or type(p) is not ContextPlan or type(co) is not PinnedCoordinator or co._broker is not b:return deny()
    try:
        t=b.delivery_ticket(p)
        if t is None or not valid_value(value) or digest(value)!=t["payload_digest"]:return deny()
        principal=p.inner.task.principal;res=p.inner.tool.resource
        read=co.check(Binding(principal.namespace,principal.user,res.object,"can_view","read"));b.clear_observation()
        if read is not True or b.delivery_ticket(p)!=t:return deny()
        decision=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"));b.clear_observation()
        if decision is not True or b.delivery_ticket(p)!=t:return deny()
        x=submit(port,t,value)
        return verified_terminal(b,t,x,allow_committed=True)
    except Exception:return unknown()

def verified_terminal(b,t,x,*,allow_committed=False):
    if type(x) is not dict:return unknown()
    status=x.get("status");r=x.get("receipt")
    if status=="cancelled":return x if verify_cancellation(b.provider_key,t,r) else unknown()
    if status=="historical" or (allow_committed and status=="committed"):return x if verify_receipt(b.provider_key,t,r) else unknown()
    return deny() if status=="deny" else unknown()
def cancel_remote(b,p,port,*,fingerprint,confirmed):
    """Trusted host only. Persist local cancellation before the remote request."""
    if type(b) is not Broker or type(p) is not ContextPlan or confirmed is not True or not _hex(fingerprint):return deny()
    try:
        t=b.cancelled_ticket(p,fingerprint=fingerprint)
        if t is None:
            b.cancel_handoff(p,fingerprint=fingerprint,confirmed=True)
            # Another trusted retry may have committed the same local cancellation.
            t=b.cancelled_ticket(p,fingerprint=fingerprint)
        if t is None:return deny()
        x=verified_terminal(b,t,cancel_http(port,t,request_cancel(b.provider_key,t)))
        return x if x.get("status") in ("cancelled","historical") else unknown()
    except Exception:return unknown()
def reconcile_remote(b,p,port):
    """Read only; no absent or denied provider reply proves cancellation."""
    if type(b) is not Broker or type(p) is not ContextPlan:return unknown()
    try:
        t=b.historical_ticket(p)
        if t is None:return unknown()
        x=verified_terminal(b,t,lookup(port,t))
        return x if x.get("status") in ("cancelled","historical") else unknown()
    except Exception:return unknown()
