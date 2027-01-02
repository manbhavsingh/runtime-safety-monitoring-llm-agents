"""Cooperative fictional effect provider with salted, minimized locally versioned policy context."""
import json,sys,secrets,http.client,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
HERE=Path(__file__).resolve().parent
for v in ("v91","v42","v21"):sys.path.insert(0,str(HERE.parent/v))
import separated91 as native
from pinned import Authority
from policy_authority import Store
PUB={"provider","resource","scope_digest","previous","context","expires_ms"}
REQ={"provider","resource","scope_digest","nonce","expires_ms"}
OBS={"provider","resource","scope_digest","request_digest","revision","context_version","context_commitment","observed_ms","expires_ms"}
GUARD={"provider","resource","scope_digest","ticket_digest","request","receipt"}
STATE={"provider","resource","scope_digest","version","context","salt","expires_ms"}
RESOURCE="fixture-doc"
def scope(store,user,obj,relation):
    a=Authority.from_store(store)
    if any(type(x) is not str or not 1<=len(x)<=512 for x in (user,obj,relation)):raise ValueError("scope")
    return {"namespace":a.namespace,"store_id":a.store_id,"model_id":a.model_id,"user":user,"object":obj,"relation":relation}
def context_valid(v):
    # Exact bounded JSON context, never executable. Official fixture values
    # may be scalar or nested. Exclude arbitrary/unbounded data.
    def valid(x,depth=0):
        if depth>5:return False
        if type(x) is str:return len(x)<=512 and all(32<=ord(c)<127 for c in x)
        if type(x) is bool or x is None:return True
        if type(x) is int:return -(2**53)<x<2**53
        if type(x) is list:return len(x)<=32 and all(valid(a,depth+1) for a in x)
        if type(x) is dict:return len(x)<=32 and all(type(k) is str and 1<=len(k)<=128 and k.isascii() and all(32<=ord(c)<127 for c in k) and valid(y,depth+1) for k,y in x.items())
        return False
    try:return type(v) is dict and bool(v) and valid(v) and len(native.enc(v))<=4096
    except (ValueError,TypeError,RecursionError):return False
def check_policy(store,p,c):
    try:
        if scope(store,p["user"],p["object"],p["relation"])!=p:return None
        body={"authorization_model_id":p["model_id"],"tuple_key":{"user":p["user"],"object":p["object"],"relation":p["relation"]},"consistency":"HIGHER_CONSISTENCY"}
        if c is not None:
            if not context_valid(c):return None
            body["context"]=c
        x=store.engine.req("POST",f'/stores/{p["store_id"]}/check',body).get("allowed")
        return x if type(x) is bool else None
    except Exception:return None
def publish_request(key,provider,p,previous,ctx,expires):
    if not context_valid(ctx) or type(previous) is not int or not 0<=previous<native.MAX or not native.integer(expires):raise ValueError("publish shape")
    return native.signed(key,b"context-publish-v105",{"provider":provider,"resource":RESOURCE,"scope_digest":native.digest(p),"previous":previous,"context":ctx,"expires_ms":expires})
def observe_request(issuer,provider,p,expires):
    if not native.integer(expires):raise ValueError("lease")
    return native.signed(issuer,b"context-observe-v105",{"provider":provider,"resource":RESOURCE,"scope_digest":native.digest(p),"nonce":secrets.token_hex(16),"expires_ms":expires})
def commitment(context,salt):
    if not context_valid(context) or type(salt) is not str or not native.HEX.fullmatch(salt):raise ValueError("witness shape")
    return native.digest({"domain":"trusted-context-v105","context":context,"salt":salt})
def verify_observation(issuer,provider_key,p,req,r,now=None):
    try:
        return native.verified(issuer,b"context-observe-v105",req,REQ) and native.verified(provider_key,b"context-receipt-v105",r,OBS) and all(r[k]==req[k] for k in ("provider","resource","scope_digest")) and r["resource"]==RESOURCE and r["scope_digest"]==native.digest(p) and r["request_digest"]==native.digest(req) and native.integer(r["revision"]) and native.integer(r["context_version"]) and type(r["context_commitment"]) is str and native.HEX.fullmatch(r["context_commitment"]) and native.integer(r["observed_ms"]) and native.integer(r["expires_ms"]) and r["observed_ms"]<r["expires_ms"]<=req["expires_ms"] and (now is None or native.integer(now) and r["observed_ms"]<=now<r["expires_ms"])
    except Exception:return False
def verify_witness(r,w):
    try:return type(w) is dict and set(w)=={"context","salt"} and commitment(w["context"],w["salt"])==r["context_commitment"]
    except Exception:return False
def force_pair(issuer,provider_key,p,req,r,operation,value,now):
    # Trusted issuer test helper to probe the independent provider decision.
    # Worker obtains no context values or witness salt.
    if not verify_observation(issuer.public_key(),provider_key,p,req,r,now):return None
    t=native.issue(issuer,r["provider"],RESOURCE,operation,r["revision"],value,r["expires_ms"])
    g=native.signed(issuer,b"context-guard-v105",{"provider":r["provider"],"resource":RESOURCE,"scope_digest":native.digest(p),"ticket_digest":native.digest(t),"request":req,"receipt":r})
    return {"ticket":t,"guard":g}
def issue_pair(store,issuer,provider_key,p,req,r,w,operation,value,now):
    if not verify_observation(issuer.public_key(),provider_key,p,req,r,now) or not verify_witness(r,w):return None,None
    decision=check_policy(store,p,w["context"])
    return (force_pair(issuer,provider_key,p,req,r,operation,value,now) if decision is True else None),decision
class Provider(native.Provider):
    def __init__(self,db,*,store,p,publisher,**kw):
        if type(store) is not Store or scope(store,p["user"],p["object"],p["relation"])!=p or not isinstance(publisher,Ed25519PublicKey):raise ValueError("actual pinned contextual authority")
        self.scope=json.loads(native.enc(p));self.store=store;self.publisher=publisher;self.checks=[];self.before_commit=lambda:None
        if native.public_hex(publisher) in (native.public_hex(kw["issuer"]),native.public_hex(kw["canceller"]),native.public_hex(kw["receipt"].public_key())):raise ValueError("distinct context role")
        existed=Path(db).exists();super().__init__(db,**kw)
        with self.tx() as c:
            if not existed:
                c.execute("CREATE TABLE trusted_context(resource TEXT PRIMARY KEY,body TEXT NOT NULL,seal TEXT NOT NULL)")
                c.execute("CREATE TABLE context_guards(operation_id TEXT PRIMARY KEY,body TEXT NOT NULL,seal TEXT NOT NULL)")
            elif not all(c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?",(name,)).fetchone() for name in ("trusted_context","context_guards")):raise ValueError("missing context store")
    def _meta_body(self,n):return {**super()._meta_body(n),"protocol":105,"publisher":native.public_hex(self.publisher),"scope":self.scope}
    def _current(self,c):
        r=c.execute("SELECT body,seal FROM trusted_context WHERE resource=?",(RESOURCE,)).fetchone()
        if r is None:return None
        x=native.parse(r["body"])
        if not native.verified(self.receipt_pub,b"context-state-v105",{**x,"signature":r["seal"]},STATE) or x["provider"]!=self.provider or x["resource"]!=RESOURCE or x["scope_digest"]!=native.digest(self.scope) or not native.integer(x["version"]) or not native.integer(x["expires_ms"]) or not context_valid(x["context"]) or type(x["salt"]) is not str or not native.HEX.fullmatch(x["salt"]):raise ValueError("invalid durable context")
        return x
    def publish(self,req):
        try:
            if not native.verified(self.publisher,b"context-publish-v105",req,PUB) or req["provider"]!=self.provider or req["resource"]!=RESOURCE or req["scope_digest"]!=native.digest(self.scope) or type(req["previous"]) is not int or not 0<=req["previous"]<native.MAX or not native.integer(req["expires_ms"]) or not context_valid(req["context"]):return native.deny()
            with self.tx() as c:
                n=self._advance(c);old=self._current(c)
                if n is None or n>=req["expires_ms"] or req["previous"]!=(old["version"] if old else 0):return native.deny()
                x={"provider":self.provider,"resource":RESOURCE,"scope_digest":native.digest(self.scope),"version":req["previous"]+1,"context":req["context"],"salt":secrets.token_hex(32),"expires_ms":req["expires_ms"]}
                seal=native.signed(self.receipt,b"context-state-v105",x)["signature"]
                c.execute("INSERT INTO trusted_context VALUES(?,?,?) ON CONFLICT(resource) DO UPDATE SET body=excluded.body,seal=excluded.seal",(RESOURCE,native.enc(x).decode("ascii"),seal))
                return {"status":"published","version":x["version"]}
        except Exception:return native.unknown()
    def observe(self,req):
        try:
            if not native.verified(self.issuer,b"context-observe-v105",req,REQ) or req["provider"]!=self.provider or req["resource"]!=RESOURCE or req["scope_digest"]!=native.digest(self.scope) or not native.ident(req["nonce"]) or not native.integer(req["expires_ms"]):return native.deny()
            with self.tx() as c:
                n=self._advance(c);x=self._current(c);r=self._state(c,RESOURCE)
                if n is None or x is None or r is None:return native.unknown()
                expires=min(req["expires_ms"],x["expires_ms"])
                if n>=expires:return native.deny()
                b={"provider":self.provider,"resource":RESOURCE,"scope_digest":native.digest(self.scope),"request_digest":native.digest(req),"revision":r[0],"context_version":x["version"],"context_commitment":commitment(x["context"],x["salt"]),"observed_ms":n,"expires_ms":expires}
                return {"status":"observed","receipt":native.signed(self.receipt,b"context-receipt-v105",b),"witness":{"context":x["context"],"salt":x["salt"]}}
        except Exception:return native.unknown()
    def apply(self,t,value):return native.deny() # old unguarded route disabled
    def _guard_valid(self,t,g):
        try:
            return self._valid(t) and native.verified(self.issuer,b"context-guard-v105",g,GUARD) and g["provider"]==t["provider"]==self.provider and g["resource"]==t["resource"]==RESOURCE and g["scope_digest"]==native.digest(self.scope) and g["ticket_digest"]==native.digest(t) and verify_observation(self.issuer,self.receipt_pub,self.scope,g["request"],g["receipt"]) and t["expected_version"]==g["receipt"]["revision"] and t["expires_ms"]<=g["receipt"]["expires_ms"]
        except Exception:return False
    def _guard_record(self,c,t):
        x=c.execute("SELECT body,seal FROM context_guards WHERE operation_id=?",(t["operation_id"],)).fetchone()
        if x is None:return None
        b=native.parse(x["body"])
        if b.get("ticket_digest")!=native.digest(t) or not native.verified(self.receipt_pub,b"context-guard-record-v105",{**b,"signature":x["seal"]},{"ticket_digest","guard_digest"}):return None
        return b
    def guarded_apply(self,t,g,value):
        if not self._guard_valid(t,g) or not native.valid_value(value) or t["payload_digest"]!=native.digest(value):return native.deny()
        try:
            with self.tx() as c:
                if self.meta(c) is None:return native.deny()
                prior=self._terminal(c,t)
                if prior is not None:
                    if prior["status"]=="historical":
                        gr=self._guard_record(c,t)
                        if gr is None or gr["guard_digest"]!=native.digest(g):return native.deny()
                    return prior
                n=self._advance(c);x=self._current(c);r=self._state(c,RESOURCE);obs=g["receipt"]
                if n is None or x is None or r is None:return native.unknown()
                if n>=min(t["expires_ms"],obs["expires_ms"],x["expires_ms"]) or r[0]!=t["expected_version"] or r[0]>=native.MAX or x["version"]!=obs["context_version"] or commitment(x["context"],x["salt"])!=obs["context_commitment"]:return native.deny()
                decision=check_policy(self.store,self.scope,x["context"]);self.checks.append(decision)
                if decision is False:return native.deny()
                if decision is not True:return native.unknown()
                self.before_commit()
                n=self._advance(c);current=self._current(c)
                if n is None or current!=x or n>=min(t["expires_ms"],obs["expires_ms"],x["expires_ms"]):return native.deny()
                v=r[0]+1
                if c.execute("UPDATE docs SET version=?,value=?,signature=? WHERE resource=? AND version=?",(v,value,self._doc_seal(RESOURCE,v,value),RESOURCE,r[0])).rowcount!=1:raise RuntimeError("CAS")
                b={"ticket_digest":native.digest(t),"guard_digest":native.digest(g)}
                c.execute("INSERT INTO context_guards VALUES(?,?,?)",(t["operation_id"],native.enc(b).decode("ascii"),native.signed(self.receipt,b"context-guard-record-v105",b)["signature"]))
                return self._write_terminal(c,t,"committed")
        except Exception:return native.unknown()
class Handler(native.Handler):
    def do_POST(self):
        if self.path not in ("/v5/publish","/v5/observe","/v5/replace"):return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            v=native.parse(self.rfile.read(int(n[0])));p=self.server.provider
            if self.path=="/v5/publish":x=p.publish(v)
            elif self.path=="/v5/observe":x=p.observe(v)
            elif type(v) is dict and set(v)=={"ticket","guard","value"}:x=p.guarded_apply(v["ticket"],v["guard"],v["value"])
            else:raise ValueError("shape")
            if self.path=="/v5/replace" and p.drop(x["status"]):self.close_connection=True;return
            self.reply(200 if x["status"] in ("published","observed","committed","historical","cancelled") else 503 if x["status"]=="unknown" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,native.deny())
def start(p):
    if type(p) is not Provider:raise ValueError("contextual fictional provider")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p;t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
stop=native.stop
def rpc(port,path,v):
    if type(port) is not int or not 1<=port<=65535 or path not in ("/v5/publish","/v5/observe","/v5/replace"):return native.unknown()
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=10)
    try:
        c.request("POST",path,native.enc(v),{"Content-Type":"application/json"});r=c.getresponse();x=native.parse(r.read(65536))
        return x if type(x) is dict and x.get("status") in ("published","observed","committed","historical","cancelled","deny","unknown") else native.unknown()
    except (OSError,ValueError,TypeError,http.client.HTTPException):return native.unknown()
    finally:c.close()
def publish_http(port,r):return rpc(port,"/v5/publish",r)
def observe_http(port,r):return rpc(port,"/v5/observe",r)
def submit(port,pair,value):return rpc(port,"/v5/replace",{**pair,"value":value})
