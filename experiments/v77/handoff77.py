"""Explicit closed-actor delivery handoff, separate from normal closure."""
import json,math,sys,time
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v75"))
from outbox75 import (Broker as BaseBroker,Host as BaseHost,Runtime as BaseRuntime,Provider,serve,reconcile,ContextContract,ContextPlan,
    PinnedCoordinator,task_scope,encoded,digest,mac,matching,_hex,provider_preview,valid_ticket,verify_receipt,valid_value,submit,
    make_service,Binding,deny,unknown)
class Broker(BaseBroker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS delivery_handoff_v77(principal TEXT NOT NULL,task TEXT NOT NULL,preview TEXT NOT NULL,envelope_digest TEXT NOT NULL,epoch INTEGER NOT NULL,status TEXT NOT NULL CHECK(status IN ('pending','cancelled')),seal TEXT NOT NULL,PRIMARY KEY(principal,task))""")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v77-handoff-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):
        return mac(self._secret(c),b"v77-provider-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):
        return mac(self._secret(c),b"v77-provider-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _exact_outbox(self,c,ids,p):
        r=self._bound(c,ids)
        if r is None or not matching(r["preview"],p.fingerprint):return None
        o=c.execute("SELECT envelope,seal FROM provider_outbox_v75 WHERE principal=? AND task=?",ids).fetchone()
        if o is None or not matching(o["seal"],self._oseal(c,ids,r["preview"],o["envelope"])):return None
        t=json.loads(o["envelope"])
        if not valid_ticket(self.provider_key,t) or encoded({k:v for k,v in t.items() if k!="signature"})!=r["envelope"] or not matching(r["review_digest"],digest(provider_preview(p.preview,p,t["provider"],t["resource"]))):return None
        return t
    def _handoff_seal(self,c,ids,preview,env,epoch,status):
        return mac(self._secret(c),b"v77-delivery",encoded([ids,preview,env,epoch,status]).encode("ascii"))
    def _handoff_row(self,c,ids):
        r=c.execute("SELECT preview,envelope_digest,epoch,status,seal FROM delivery_handoff_v77 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or not _hex(r["preview"]) or not _hex(r["envelope_digest"]) or type(r["epoch"]) is not int or r["epoch"]<1 or r["status"] not in ("pending","cancelled"):return None
        return r if matching(r["seal"],self._handoff_seal(c,ids,r["preview"],r["envelope_digest"],r["epoch"],r["status"])) else None
    def _preview(self,p,t,epoch):
        v={**provider_preview(p.preview,p,t["provider"],t["resource"]),"actor_task_effect":"permanently_closed","delivery_authority":"separate_bounded_handoff","envelope_digest":digest(t),"operation_id":t["operation_id"],"policy_epoch":epoch}
        return {**v,"fingerprint":digest(v)}
    def _pre_handoff(self,c,ids,p):
        if not self._active(c,ids) or c.execute("SELECT 1 FROM delivery_handoff_v77 WHERE principal=? AND task=?",ids).fetchone():return None
        e=self._epoch(c);ctx=self._context_binding(c,ids);t=self._exact_outbox(c,ids,p);n=self._clock(c)
        if e is None or e[1] or ctx is None or not matching(ctx["preview_digest"],p.fingerprint) or t is None or n is None or n>=t["expires_ms"]:return None
        if self.provider_resources.get(p.inner.tool.resource.object)!=t["resource"]:return None
        return t,e[0]
    def preview_handoff(self,p):
        if type(p) is not ContextPlan:return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._pre_handoff(c,ids,p)
                return self._preview(p,*x) if x is not None else None
        except Exception:return None
    def _before_handoff_commit(self):pass
    def confirm_handoff(self,p,*,fingerprint,confirmed):
        if type(p) is not ContextPlan or confirmed is not True or not _hex(fingerprint):return False
        try:
            scope=task_scope(p.inner.task)
            with self._transaction() as c:
                ids=self._scope(scope);x=self._pre_handoff(c,ids,p)
                if x is None or not matching(fingerprint,self._preview(p,*x)["fingerprint"]):return False
                t,epoch=x;env=digest(t)
                c.execute("INSERT INTO delivery_handoff_v77 VALUES(?,?,?,?,?,?,?)",(*ids,fingerprint,env,epoch,"pending",self._handoff_seal(c,ids,fingerprint,env,epoch,"pending")))
                if c.execute("UPDATE tasks SET closed=1 WHERE principal=? AND task=? AND closed=0",ids).rowcount!=1:raise RuntimeError("close race")
                c.execute("UPDATE grants SET status='revoked' WHERE principal=? AND task=? AND status='active'",ids)
                self._audit(c,self._secret(c),scope,"delivery_handoff","applied","actor_closed_separate_delivery")
                self._before_handoff_commit()
                return True
        except Exception:return False
    def cancel_handoff(self,p,*,fingerprint,confirmed):
        if type(p) is not ContextPlan or confirmed is not True or not _hex(fingerprint):return False
        try:
            scope=task_scope(p.inner.task)
            with self._transaction() as c:
                ids=self._scope(scope);row=self._handoff_row(c,ids);t=self._exact_outbox(c,ids,p)
                if row is None or row["status"]!="pending" or t is None or not matching(row["preview"],fingerprint) or not matching(row["envelope_digest"],digest(t)) or not matching(fingerprint,self._preview(p,t,row["epoch"])["fingerprint"]):return False
                sig=self._handoff_seal(c,ids,row["preview"],row["envelope_digest"],row["epoch"],"cancelled")
                if c.execute("UPDATE delivery_handoff_v77 SET status='cancelled',seal=? WHERE principal=? AND task=? AND status='pending'",(sig,*ids)).rowcount!=1:return False
                self._audit(c,self._secret(c),scope,"delivery_handoff","applied","delivery_cancelled");return True
        except Exception:return False
    def delivery_ticket(self,p):
        if type(p) is not ContextPlan:return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));r=self._handoff_row(c,ids);t=self._exact_outbox(c,ids,p)
                record=self._record(c,ids);ctx=self._context_binding(c,ids);e=self._epoch(c);n=self._clock(c)
                if r is None or r["status"]!="pending" or t is None or not self._valid(c,ids,record) or record["closed"]!=1 or ctx is None or e!=(r["epoch"],False) or n is None or n>=t["expires_ms"]:return None
                if not matching(ctx["preview_digest"],p.fingerprint) or not matching(r["envelope_digest"],digest(t)) or not matching(r["preview"],self._preview(p,t,r["epoch"])["fingerprint"]) or self.provider_resources.get(p.inner.tool.resource.object)!=t["resource"]:return None
                return t
        except Exception:return None
class Host(BaseHost):
    def __init__(self,b,contracts,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not Broker or type(contracts) is not tuple or not 1<=len(contracts)<=128 or any(type(c) is not ContextContract or not b._valid_resolver(c.resolver) for c in contracts) or len({c.resolver.alias for c in contracts})!=len(contracts) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted handoff host")
        self.b=b;self.contracts={c.resolver.alias:c for c in contracts};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self.values={};self._last=-math.inf;self._lock=RLock()
class Runtime(BaseRuntime):
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not Broker or not b.approved_context(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current approved context required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
def worker(b,p,co,port,value):
    if type(b) is not Broker or type(p) is not ContextPlan or type(co) is not PinnedCoordinator or co._broker is not b:return deny()
    try:
        t=b.delivery_ticket(p)
        if t is None or not valid_value(value) or digest(value)!=t["payload_digest"]:return deny()
        principal=p.inner.task.principal;res=p.inner.tool.resource
        decision=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"));b.clear_observation()
        if decision is not True or b.delivery_ticket(p)!=t:return deny()
        x=submit(port,t,value)
        if x.get("status") in ("committed","historical") and not verify_receipt(b.provider_key,t,x.get("receipt")):return unknown()
        return x
    except Exception:return unknown()
