"""Policy-gated transactional dispatch intent + read-only fictional provider reconciliation."""
import json,math,sys,time,http.client
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from http.server import ThreadingHTTPServer
HERE=Path(__file__).resolve().parent
for v in ("v73","v74"):sys.path.insert(0,str(HERE.parent/v))
from leased_context73 import (FactBroker,ContextHost,ContextRuntime,ContextContract,ContextPlan,Principal,Engine,Authority,
    PinnedCoordinator,make_service,task_scope,encoded,digest,mac,matching,_hex)
from policy_authority import Binding
from provider74 import (Provider as BaseProvider,Handler,valid_ticket,verify_receipt,sign,valid_value,submit,strict_pairs,enc,
    deny,unknown,_id,_key)
class Broker(FactBroker):
    def __init__(self,*a,provider,provider_key,provider_resources,**kw):
        if not _id(provider) or not _key(provider_key) or type(provider_resources) is not dict or not provider_resources or any(type(k) is not str or not _id(v) for k,v in provider_resources.items()) or len(set(provider_resources.values()))!=len(provider_resources):raise ValueError("protected fictional provider configuration")
        self.provider=provider;self.provider_key=provider_key;self.provider_resources=dict(provider_resources)
        super().__init__(*a,**kw)
        with self._transaction() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS provider_binding_v75(principal TEXT NOT NULL,task TEXT NOT NULL,preview TEXT NOT NULL,review_digest TEXT NOT NULL,envelope TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))""")
            c.execute("""CREATE TABLE IF NOT EXISTS provider_outbox_v75(principal TEXT NOT NULL,task TEXT NOT NULL,envelope TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))""")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v75-provider-binding",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):
        return mac(self._secret(c),b"v75-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):
        return mac(self._secret(c),b"v75-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _bound(self,c,ids):
        r=c.execute("SELECT preview,review_digest,envelope,seal FROM provider_binding_v75 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or not _hex(r["preview"]) or not _hex(r["review_digest"]) or not matching(r["seal"],self._bseal(c,ids,r["preview"],r["review_digest"],r["envelope"])):return None
        t=json.loads(r["envelope"])
        if "signature" in t or not valid_ticket(self.provider_key,{**t,"signature":sign(self.provider_key,b"v74-commit",t)}) or t["provider"]!=self.provider or encoded(t)!=r["envelope"]:return None
        return r
    def _active(self,c,ids):return super()._active(c,ids) and self._bound(c,ids) is not None
    def bind_provider(self,p,*,review_digest):
        if type(p) is not ContextPlan:return False
        args=p.preview["arguments"]
        if type(args) is not dict or set(args)!={"target","value","expected_version"} or not valid_value(args["value"]) or type(args["expected_version"]) is not int or not 1<=args["expected_version"]<2**63-1:return False
        resource=self.provider_resources.get(p.inner.tool.resource.object)
        if resource is None or not matching(review_digest,digest(provider_preview(p.preview,p,self.provider,resource))):return False
        ids=self._scope(task_scope(p.inner.task))
        with self._transaction() as c:
            r=self._context_binding(c,ids)
            if r is None or not super()._active(c,ids) or not matching(r["preview_digest"],p.fingerprint) or self._graph(c,ids)!=p.inner.workflow.graph():return False
            if c.execute("SELECT 1 FROM provider_binding_v75 WHERE principal=? AND task=?",ids).fetchone():return False
            t={"provider":self.provider,"resource":resource,"operation":"replace","operation_id":"op-"+digest([ids,p.fingerprint])[:40],
               "expected_version":args["expected_version"],"payload_digest":digest(args["value"]),
               "expires_ms":min(f.ref.expires_ms for _,f in p.facts)}
            if not valid_ticket(self.provider_key,{**t,"signature":sign(self.provider_key,b"v74-commit",t)}):return False
            raw=encoded(t);c.execute("INSERT INTO provider_binding_v75 VALUES(?,?,?,?,?,?)",(*ids,p.fingerprint,review_digest,raw,self._bseal(c,ids,p.fingerprint,review_digest,raw)))
            return True
    def _apply(self,c,ids,tool,args):
        r=self._bound(c,ids)
        if r is None or not self._active(c,ids):raise ValueError("provider binding unavailable")
        t=json.loads(r["envelope"]);n=self._clock(c)
        if n is None or n>=t["expires_ms"]:raise ValueError("provider intent expired")
        super()._apply(c,ids,tool,args)
        t["signature"]=sign(self.provider_key,b"v74-commit",t);raw=encoded(t)
        c.execute("INSERT INTO provider_outbox_v75 VALUES(?,?,?,?)",(*ids,raw,self._oseal(c,ids,r["preview"],raw)))
    def outbox(self,p):
        if type(p) is not ContextPlan:return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));r=self._bound(c,ids)
                if r is None or not matching(r["preview"],p.fingerprint):return None
                o=c.execute("SELECT envelope,seal FROM provider_outbox_v75 WHERE principal=? AND task=?",ids).fetchone()
                if o is None or not matching(o["seal"],self._oseal(c,ids,r["preview"],o["envelope"])):return None
                t=json.loads(o["envelope"])
                if not valid_ticket(self.provider_key,t) or encoded({k:v for k,v in t.items() if k!="signature"})!=r["envelope"] or not matching(r["review_digest"],digest(provider_preview(p.preview,p,t["provider"],t["resource"]))):return None
                return t
        except Exception:return None
def provider_preview(base,plan,provider,resource):
    return {**base,"provider":provider,"provider_resource":resource,"provider_operation":"replace",
            "provider_expiry_ms":min(f.ref.expires_ms for _,f in plan.facts),"local_effect_semantics":"dispatch_intent_only"}
@dataclass(frozen=True)
class ProviderReview:
    base:object
    provider:str
    resource:str
    @property
    def plan(self):return self.base.plan
    @property
    def preview(self):
        return provider_preview(self.base.preview,self.plan,self.provider,self.resource)
    @property
    def fingerprint(self):return digest(self.preview)
def wrap(b,v):
    if v is None:return None
    resource=b.provider_resources.get(v.plan.inner.tool.resource.object)
    return ProviderReview(v,b.provider,resource) if resource is not None else None
class Host(ContextHost):
    def __init__(self,b,contracts,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not Broker or type(contracts) is not tuple or not 1<=len(contracts)<=128 or any(type(c) is not ContextContract or not b._valid_resolver(c.resolver) for c in contracts) or len({c.resolver.alias for c in contracts})!=len(contracts) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted provider context host")
        self.b=b;self.contracts={c.resolver.alias:c for c in contracts};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self.values={};self._last=-math.inf;self._lock=RLock()
    def inspect(self,tok,ticket):return wrap(self.b,super().inspect(tok,ticket))
    def approve(self,tok,ticket,*,fingerprint,confirmed):
        with self._lock:
            v=self.inspect(tok,ticket)
            if v is None:return None
            p=super().approve(tok,ticket,fingerprint=v.base.fingerprint,confirmed=confirmed is True and matching(fingerprint,v.fingerprint))
            if p is None:return None
            try:return p if self.b.bind_provider(p,review_digest=v.fingerprint) else None
            except Exception:return None
class Runtime(ContextRuntime):
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not Broker or not b.approved_context(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current approved provider context required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
    def inspect(self,tok,ticket):return wrap(self.b,super().inspect(tok,ticket))
class Provider(BaseProvider):
    def lookup(self,t):
        try:
            if not valid_ticket(self.key,t) or t["provider"]!=self.provider:return deny()
            with self.tx() as c:
                if self.meta(c) is None:return unknown()
                row=c.execute("SELECT ticket_digest,receipt FROM operations WHERE operation_id=?",(t["operation_id"],)).fetchone()
                if row is None or row["ticket_digest"]!=digest(t):return unknown()
                r=json.loads(row["receipt"])
                return {"status":"historical","receipt":r} if verify_receipt(self.key,t,r) else unknown()
        except Exception:return unknown()
class ReceiptHandler(Handler):
    def do_POST(self):
        if self.path!="/v1/receipt":return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            t=json.loads(self.rfile.read(int(n[0])),object_pairs_hook=strict_pairs)
            x=self.server.provider.lookup(t)
            self.reply(200 if x["status"]=="historical" else 503,x)
        except (ValueError,TypeError,UnicodeError,RecursionError):self.reply(400,deny())
def serve(p):
    if type(p) is not Provider:raise ValueError("fictional provider")
    s=ThreadingHTTPServer(("127.0.0.1",0),ReceiptHandler);s.provider=p;return s
def _historical(port,t):
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        conn.request("POST","/v1/receipt",enc(t),{"Content-Type":"application/json"})
        r=conn.getresponse();x=json.loads(r.read(65536),object_pairs_hook=strict_pairs)
        return x if type(x) is dict and x.get("status")=="historical" else unknown()
    except (OSError,http.client.HTTPException,ValueError,TypeError):return unknown()
    finally:conn.close()
def worker(b,p,co,port,value):
    if type(b) is not Broker or type(p) is not ContextPlan or type(co) is not PinnedCoordinator or co._broker is not b:return deny()
    try:
        t=b.outbox(p)
        if t is None or not valid_value(value) or digest(value)!=t["payload_digest"] or not b.approved_context(p):return deny()
        principal=p.inner.task.principal;res=p.inner.tool.resource
        if b.provider_resources.get(res.object)!=t["resource"]:return deny()
        decision=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"))
        b.clear_observation()
        if decision is not True or not b.approved_context(p):return deny()
        x=submit(port,t,value)
        if x.get("status") in ("committed","historical") and not verify_receipt(b.provider_key,t,x.get("receipt")):return unknown()
        return x
    except Exception:return unknown()
def reconcile(b,p,port):
    t=b.outbox(p)
    if t is None:return unknown()
    x=_historical(port,t)
    return x if x.get("status")=="historical" and verify_receipt(b.provider_key,t,x.get("receipt")) else unknown()
