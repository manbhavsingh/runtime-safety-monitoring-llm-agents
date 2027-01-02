"""Exact guarded native provider and trusted broker, fictional loopback only."""
import sys,math,time,threading,json,subprocess
from pathlib import Path
from threading import RLock
from http.server import ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
HERE=Path(__file__).resolve().parent
for v in ("v92","v94","v91","v83","v79"):sys.path.insert(0,str(HERE.parent/v))
import native92 as prior
import guard94 as direct
import separated91 as native
from observation83 import Host as ObservedHost,Runtime as ObservedRuntime
from leased_context73 import (ContextContract,ContextPlan,FieldBinding,Resolver,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,make_service,task_scope,encoded,digest,mac,matching,_hex,_lease,_principal)
from policy_authority import Binding
from native92 import key_matches,read_request,observe_http,verify_observation
class Provider(direct.Provider):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.observation_count=0
    observe_revision=prior.Provider.observe_revision
class Handler(direct.Handler):
    def do_POST(self):
        if self.path!="/v1/observe":return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            t=native.parse(self.rfile.read(int(n[0])));x=self.server.provider.observe_revision(t);self.reply(200 if x["status"]=="observed" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,native.deny())
def start(p):
    if type(p) is not Provider:raise ValueError("guarded fictional provider required")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p;t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
stop=native.stop
class Broker(prior.Broker):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        with self._transaction() as c:c.execute("CREATE TABLE IF NOT EXISTS guarded_capability_v95 (principal TEXT NOT NULL,task TEXT NOT NULL,envelope TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))")
    def _sig(self,c,ids,alias,gen,fp,inner,preview,tag):
        old=super()._sig(c,ids,alias,gen,fp,inner,preview,tag)
        return mac(self._secret(c),b"v95-guarded-task",old.encode("ascii")) if old is not None else None
    def _bseal(self,c,ids,preview,review_digest,raw):return mac(self._secret(c),b"v95-guarded-bound",encoded([ids,preview,review_digest,raw]).encode("ascii"))
    def _oseal(self,c,ids,preview,raw):return mac(self._secret(c),b"v95-guarded-outbox",encoded([ids,preview,raw]).encode("ascii"))
    def _reviewseal(self,c,ids,preview,receipt):return mac(self._secret(c),b"v95-guarded-review",encoded([ids,preview,receipt]).encode("ascii"))
    def _handoff_seal(self,c,ids,preview,env,epoch,status):return mac(self._secret(c),b"v95-guarded-handoff",encoded([ids,preview,env,epoch,status]).encode("ascii"))
    def _proof_seal(self,c,subject,key,version,fields):return mac(self._secret(c),b"v95-guarded-source",encoded([self.namespace,subject,key,version,fields]).encode("ascii"))
    def _mint(self,*a,**kw):return None # no unguarded external capability generation
    def _pair_valid(self,p,t,pair):
        if type(pair) is not dict or set(pair)!={"ticket","guard"} or not self._matches(pair["ticket"],t):return False
        t2=pair["ticket"];g=pair["guard"];expected=direct.body(t2,self._authority,p.inner.task.principal.user,p.inner.tool.resource.object)
        return native.verified(self.issuer,b"provider-policy-guard",g,direct.FIELDS) and all(g[k]==v for k,v in expected.items())
    def _pair(self,c,ids,p,t):
        r=c.execute("SELECT envelope,seal FROM guarded_capability_v95 WHERE principal=? AND task=?",ids).fetchone()
        if r is None:return None
        raw=r["envelope"];seal=mac(self._secret(c),b"v95-guarded-capability",encoded([ids,digest(t),raw]).encode("ascii"))
        if not matching(r["seal"],seal):return None
        x=native.parse(raw);return x if self._pair_valid(p,t,x) else None
    def pair(self,p):
        if type(p) is not ContextPlan:return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._historical_handoff(c,ids,p)
                return self._pair(c,ids,p,x[1]) if x is not None else None
        except Exception:return None
    def cancelled_pair(self,p,fp):
        if type(p) is not ContextPlan or not _hex(fp):return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));x=self._historical_handoff(c,ids,p)
                return self._pair(c,ids,p,x[1]) if x is not None and x[0]["status"]=="cancelled" and matching(x[0]["preview"],fp) else None
        except Exception:return None
    def _mint_pair(self,p,issuer,expected):
        if type(p) is not ContextPlan or not key_matches(issuer,self.issuer):return None
        try:
            with self._transaction() as c:
                ids=self._scope(task_scope(p.inner.task));t=self._current_delivery(c,ids,p)
                if t is None or t!=expected:return None
                if c.execute("SELECT 1 FROM guarded_capability_v95 WHERE principal=? AND task=?",ids).fetchone():return self._pair(c,ids,p,t)
                n=native.issue(issuer,t["provider"],t["resource"],t["operation_id"],t["expected_version"],p.preview["arguments"]["value"],t["expires_ms"])
                g=direct.guard(issuer,n,self._authority,p.inner.task.principal.user,p.inner.tool.resource.object)
                pair={"ticket":n,"guard":g}
                if not self._pair_valid(p,t,pair):return None
                raw=native.enc(pair).decode("ascii");seal=mac(self._secret(c),b"v95-guarded-capability",encoded([ids,digest(t),raw]).encode("ascii"))
                c.execute("INSERT INTO guarded_capability_v95 VALUES(?,?,?,?)",(*ids,raw,seal));return pair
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
def issue_guarded(b,p,co,issuer):
    if type(b) is not Broker or type(p) is not ContextPlan or type(co) is not PinnedCoordinator or co._broker is not b or not key_matches(issuer,b.issuer):return None
    try:
        t=b._pending_internal(p)
        if t is None:return None
        principal=p.inner.task.principal;res=p.inner.tool.resource
        a=co.check(Binding(principal.namespace,principal.user,res.object,"can_view","read"));b.clear_observation()
        if a is not True or b._pending_internal(p)!=t:return None
        w=co.check(Binding(principal.namespace,principal.user,res.object,"can_edit","write"));b.clear_observation()
        if w is not True:return None
        return b._mint_pair(p,issuer,t)
    except Exception:return None
def guarded_worker(port,pair,value,receipt):
    if not isinstance(receipt,Ed25519PublicKey):return native.unknown()
    try:
        data={"port":port,"pair":pair,"value":value,"provider_public":native.public_hex(receipt)}
        p=subprocess.run([sys.executable,"-B",str(HERE/"worker95.py")],input=json.dumps(data),text=True,capture_output=True,check=True,timeout=15)
        x=native.parse(p.stdout);k=x.get("status")
        if k in ("committed","historical","cancelled"):return x if native.verify_terminal(receipt,pair["ticket"],x,k) else native.unknown()
        return native.deny() if k=="deny" else native.unknown()
    except Exception:return native.unknown()
def cancel_guarded(b,p,port,canceller,*,fingerprint,confirmed):
    if type(b) is not Broker or type(p) is not ContextPlan or not key_matches(canceller,b.canceller) or confirmed is not True or not _hex(fingerprint):return native.deny()
    try:
        pair=b.cancelled_pair(p,fingerprint)
        if pair is None:
            ok=b.cancel_handoff(p,fingerprint=fingerprint,confirmed=True);pair=b.cancelled_pair(p,fingerprint)
            if pair is None:return native.unknown() if ok or b.locally_cancelled(p,fingerprint) else native.deny()
        t=pair["ticket"];x=native.cancel_http(port,t,native.cancel_request(canceller,t));k=x.get("status")
        return x if k in ("cancelled","historical") and native.verify_terminal(b.receipt,t,x,k) else native.unknown()
    except Exception:return native.unknown()
def reconcile_guarded(b,p,port):
    if type(b) is not Broker or type(p) is not ContextPlan:return native.unknown()
    try:
        pair=b.pair(p)
        if pair is None:return native.unknown()
        t=pair["ticket"];x=native.lookup(port,t);k=x.get("status")
        return x if k in ("cancelled","historical") and native.verify_terminal(b.receipt,t,x,k) else native.unknown()
    except Exception:return native.unknown()
