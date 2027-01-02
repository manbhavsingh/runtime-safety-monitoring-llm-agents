"""Opt-in exact compound review preserving V99 native epoch and policy checks."""
import sys,time,json
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
for v in ("v99","v98","v75"):sys.path.insert(0,str(HERE.parent/v))
import integrated99 as full
from integrated99 import (ContextPlan,ContextContract,FieldBinding,Resource,Resolver,Principal,Authority,Engine,PinnedCoordinator,Binding,make_server,make_service,task_scope,encoded,digest,mac,matching,_hex,_lease,_principal,key_matches,read_request,observe_http,epoch,native)
from outbox75 import provider_preview
class Broker(full.Broker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:c.execute("""CREATE TABLE IF NOT EXISTS compound_v103(principal TEXT NOT NULL,task TEXT NOT NULL,preview TEXT NOT NULL,plan_digest TEXT NOT NULL,epoch INTEGER NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))""")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag);return mac(self._secret(c),b"v103-compound-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):return mac(self._secret(c),b"v103-provider-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):return mac(self._secret(c),b"v103-provider-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _reviewseal(self,c,ids,preview,receipt):return mac(self._secret(c),b"v103-observation-review",encoded([ids,preview,receipt]).encode("ascii"))
    def _handoff_seal(self,c,ids,preview,env,epoch,status):return mac(self._secret(c),b"v103-delivery",encoded([ids,preview,env,epoch,status]).encode("ascii"))
    def _proof_seal(self,c,subject,key,version,fields):return mac(self._secret(c),b"v103-source",encoded([self.namespace,subject,key,version,fields]).encode("ascii"))
    def _compound_seal(self,c,ids,preview,plan,epoch):return mac(self._secret(c),b"v103-consent",encoded([ids,preview,plan,epoch]).encode("ascii"))
    def _compound_row(self,c,ids):
        r=c.execute("SELECT preview,plan_digest,epoch,seal FROM compound_v103 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or not _hex(r["preview"]) or not _hex(r["plan_digest"]) or type(r["epoch"]) is not int or r["epoch"]<1 or not matching(r["seal"],self._compound_seal(c,ids,r["preview"],r["plan_digest"],r["epoch"])):return None
        return r
    def _compound_preview(self,c,p,epoch_number):
        resource=self.provider_resources.get(p.inner.tool.resource.object);m=self._plan_observation(c,p)
        if resource is None or m is None:return None
        ids=self._scope(task_scope(p.inner.task));v=provider_preview(p.preview,p,self.provider,resource)
        v.update({"provider_observation":m,"consent":"single_explicit_exact_known_task_and_epoch","authorize_plan":True,"authorize_one_fresh_policy_local_intent":True,"authorize_actor_permanent_close_and_exact_handoff":True,"authorize_exact_provider_delivery_in_observed_activation_and_lease":True,"provider_operation_id":"op-"+digest([ids,p.fingerprint])[:40],"policy_epoch":epoch_number,"remote_success_requires_signed_receipt":True})
        return {**v,"fingerprint":digest(v)}
    def preview_compound(self,p):
        if type(p) is not ContextPlan or not self.context_current(p):return None
        try:
            with self._transaction() as c:
                ep=self._epoch(c)
                return self._compound_preview(c,p,ep[0]) if ep is not None and not ep[1] else None
        except Exception:return None
    def _intact(self,c,ids,p):
        r=self._compound_row(c,ids)
        if r is None or self._epoch(c)!=(r["epoch"],False) or not matching(r["plan_digest"],p.fingerprint):return False
        v=self._compound_preview(c,p,r["epoch"])
        return v is not None and matching(r["preview"],v["fingerprint"])
    def _active(self,c,ids):
        r=self._compound_row(c,ids)
        return r is not None and self._epoch(c)==(r["epoch"],False) and super()._active(c,ids)
    def bind_compound(self,p,*,fingerprint):
        if type(p) is not ContextPlan or not _hex(fingerprint):return False
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));ep=self._epoch(c);r=self._bound(c,ids);ctx=self._context_binding(c,ids)
                if ep is None or ep[1] or r is None or ctx is None or not matching(ctx["preview_digest"],p.fingerprint) or not super()._active(c,ids) or c.execute("SELECT 1 FROM compound_v103 WHERE principal=? AND task=?",ids).fetchone():return False
                v=self._compound_preview(c,p,ep[0]);t=json.loads(r["envelope"])
                if v is None or t["operation_id"]!=v["provider_operation_id"] or not matching(v["fingerprint"],fingerprint):return False
                c.execute("INSERT INTO compound_v103 VALUES(?,?,?,?,?,?)",(*ids,fingerprint,p.fingerprint,ep[0],self._compound_seal(c,ids,fingerprint,p.fingerprint,ep[0])));return True
        except Exception:return False
    def compound_current(self,p):
        if type(p) is not ContextPlan:return False
        try:
            with self._transaction() as c:return self._intact(c,self._scope(task_scope(p.inner.task)),p)
        except Exception:return False
    def _pre_handoff(self,c,ids,p):
        # Verify the exact compound consent in the same transaction as handoff.
        return super()._pre_handoff(c,ids,p) if self._intact(c,ids,p) else None
    def _current_delivery(self,c,ids,p):
        # The V99 _mint_epoch transaction invokes this check again.
        return super()._current_delivery(c,ids,p) if self._intact(c,ids,p) else None
class Host(full.ObservedHost):
    def __init__(self,b,contracts,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not Broker or type(contracts) is not tuple or not 1<=len(contracts)<=128 or any(type(c) is not ContextContract or not b._valid_resolver(c.resolver) for c in contracts) or len({c.resolver.alias for c in contracts})!=len(contracts) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted compound host")
        self.b=b;self.contracts={c.resolver.alias:c for c in contracts};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self.values={};self._last=-float("inf");self._lock=RLock()
    def approve(self,*a,**kw):return None
    def inspect_compound(self,tok,ticket):
        v=super().inspect(tok,ticket)
        return self.b.preview_compound(v.plan) if v is not None else None
    def approve_compound(self,tok,ticket,*,fingerprint,confirmed):
        if confirmed is not True or not _hex(fingerprint):return None
        with self._lock:
            v=super().inspect(tok,ticket);cv=self.inspect_compound(tok,ticket)
            if v is None or cv is None or not matching(fingerprint,cv["fingerprint"]):return None
            p=super().approve(tok,ticket,fingerprint=v.fingerprint,confirmed=True)
            return p if p is not None and self.b.bind_compound(p,fingerprint=fingerprint) else None
class Runtime(full.ObservedRuntime):
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not Broker or not b.approved_context(p) or not b.compound_current(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current compound approval required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
    def confirm(self,*a,**kw):raise ValueError("use protected compound runner")
    def commit_and_handoff(self,tok,ticket):
        p=self.plan
        if not self.b.compound_current(p) or not self.b.approved_context(p):return {"local":"deny","handoff":False}
        v=self.inspect(tok,ticket)
        if v is None or v.preview.get("local_effect_semantics")!="dispatch_intent_only":return {"local":"deny","handoff":False}
        d=super().confirm(tok,ticket,fingerprint=v.fingerprint,confirmed=True)
        if d.applied is not True:return {"local":d.status,"handoff":False}
        hv=self.b.preview_handoff(p)
        ok=hv is not None and self.b.confirm_handoff(p,fingerprint=hv["fingerprint"],confirmed=True)
        return {"local":"intent_committed","handoff":bool(ok)}
# Exact Broker class guard at these trusted entrypoints; native/source
# signature, actual policy and epoch checks are unchanged from V99.
def fetch_native(b,co,p,resource,port,issuer,*,expected_version):
    if type(b) is not Broker or type(co) is not PinnedCoordinator or co._broker is not b or not key_matches(issuer,b.issuer) or not _principal(p) or p.namespace!=b.namespace or type(resource) is not Resource or resource.namespace!=p.namespace:return None
    try:
        target=b.provider_resources.get(resource.object);epoch=b.active_epoch()
        if target is None or epoch is None:return None
        ans=co.check(Binding(p.namespace,p.user,resource.object,"can_view","read"));b.clear_observation()
        if ans is not True:return None
        with b._transaction() as c:
            n=b._clock(c)
            if n is None or b._epoch(c)!=(epoch,False) or not _lease(n,n+b.source_ttl_ms["observed_state"]):return None
            req=read_request(issuer,b.provider,target,digest([p.namespace,p.user]),epoch,n+b.source_ttl_ms["observed_state"])
        x=observe_http(port,req);receipt=x.get("receipt")
        f=b.import_native(p,resource,req,receipt,expected_version=expected_version)
        return {"fact":f,"request":req,"receipt":receipt} if f is not None else None
    except Exception:return None
def issue_epoch(b,p,co,issuer,port):
    if type(b) is not Broker or type(p) is not ContextPlan or type(co) is not PinnedCoordinator or co._broker is not b or not key_matches(issuer,b.issuer):return None
    try:
        t=b._pending_internal(p)
        if t is None:return None
        principal=p.inner.task.principal;res=p.inner.tool.resource
        a=co.check(Binding(principal.namespace,principal.user,res.object,"can_view","read"));b.clear_observation()
        if a is not True or b._pending_internal(p)!=t:return None
        w=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"));b.clear_observation()
        if w is not True:return None
        status=epoch.status_http(port)
        return b._mint_epoch(p,issuer,t,status)
    except Exception:return None
def reconcile_epoch(b,p,port):
    if type(b) is not Broker or type(p) is not ContextPlan:return native.unknown()
    try:
        pair=b.pair(p)
        if pair is None:return native.unknown()
        t=pair["ticket"];x=native.lookup(port,t);k=x.get("status")
        return x if k in ("cancelled","historical") and native.verify_terminal(b.receipt,t,x,k) else native.unknown()
    except Exception:return native.unknown()

Provider=full.Provider
start=full.start
stop=full.stop
epoch_worker=full.epoch_worker
