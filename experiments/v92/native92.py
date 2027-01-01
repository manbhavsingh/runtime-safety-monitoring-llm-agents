"""Native asymmetric provider integration; fictional loopback only."""
import math,sys,time,json,secrets,subprocess,threading
from pathlib import Path
from threading import RLock
from http.server import ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
HERE=Path(__file__).resolve().parent
for v in ("v89","v91","v83","v79"):sys.path.insert(0,str(HERE.parent/v))
import separated91 as native
from handoff89 import Broker as PriorBroker
from observation83 import Host as ObservedHost,Runtime as ObservedRuntime
from leased_context73 import (ContextContract,ContextPlan,FieldBinding,FactInput,FactRef,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,make_service,task_scope,encoded,digest,mac,matching,_hex,_lease,_principal,_MAX)
from outbox75 import Binding,valid_value
READ_FIELDS={"provider","resource","subject","operation_id","epoch","expires_ms"}
OBS_FIELDS={"request_digest","provider","resource","subject","revision","value_digest","observed_ms","expires_ms"}
def read_request(key,provider,resource,subject,epoch,expires):
    t=native.signed(key,b"observe-request",{"provider":provider,"resource":resource,"subject":subject,"operation_id":"read-"+secrets.token_hex(16),"epoch":epoch,"expires_ms":expires})
    if not valid_read(key.public_key(),t):raise ValueError("native read")
    return t
def valid_read(key,t):
    return native.verified(key,b"observe-request",t,READ_FIELDS) and all(native.ident(t[k]) for k in ("provider","resource","operation_id")) and _hex(t["subject"]) and native.integer(t["epoch"]) and native.integer(t["expires_ms"])
def verify_observation(issuer,provider,t,r):
    return valid_read(issuer,t) and native.verified(provider,b"observation",r,OBS_FIELDS) and all(r[k]==t[k] for k in ("provider","resource","subject","expires_ms")) and r["request_digest"]==native.digest(t) and native.integer(r["revision"]) and _hex(r["value_digest"]) and native.integer(r["observed_ms"]) and _lease(r["observed_ms"],r["expires_ms"])
class Provider(native.Provider):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.observation_count=0
    def observe_revision(self,t):
        if not valid_read(self.issuer,t) or t["provider"]!=self.provider:return native.deny()
        try:
            with self.tx() as c:
                n=self._advance(c);state=self._state(c,t["resource"])
                if n is None or state is None or not _lease(n,t["expires_ms"]):return native.deny()
                b={"request_digest":native.digest(t),"provider":self.provider,"resource":t["resource"],"subject":t["subject"],"revision":state[0],"value_digest":native.digest(state[1]),"observed_ms":n,"expires_ms":t["expires_ms"]}
                r=native.signed(self.receipt,b"observation",b)
            with self.lock:self.observation_count+=1
            return {"status":"observed","receipt":r}
        except Exception:return native.unknown()
class Handler(native.Handler):
    def do_POST(self):
        if self.path!="/v1/observe":return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            t=native.parse(self.rfile.read(int(n[0])));x=self.server.provider.observe_revision(t);self.reply(200 if x["status"]=="observed" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,native.deny())
def start(p):
    if type(p) is not Provider:raise ValueError("native fictional provider")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p;t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
stop=native.stop
def observe_http(port,t):
    import http.client
    if type(port) is not int or not 1<=port<=65535:return native.unknown()
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        c.request("POST","/v1/observe",native.enc(t),{"Content-Type":"application/json"});r=c.getresponse();x=native.parse(r.read(65536));return x if type(x) is dict and x.get("status")=="observed" else native.unknown()
    except (OSError,ValueError,TypeError,http.client.HTTPException):return native.unknown()
    finally:c.close()
class Broker(PriorBroker):
    def __init__(self,*a,issuer,canceller,receipt,**kw):
        self.issuer=issuer;self.canceller=canceller;self.receipt=receipt
        self.native_pins={k:native.public_hex(v) for k,v in (("issuer",issuer),("canceller",canceller),("receipt",receipt))}
        if len(set(self.native_pins.values()))!=3:raise ValueError("distinct native signing roles")
        super().__init__(*a,**kw)
        with self._transaction() as c:
            c.execute("CREATE TABLE IF NOT EXISTS native_config_v92 (id INTEGER PRIMARY KEY CHECK(id=1),pins TEXT NOT NULL,seal TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS native_source_v92 (subject TEXT NOT NULL,key TEXT NOT NULL,version INTEGER NOT NULL,request TEXT NOT NULL,receipt TEXT NOT NULL,PRIMARY KEY(subject,key,version))")
            c.execute("CREATE TABLE IF NOT EXISTS native_capability_v92 (principal TEXT NOT NULL,task TEXT NOT NULL,envelope TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))")
            raw=encoded([self.provider,self.native_pins]);seal=mac(self._secret(c),b"v92-native-pins",raw.encode("ascii"))
            q=c.execute("SELECT pins,seal FROM native_config_v92 WHERE id=1").fetchone()
            if q is None:c.execute("INSERT INTO native_config_v92 VALUES(1,?,?)",(raw,seal))
            elif q["pins"]!=raw or not matching(q["seal"],seal):raise ValueError("native role pin mismatch")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v92-native-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):return mac(self._secret(c),b"v92-native-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):return mac(self._secret(c),b"v92-native-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _reviewseal(self,c,ids,preview,receipt):return mac(self._secret(c),b"v92-native-review",encoded([ids,preview,receipt]).encode("ascii"))
    def _handoff_seal(self,c,ids,preview,env,epoch,status):return mac(self._secret(c),b"v92-native-handoff",encoded([ids,preview,env,epoch,status]).encode("ascii"))
    def _proof_seal(self,c,subject,key,version,fields):return mac(self._secret(c),b"v92-native-source",encoded([self.namespace,subject,key,version,fields]).encode("ascii"))
    def _proof(self,c,subject,key,version):
        r=super()._proof(c,subject,key,version)
        if r is None:return None
        try:
            x=c.execute("SELECT request,receipt FROM native_source_v92 WHERE subject=? AND key=? AND version=?",(subject,key,version)).fetchone()
            if x is None:return None
            t=native.parse(x["request"]);v=native.parse(x["receipt"])
            if not verify_observation(self.issuer,self.receipt,t,v) or native.digest(t)!=r["request_digest"] or native.digest(v)!=r["receipt_digest"] or r["provider_resource"]!=v["resource"] or r["revision"]!=v["revision"] or r["observed_ms"]!=v["observed_ms"] or r["receipt_expires_ms"]!=v["expires_ms"]:return None
            return r
        except Exception:return None
    def import_observation(self,*a,**kw):return None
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
    def _current_delivery(self,c,ids,p):
        x=self._historical_handoff(c,ids,p);ctx=self._context_binding(c,ids);e=self._epoch(c);n=self._clock(c)
        if x is None or x[0]["status"]!="pending" or ctx is None or e!=(x[0]["epoch"],False) or n is None or n>=x[1]["expires_ms"]:return None
        r,t=x;obs=self._plan_observation(c,p)
        if obs is None or not matching(ctx["preview_digest"],p.fingerprint) or not matching(r["preview"],self._preview(p,t,r["epoch"],obs)["fingerprint"]) or self.provider_resources.get(p.inner.tool.resource.object)!=t["resource"]:return None
        return t
    def delivery_ticket(self,p):
        # The internal HMAC outbox is never exposed as a delivery credential.
        return None
    def _matches(self,n,t):
        return native.valid_ticket(self.issuer,n) and all(n[k]==t[k] for k in native.FIELDS)
    def _capability(self,c,ids,t):
        r=c.execute("SELECT envelope,seal FROM native_capability_v92 WHERE principal=? AND task=?",ids).fetchone()
        if r is None:return None
        raw=r["envelope"];seal=mac(self._secret(c),b"v92-native-capability",encoded([ids,digest(t),raw]).encode("ascii"))
        if not matching(r["seal"],seal):return None
        n=native.parse(raw);return n if self._matches(n,t) else None
    def native_ticket(self,p):
        if type(p) is not ContextPlan:return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._historical_handoff(c,ids,p)
                return self._capability(c,ids,x[1]) if x is not None else None
        except Exception:return None
    def locally_cancelled(self,p,fp):
        if type(p) is not ContextPlan or not _hex(fp):return False
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._historical_handoff(c,ids,p)
                return x is not None and x[0]["status"]=="cancelled" and matching(x[0]["preview"],fp)
        except Exception:return False
    def cancelled_native(self,p,fp):
        if type(p) is not ContextPlan or not _hex(fp):return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._historical_handoff(c,ids,p)
                return self._capability(c,ids,x[1]) if x is not None and x[0]["status"]=="cancelled" and matching(x[0]["preview"],fp) else None
        except Exception:return None
    def _pending_internal(self,p):
        try:
            with self._transaction() as c:return self._current_delivery(c,self._scope(task_scope(p.inner.task)),p)
        except Exception:return None
    def _mint(self,p,issuer,expected):
        if type(p) is not ContextPlan or not key_matches(issuer,self.issuer):return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));t=self._current_delivery(c,ids,p)
                if t is None or t!=expected:return None
                existing=c.execute("SELECT 1 FROM native_capability_v92 WHERE principal=? AND task=?",ids).fetchone()
                if existing:return self._capability(c,ids,t)
                n=native.issue(issuer,t["provider"],t["resource"],t["operation_id"],t["expected_version"],p.preview["arguments"]["value"],t["expires_ms"])
                if not self._matches(n,t):return None
                raw=native.enc(n).decode("ascii");seal=mac(self._secret(c),b"v92-native-capability",encoded([ids,digest(t),raw]).encode("ascii"))
                c.execute("INSERT INTO native_capability_v92 VALUES(?,?,?,?)",(*ids,raw,seal));return n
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
def key_matches(k,public):
    return isinstance(k,Ed25519PrivateKey) and native.public_hex(k.public_key())==native.public_hex(public)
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
def issue_native(b,p,co,issuer):
    if type(b) is not Broker or type(p) is not ContextPlan or type(co) is not PinnedCoordinator or co._broker is not b or not key_matches(issuer,b.issuer):return None
    try:
        t=b._pending_internal(p)
        if t is None:return None
        principal=p.inner.task.principal;res=p.inner.tool.resource
        a=co.check(Binding(principal.namespace,principal.user,res.object,"can_view","read"));b.clear_observation()
        if a is not True or b._pending_internal(p)!=t:return None
        w=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"));b.clear_observation()
        if w is not True:return None
        return b._mint(p,issuer,t)
    except Exception:return None
def native_worker(port,t,value,receipt):
    if not isinstance(receipt,Ed25519PublicKey):return native.unknown()
    try:
        data={"port":port,"ticket":t,"value":value,"provider_public":native.public_hex(receipt)}
        p=subprocess.run([sys.executable,"-B",str(HERE.parent/"v91/worker91.py")],input=json.dumps(data),text=True,capture_output=True,check=True,timeout=10)
        x=native.parse(p.stdout);k=x.get("status")
        if k in ("committed","historical","cancelled"):return x if native.verify_terminal(receipt,t,x,k) else native.unknown()
        return native.deny() if k=="deny" else native.unknown()
    except Exception:return native.unknown()
def cancel_native(b,p,port,canceller,*,fingerprint,confirmed):
    if type(b) is not Broker or type(p) is not ContextPlan or not key_matches(canceller,b.canceller) or confirmed is not True or not _hex(fingerprint):return native.deny()
    try:
        t=b.cancelled_native(p,fingerprint)
        if t is None:
            ok=b.cancel_handoff(p,fingerprint=fingerprint,confirmed=True)
            t=b.cancelled_native(p,fingerprint)
            if t is None:return native.unknown() if ok or b.locally_cancelled(p,fingerprint) else native.deny()
        x=native.cancel_http(port,t,native.cancel_request(canceller,t));k=x.get("status")
        return x if k in ("cancelled","historical") and native.verify_terminal(b.receipt,t,x,k) else native.unknown()
    except Exception:return native.unknown()
def reconcile_native(b,p,port):
    if type(b) is not Broker or type(p) is not ContextPlan:return native.unknown()
    try:
        t=b.native_ticket(p)
        if t is None:return native.unknown()
        x=native.lookup(port,t);k=x.get("status")
        return x if k in ("cancelled","historical") and native.verify_terminal(b.receipt,t,x,k) else native.unknown()
    except Exception:return native.unknown()
