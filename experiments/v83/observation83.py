"""Actual policy-gated provider observation; authentic leased revision source."""
import json,math,sys,time,http.client,secrets
from dataclasses import dataclass
from pathlib import Path
from threading import RLock,Lock
from http.server import ThreadingHTTPServer
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v75"))
from outbox75 import (Broker as BaseBroker,Host as BaseHost,Runtime as BaseRuntime,Provider as BaseProvider,ReceiptHandler,
    provider_preview,Binding,valid_value,submit,verify_receipt,deny,unknown,reconcile)
from leased_context73 import (ContextContract,ContextPlan,FactInput,FactRef,Principal,Resource,PinnedCoordinator,
    encoded,digest,mac,matching,_key,_hex,_principal,_lease,_MAX,make_service,task_scope)
from provider74 import (sign,_id,_num,strict_pairs,enc)
R_FIELDS={"provider","resource","subject","operation_id","epoch","expires_ms","signature"}
O_FIELDS={"request_digest","provider","resource","subject","revision","value_digest","observed_ms","expires_ms","signature"}
def read_request(key,provider,resource,subject,epoch,expires):
    t={"provider":provider,"resource":resource,"subject":subject,"operation_id":"read-"+secrets.token_hex(16),"epoch":epoch,"expires_ms":expires}
    t["signature"]=sign(key,b"v83-observe",t);return t
def valid_read(key,t):
    return type(t) is dict and set(t)==R_FIELDS and all(_id(t[k]) for k in ("provider","resource","operation_id")) and _hex(t["subject"]) and type(t["epoch"]) is int and 1<=t["epoch"]<=_MAX and _num(t["expires_ms"]) and _hex(t["signature"]) and matching(t["signature"],sign(key,b"v83-observe",{k:v for k,v in t.items() if k!="signature"}))
def verify_observation(key,t,r):
    try:
        return valid_read(key,t) and type(r) is dict and set(r)==O_FIELDS and all(r[k]==t[k] for k in ("provider","resource","subject","expires_ms")) and r["request_digest"]==digest(t) and type(r["revision"]) is int and 1<=r["revision"]<_MAX and _hex(r["value_digest"]) and _num(r["observed_ms"]) and _lease(r["observed_ms"],r["expires_ms"]) and _hex(r["signature"]) and matching(r["signature"],sign(key,b"v83-observation",{k:v for k,v in r.items() if k!="signature"}))
    except Exception:return False
class Provider(BaseProvider):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.observation_count=0;self._observation_lock=Lock()
    def observe_revision(self,t):
        try:
            if not valid_read(self.key,t) or t["provider"]!=self.provider:return deny()
            with self.tx() as c:
                n=self.observe(c);state=self.read(c,t["resource"])
                if n is None or state is None or not _lease(n,t["expires_ms"]):return deny()
                r={"request_digest":digest(t),"provider":self.provider,"resource":t["resource"],"subject":t["subject"],
                   "revision":state[0],"value_digest":digest(state[1]),"observed_ms":n,"expires_ms":t["expires_ms"]}
                r["signature"]=sign(self.key,b"v83-observation",r)
            with self._observation_lock:self.observation_count+=1
            return {"status":"observed","receipt":r}
        except Exception:return unknown()
class ObserveHandler(ReceiptHandler):
    def do_POST(self):
        if self.path!="/v1/observe":return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            t=json.loads(self.rfile.read(int(n[0])),object_pairs_hook=strict_pairs);x=self.server.provider.observe_revision(t)
            self.reply(200 if x["status"]=="observed" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError):self.reply(400,deny())
def serve(p):
    if type(p) is not Provider:raise ValueError("fictional provider required")
    s=ThreadingHTTPServer(("127.0.0.1",0),ObserveHandler);s.provider=p;return s
def observe_http(port,t):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        c.request("POST","/v1/observe",enc(t),{"Content-Type":"application/json"})
        r=c.getresponse();x=json.loads(r.read(65536),object_pairs_hook=strict_pairs)
        return x if type(x) is dict and x.get("status")=="observed" else unknown()
    except (OSError,ValueError,http.client.HTTPException):return unknown()
    finally:c.close()
class Broker(BaseBroker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS observation_v83(subject TEXT NOT NULL,key TEXT NOT NULL,version INTEGER NOT NULL,resource TEXT NOT NULL,provider_resource TEXT NOT NULL,revision INTEGER NOT NULL,receipt_digest TEXT UNIQUE NOT NULL,request_digest TEXT NOT NULL,observed_ms INTEGER NOT NULL,expires_ms INTEGER NOT NULL,receipt_expires_ms INTEGER NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(subject,key,version))""")
            c.execute("""CREATE TABLE IF NOT EXISTS observation_review_v83(principal TEXT NOT NULL,task TEXT NOT NULL,preview_digest TEXT NOT NULL,receipt_digest TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))""")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v83-observed-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):
        return mac(self._secret(c),b"v83-provider-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):
        return mac(self._secret(c),b"v83-provider-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def publish_fact(self,p,key,value,*,source,source_id,expected_version):
        if source=="observed_state":return None
        return super().publish_fact(p,key,value,source=source,source_id=source_id,expected_version=expected_version)
    def _proof_seal(self,c,subject,key,version,fields):
        return mac(self._secret(c),b"v83-source-proof",encoded([self.namespace,subject,key,version,fields]).encode("ascii"))
    def _proof(self,c,subject,key,version):
        r=c.execute("SELECT resource,provider_resource,revision,receipt_digest,request_digest,observed_ms,expires_ms,receipt_expires_ms,seal FROM observation_v83 WHERE subject=? AND key=? AND version=?",(subject,key,version)).fetchone()
        if r is None:return None
        fields=tuple(r[k] for k in ("resource","provider_resource","revision","receipt_digest","request_digest","observed_ms","expires_ms","receipt_expires_ms"))
        if not matching(r["seal"],self._proof_seal(c,subject,key,version,fields)):return None
        return r
    def _current_fact(self,c,subject,key):
        s=super()._current_fact(c,subject,key)
        if s is None or s[1]!="observed_state":return s
        r=self._proof(c,subject,key,s[0])
        if r is None or s[2]!="provider.read" or s[3]!=digest(r["revision"]) or s[6]!=r["expires_ms"] or self.provider_resources.get(r["resource"])!=r["provider_resource"]:return None
        return s
    def import_observation(self,p,resource,t,receipt,*,expected_version):
        if not _principal(p) or p.namespace!=self.namespace or type(resource) is not Resource or resource.namespace!=self.namespace or not verify_observation(self.provider_key,t,receipt) or t["provider"]!=self.provider or t["subject"]!=digest([p.namespace,p.user]) or self.provider_resources.get(resource.object)!=t["resource"] or type(expected_version) is not int or not 0<=expected_version<_MAX:return None
        try:
            with self._transaction() as c:
                e=self._epoch(c);now=self._clock(c);subject=self._subject(c,p);key="revision"
                if e!=(t["epoch"],False) or now is None or not receipt["observed_ms"]<=now<receipt["expires_ms"]:return None
                old=self._raw_fact(c,subject,key)
                if expected_version==0:
                    if old is not None or any(c.execute("SELECT 1 FROM "+tab+" WHERE subject=? AND key=? LIMIT 1",(subject,key)).fetchone() for tab in ("context_fact_current_v73","context_fact_history_v73","context_dependencies_v73")):return None
                elif old is None or old[0]!=expected_version:return None
                rdig=digest(receipt)
                if c.execute("SELECT 1 FROM observation_v83 WHERE receipt_digest=?",(rdig,)).fetchone():return None
                expires=min(receipt["expires_ms"],now+self.source_ttl_ms["observed_state"])
                if not _lease(now,expires):return None
                value=receipt["revision"];state=(expected_version+1,"observed_state","provider.read",digest(value),True,now,expires)
                fields=(resource.object,t["resource"],value,rdig,digest(t),receipt["observed_ms"],expires,receipt["expires_ms"])
                c.execute("INSERT INTO context_fact_history_v73 VALUES(?,?,?,?,?,?,?,?,?,?)",(subject,key,*state,self._factseal(c,b"v73-history",subject,key,state)))
                c.execute("INSERT INTO context_fact_current_v73 VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(subject,key) DO UPDATE SET version=excluded.version,source=excluded.source,source_id=excluded.source_id,value_digest=excluded.value_digest,available=excluded.available,issued_ms=excluded.issued_ms,expires_ms=excluded.expires_ms,seal=excluded.seal",(subject,key,*state,self._factseal(c,b"v73-current",subject,key,state)))
                c.execute("INSERT INTO observation_v83 VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(subject,key,state[0],*fields,self._proof_seal(c,subject,key,state[0],fields)))
                return FactInput(FactRef(p,key,*state),encoded(value))
        except Exception:return None
    def _plan_observation(self,c,p):
        if type(p) is not ContextPlan:return None
        matches=[f for k,f in p.facts if k=="expected_version"]
        if len(matches)!=1:return None
        f=matches[0];ref=f.ref;subject=self._subject(c,ref.principal)
        st=self._current_fact(c,subject,ref.key);r=self._proof(c,subject,ref.key,ref.version)
        if st!=ref.state or r is None or r["resource"]!=p.inner.tool.resource.object or self.provider_resources.get(r["resource"])!=r["provider_resource"] or r["revision"]!=p.preview["arguments"]["expected_version"]:return None
        return {"provider":self.provider,"resource":r["provider_resource"],"revision":r["revision"],"receipt_digest":r["receipt_digest"],"observed_ms":r["observed_ms"],"expires_ms":r["expires_ms"],"receipt_expires_ms":r["receipt_expires_ms"]}
    def observation_metadata(self,p):
        try:
            with self._transaction() as c:return self._plan_observation(c,p)
        except Exception:return None
    def _reviewseal(self,c,ids,preview,receipt):
        return mac(self._secret(c),b"v83-observation-review",encoded([ids,preview,receipt]).encode("ascii"))
    def _obs_review(self,c,ids):
        r=c.execute("SELECT preview_digest,receipt_digest,seal FROM observation_review_v83 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or not matching(r["seal"],self._reviewseal(c,ids,r["preview_digest"],r["receipt_digest"])):return None
        dep=c.execute("SELECT subject,key,version FROM context_dependencies_v73 WHERE principal=? AND task=? AND field='expected_version'",ids).fetchone()
        proof=self._proof(c,dep["subject"],dep["key"],dep["version"]) if dep is not None else None
        return r if proof is not None and matching(r["receipt_digest"],proof["receipt_digest"]) else None
    def _active(self,c,ids):return super()._active(c,ids) and self._obs_review(c,ids) is not None
    def bind_observation_review(self,p,*,fingerprint):
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));r=self._plan_observation(c,p);b=self._bound(c,ids)
                if r is None or b is None or not super()._active(c,ids) or not matching(b["preview"],p.fingerprint):return False
                base=provider_preview(p.preview,p,self.provider,r["resource"])
                if not matching(fingerprint,digest({**base,"provider_observation":r})):return False
                if c.execute("SELECT 1 FROM observation_review_v83 WHERE principal=? AND task=?",ids).fetchone():return False
                c.execute("INSERT INTO observation_review_v83 VALUES(?,?,?,?,?)",(*ids,fingerprint,r["receipt_digest"],self._reviewseal(c,ids,fingerprint,r["receipt_digest"])))
                return True
        except Exception:return False
@dataclass(frozen=True)
class ObservedReview:
    base:object
    metadata:dict
    @property
    def plan(self):return self.base.plan
    @property
    def preview(self):return {**self.base.preview,"provider_observation":self.metadata}
    @property
    def fingerprint(self):return digest(self.preview)
def wrap(b,v):
    if v is None:return None
    m=b.observation_metadata(v.plan)
    return ObservedReview(v,m) if m is not None else None
class Host(BaseHost):
    def __init__(self,b,contracts,*,monotonic=time.monotonic,session_ttl=900,review_ttl=120):
        if type(b) is not Broker or type(contracts) is not tuple or not 1<=len(contracts)<=128 or any(type(c) is not ContextContract or not b._valid_resolver(c.resolver) for c in contracts) or len({c.resolver.alias for c in contracts})!=len(contracts) or not callable(monotonic) or type(review_ttl) is not int or type(session_ttl) is not int or not 1<=review_ttl<=session_ttl<=86400:raise ValueError("trusted observed host")
        self.b=b;self.contracts={c.resolver.alias:c for c in contracts};self.clock=monotonic;self.session_ttl=session_ttl;self.review_ttl=review_ttl
        self.sessions={};self.pending={};self.terminal={};self.values={};self._last=-math.inf;self._lock=RLock()
    def inspect(self,tok,ticket):return wrap(self.b,super().inspect(tok,ticket))
    def approve(self,tok,ticket,*,fingerprint,confirmed):
        from leased_context73 import ContextHost
        with self._lock:
            v=self.inspect(tok,ticket)
            if v is None or not matching(fingerprint,v.fingerprint) or confirmed is not True:return None
            p=ContextHost.approve(self,tok,ticket,fingerprint=v.base.base.fingerprint,confirmed=True)
            if p is None:return None
            try:
                return p if self.b.bind_provider(p,review_digest=v.base.fingerprint) and self.b.bind_observation_review(p,fingerprint=fingerprint) else None
            except Exception:return None
class Runtime(BaseRuntime):
    def __init__(self,b,p,coordinator,*,monotonic=time.monotonic):
        if type(b) is not Broker or not b.approved_context(p) or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("current observed context required")
        self.b=b;self.plan=p;self.workflow=p.inner.workflow
        service=make_service(b,(self.workflow,),(p.inner.tool.resource,),coordinator=coordinator,monotonic=monotonic)
        self.host=service.host;service.server.server_close()
    def inspect(self,tok,ticket):return wrap(self.b,super().inspect(tok,ticket))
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
        t=b.outbox(p)
        if t is None or not valid_value(value) or digest(value)!=t["payload_digest"] or not b.approved_context(p):return deny()
        principal=p.inner.task.principal;res=p.inner.tool.resource
        if b.provider_resources.get(res.object)!=t["resource"]:return deny()
        ans=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"));b.clear_observation()
        if ans is not True or not b.approved_context(p):return deny()
        x=submit(port,t,value)
        if x.get("status") in ("committed","historical") and not verify_receipt(b.provider_key,t,x.get("receipt")):return unknown()
        return x
    except Exception:return unknown()
