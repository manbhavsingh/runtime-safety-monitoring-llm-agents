"""Epoch-bound actual policy / native capability / trusted operator integration."""
import sys,json,math,time,threading,subprocess
from pathlib import Path
from threading import RLock
from http.server import ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
HERE=Path(__file__).resolve().parent
for v in ("v95","v97","v98","v92","v91","v83","v79"):sys.path.insert(0,str(HERE.parent/v))
import epoch97 as epoch
import native92 as prior
import guarded95 as guarded
import separated91 as native
from observation83 import Broker as ObservedBroker,Host as ObservedHost,Runtime as ObservedRuntime
from leased_context73 import (ContextContract,ContextPlan,FieldBinding,FactInput,FactRef,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,make_service,task_scope,encoded,digest,mac,matching,_hex,_lease,_principal,_MAX)
from policy_authority import Binding
from native92 import key_matches,read_request,observe_http
OBS_FIELDS=prior.OBS_FIELDS|{"provider_epoch","activation"}
def verify_observation(issuer,provider,t,r):
    return prior.valid_read(issuer,t) and native.verified(provider,b"observation-epoch",r,OBS_FIELDS) and all(r[k]==t[k] for k in ("provider","resource","subject","expires_ms")) and r["request_digest"]==native.digest(t) and native.integer(r["revision"]) and _hex(r["value_digest"]) and native.integer(r["observed_ms"]) and _lease(r["observed_ms"],r["expires_ms"]) and native.integer(r["provider_epoch"]) and type(r["activation"]) is str and native.HEX.fullmatch(r["activation"]) is not None
class Provider(epoch.Provider):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.observation_count=0
    def observe_revision(self,t):
        if not prior.valid_read(self.issuer,t) or t["provider"]!=self.provider:return native.deny()
        try:
            with self.tx() as c:
                n=self._advance(c);state=self._state(c,t["resource"]);f=self._fence(c)
                if n is None or state is None or f is None or f["open"] is not True or not _lease(n,t["expires_ms"]):return native.deny()
                b={"request_digest":native.digest(t),"provider":self.provider,"resource":t["resource"],"subject":t["subject"],"revision":state[0],"value_digest":native.digest(state[1]),"observed_ms":n,"expires_ms":t["expires_ms"],"provider_epoch":f["epoch"],"activation":f["activation"]}
                r=native.signed(self.receipt,b"observation-epoch",b)
            with self.lock:self.observation_count+=1
            return {"status":"observed","receipt":r}
        except Exception:return native.unknown()
class Handler(epoch.Handler):
    def do_POST(self):
        if self.path!="/v1/observe":return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            t=native.parse(self.rfile.read(int(n[0])));x=self.server.provider.observe_revision(t);self.reply(200 if x["status"]=="observed" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,native.deny())
def start(p):
    if type(p) is not Provider:raise ValueError("integrated fictional provider required")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p;t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
stop=native.stop
class Broker(guarded.Broker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:c.execute("CREATE TABLE IF NOT EXISTS epoch_capability_v99 (principal TEXT NOT NULL,task TEXT NOT NULL,envelope TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v99-epoch-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):return mac(self._secret(c),b"v99-epoch-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):return mac(self._secret(c),b"v99-epoch-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _reviewseal(self,c,ids,preview,receipt):return mac(self._secret(c),b"v99-epoch-review",encoded([ids,preview,receipt]).encode("ascii"))
    def _handoff_seal(self,c,ids,preview,env,epoch_,status):return mac(self._secret(c),b"v99-epoch-handoff",encoded([ids,preview,env,epoch_,status]).encode("ascii"))
    def _proof_seal(self,c,subject,key,version,fields):return mac(self._secret(c),b"v99-epoch-source",encoded([self.namespace,subject,key,version,fields]).encode("ascii"))
    def _proof(self,c,subject,key,version):
        r=ObservedBroker._proof(self,c,subject,key,version)
        if r is None:return None
        try:
            x=c.execute("SELECT request,receipt FROM native_source_v92 WHERE subject=? AND key=? AND version=?",(subject,key,version)).fetchone()
            if x is None:return None
            t=native.parse(x["request"]);v=native.parse(x["receipt"])
            if not verify_observation(self.issuer,self.receipt,t,v) or native.digest(t)!=r["request_digest"] or native.digest(v)!=r["receipt_digest"] or r["provider_resource"]!=v["resource"] or r["revision"]!=v["revision"] or r["observed_ms"]!=v["observed_ms"] or r["receipt_expires_ms"]!=v["expires_ms"]:return None
            return r
        except Exception:return None
    def _epoch_metadata(self,c,p):
        fs=[f for k,f in p.facts if k=="expected_version"]
        if len(fs)!=1:return None
        f=fs[0];subject=self._subject(c,f.ref.principal)
        if self._proof(c,subject,f.ref.key,f.ref.version) is None:return None
        x=c.execute("SELECT receipt FROM native_source_v92 WHERE subject=? AND key=? AND version=?",(subject,f.ref.key,f.ref.version)).fetchone()
        v=native.parse(x["receipt"]);return {"provider_epoch":v["provider_epoch"],"provider_activation":v["activation"]}
    def _plan_observation(self,c,p):
        a=super()._plan_observation(c,p);b=self._epoch_metadata(c,p) if a is not None else None
        return {**a,**b} if a is not None and b is not None else None
    def _historical_observation(self,c,p):
        a=super()._historical_observation(c,p);b=self._epoch_metadata(c,p) if a is not None else None
        return {**a,**b} if a is not None and b is not None else None
    def import_native(self,p,resource,t,receipt,*,expected_version):
        if not _principal(p) or p.namespace!=self.namespace or type(resource) is not Resource or resource.namespace!=self.namespace or not verify_observation(self.issuer,self.receipt,t,receipt) or t["provider"]!=self.provider or t["subject"]!=digest([p.namespace,p.user]) or self.provider_resources.get(resource.object)!=t["resource"] or type(expected_version) is not int or not 0<=expected_version<_MAX:return None
        try:
            with self._transaction() as c:
                e=self._epoch(c);now=self._clock(c);subject=self._subject(c,p);key="revision"
                if e!=(t["epoch"],False) or now is None or not receipt["observed_ms"]<=now<receipt["expires_ms"]:return None
                old=self._raw_fact(c,subject,key)
                if expected_version==0:
                    if old is not None or any(c.execute("SELECT 1 FROM "+tab+" WHERE subject=? AND key=? LIMIT 1",(subject,key)).fetchone() for tab in ("context_fact_current_v73","context_fact_history_v73","context_dependencies_v73")):return None
                elif old is None or old[0]!=expected_version:return None
                rdig=native.digest(receipt)
                if c.execute("SELECT 1 FROM observation_v83 WHERE receipt_digest=?",(rdig,)).fetchone():return None
                expires=min(receipt["expires_ms"],now+self.source_ttl_ms["observed_state"])
                if not _lease(now,expires):return None
                value=receipt["revision"];state=(expected_version+1,"observed_state","provider.read",digest(value),True,now,expires)
                fields=(resource.object,t["resource"],value,rdig,native.digest(t),receipt["observed_ms"],expires,receipt["expires_ms"])
                c.execute("INSERT INTO context_fact_history_v73 VALUES(?,?,?,?,?,?,?,?,?,?)",(subject,key,*state,self._factseal(c,b"v73-history",subject,key,state)))
                c.execute("INSERT INTO context_fact_current_v73 VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(subject,key) DO UPDATE SET version=excluded.version,source=excluded.source,source_id=excluded.source_id,value_digest=excluded.value_digest,available=excluded.available,issued_ms=excluded.issued_ms,expires_ms=excluded.expires_ms,seal=excluded.seal",(subject,key,*state,self._factseal(c,b"v73-current",subject,key,state)))
                c.execute("INSERT INTO observation_v83 VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(subject,key,state[0],*fields,self._proof_seal(c,subject,key,state[0],fields)))
                c.execute("INSERT INTO native_source_v92 VALUES(?,?,?,?,?)",(subject,key,state[0],native.enc(t).decode("ascii"),native.enc(receipt).decode("ascii")))
                return FactInput(FactRef(p,key,*state),encoded(value))
        except Exception:return None
    def _mint_pair(self,*a,**kw):return None
    def _epoch_pair_valid(self,c,p,t,pair):
        if type(pair) is not dict or set(pair)!={"ticket","guard"} or not self._matches(pair["ticket"],t):return False
        t2=pair["ticket"];g=pair["guard"];obs=self._historical_observation(c,p)
        if obs is None:return False
        x={**epoch.direct.body(t2,self._authority,p.inner.task.principal.user,p.inner.tool.resource.object),"epoch":obs["provider_epoch"],"activation":obs["provider_activation"]}
        return native.verified(self.issuer,b"epoch-guard",g,epoch.G_FIELDS) and all(g[k]==v for k,v in x.items())
    def _pair(self,c,ids,p,t):
        r=c.execute("SELECT envelope,seal FROM epoch_capability_v99 WHERE principal=? AND task=?",ids).fetchone()
        if r is None:return None
        raw=r["envelope"];seal=mac(self._secret(c),b"v99-epoch-capability",encoded([ids,digest(t),raw]).encode("ascii"))
        if not matching(r["seal"],seal):return None
        pair=native.parse(raw);return pair if self._epoch_pair_valid(c,p,t,pair) else None
    def _mint_epoch(self,p,issuer,expected,status):
        if type(p) is not ContextPlan or not key_matches(issuer,self.issuer):return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));t=self._current_delivery(c,ids,p)
                if t is None or t!=expected:return None
                obs=self._plan_observation(c,p)
                if obs is None or not epoch.verify_status(self.receipt,self.provider,status,obs["provider_epoch"],True) or status["state"]["activation"]!=obs["provider_activation"]:return None
                if c.execute("SELECT 1 FROM epoch_capability_v99 WHERE principal=? AND task=?",ids).fetchone():return self._pair(c,ids,p,t)
                n=native.issue(issuer,t["provider"],t["resource"],t["operation_id"],t["expected_version"],p.preview["arguments"]["value"],t["expires_ms"])
                g=epoch.epoch_guard(issuer,n,self._authority,p.inner.task.principal.user,p.inner.tool.resource.object,obs["provider_epoch"],obs["provider_activation"])
                pair={"ticket":n,"guard":g}
                if not self._epoch_pair_valid(c,p,t,pair):return None
                raw=native.enc(pair).decode("ascii");seal=mac(self._secret(c),b"v99-epoch-capability",encoded([ids,digest(t),raw]).encode("ascii"))
                c.execute("INSERT INTO epoch_capability_v99 VALUES(?,?,?,?)",(*ids,raw,seal));return pair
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
def epoch_worker(port,pair,value,receipt):
    if not isinstance(receipt,Ed25519PublicKey):return native.unknown()
    try:
        data={"port":port,"pair":pair,"value":value,"provider_public":native.public_hex(receipt)}
        p=subprocess.run([sys.executable,"-B",str(HERE/"worker99.py")],input=json.dumps(data),text=True,capture_output=True,check=True,timeout=15)
        x=native.parse(p.stdout);k=x.get("status")
        if k in ("committed","historical","cancelled"):return x if native.verify_terminal(receipt,pair["ticket"],x,k) else native.unknown()
        return native.deny() if k=="deny" else native.unknown()
    except Exception:return native.unknown()
def cancel_epoch(b,p,port,canceller,*,fingerprint,confirmed):
    if type(b) is not Broker or type(p) is not ContextPlan or not key_matches(canceller,b.canceller) or confirmed is not True or not _hex(fingerprint):return native.deny()
    try:
        pair=b.cancelled_pair(p,fingerprint)
        if pair is None:
            ok=b.cancel_handoff(p,fingerprint=fingerprint,confirmed=True);pair=b.cancelled_pair(p,fingerprint)
            if pair is None:return native.unknown() if ok or b.locally_cancelled(p,fingerprint) else native.deny()
        t=pair["ticket"];x=native.cancel_http(port,t,native.cancel_request(canceller,t));k=x.get("status")
        return x if k in ("cancelled","historical") and native.verify_terminal(b.receipt,t,x,k) else native.unknown()
    except Exception:return native.unknown()
def reconcile_epoch(b,p,port):
    if type(b) is not Broker or type(p) is not ContextPlan:return native.unknown()
    try:
        pair=b.pair(p)
        if pair is None:return native.unknown()
        t=pair["ticket"];x=native.lookup(port,t);k=x.get("status")
        return x if k in ("cancelled","historical") and native.verify_terminal(b.receipt,t,x,k) else native.unknown()
    except Exception:return native.unknown()
