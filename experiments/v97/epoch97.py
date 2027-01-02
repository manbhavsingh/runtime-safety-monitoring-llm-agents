"""Coordinated local provider authorization epoch fence; fictional only."""
import sys,secrets,http.client,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
HERE=Path(__file__).resolve().parent
for v in ("v94","v91","v83"):sys.path.insert(0,str(HERE.parent/v))
import guard94 as direct
import separated91 as native
from guard94 import Authority,Binding,Engine
G_FIELDS=direct.FIELDS|{"epoch","activation"}
F_FIELDS={"provider","operation","expected_epoch"}
STATE_FIELDS={"provider","epoch","open","activation"}
ACK_FIELDS=STATE_FIELDS|{"request_digest"}
def epoch_guard(k,t,a,subject,target,epoch,activation):
    if not native.valid_shape(t) or not native.integer(epoch) or type(activation) is not str or not native.HEX.fullmatch(activation):raise ValueError("exact epoch activation")
    return native.signed(k,b"epoch-guard",{**direct.body(t,a,subject,target),"epoch":epoch,"activation":activation})
def fence_request(k,provider,operation,epoch):
    if not native.ident(provider) or operation not in ("close","open") or not native.integer(epoch):raise ValueError("fence request")
    return native.signed(k,b"fence-request",{"provider":provider,"operation":operation,"expected_epoch":epoch})
def valid_request(k,x):
    return native.verified(k,b"fence-request",x,F_FIELDS) and native.ident(x["provider"]) and x["operation"] in ("close","open") and native.integer(x["expected_epoch"])
def state_matches(p,x,e,op):
    return (type(x) is dict and x.get("provider")==p and type(x.get("epoch")) is int and x["epoch"]==e and x.get("open") is op and ((type(x.get("activation")) is str and native.HEX.fullmatch(x["activation"]) is not None) if op else x.get("activation") is None))
def verify_ack(k,req,x,epoch,open_):
    if type(x) is not dict or set(x)!={"status","receipt"} or x["status"]!="ack":return False
    r=x["receipt"]
    return native.verified(k,b"fence-ack",r,ACK_FIELDS) and state_matches(req["provider"],r,epoch,open_) and r["request_digest"]==native.digest(req)
def verify_status(k,p,x,epoch,open_):
    if type(x) is not dict or set(x)!={"status","state","request_nonce"} or x["status"]!="current":return False
    r=x["state"]
    return native.verified(k,b"fence-current",r,STATE_FIELDS|{"nonce"}) and state_matches(p,r,epoch,open_) and type(x["request_nonce"]) is str and native.HEX.fullmatch(x["request_nonce"]) is not None and r["nonce"]==x["request_nonce"]
class Provider(direct.Provider):
    def __init__(self,db,*a,administrator,**kw):
        if not isinstance(administrator,Ed25519PublicKey):raise ValueError("operator public key")
        self.admin=administrator;self.admin_pin=native.public_hex(administrator);self.drop_fence=False
        if self.admin_pin in {native.public_hex(kw["issuer"]),native.public_hex(kw["canceller"]),native.public_hex(kw["receipt"].public_key())}:raise ValueError("distinct policy operator role")
        init=not Path(db).exists()
        super().__init__(db,*a,**kw)
        with self.tx() as c:
            if init:
                c.execute("CREATE TABLE fence_state(id INTEGER PRIMARY KEY CHECK(id=1),epoch INTEGER NOT NULL,open INTEGER NOT NULL,activation TEXT,seal TEXT NOT NULL)")
                c.execute("CREATE TABLE fence_receipts(request_digest TEXT PRIMARY KEY,receipt TEXT NOT NULL)")
                self._set_fence(c,1,True,secrets.token_hex(32))
            elif self._fence(c) is None:raise ValueError("fence state is unavailable")
    def _meta_body(self,n):return {**super()._meta_body(n),"protocol":97,"administrator":self.admin_pin}
    def _state_body(self,e,op,activation):return {"provider":self.provider,"epoch":e,"open":op,"activation":activation}
    def _set_fence(self,c,e,op,activation):
        b=self._state_body(e,op,activation);s=native.signed(self.receipt,b"fence-state",b)["signature"]
        c.execute("INSERT INTO fence_state VALUES(1,?,?,?,?) ON CONFLICT(id) DO UPDATE SET epoch=excluded.epoch,open=excluded.open,activation=excluded.activation,seal=excluded.seal",(e,int(op),activation,s))
    def _fence(self,c):
        x=c.execute("SELECT epoch,open,activation,seal FROM fence_state WHERE id=1").fetchone()
        if x is None or x["open"] not in (0,1) or not native.integer(x["epoch"]):return None
        b=self._state_body(x["epoch"],bool(x["open"]),x["activation"])
        if not state_matches(self.provider,b,x["epoch"],bool(x["open"])) or not native.verified(self.receipt_pub,b"fence-state",{**b,"signature":x["seal"]},STATE_FIELDS):return None
        return b
    def epoch_status(self,nonce):
        if type(nonce) is not str or not native.HEX.fullmatch(nonce):return native.deny()
        try:
            with self.tx() as c:
                if self.meta(c) is None:return native.unknown()
                b=self._fence(c)
                return {"status":"current","state":native.signed(self.receipt,b"fence-current",{**b,"nonce":nonce})} if b is not None else native.unknown()
        except Exception:return native.unknown()
    def fence(self,req):
        if not valid_request(self.admin,req) or req["provider"]!=self.provider:return native.deny()
        try:
            with self.tx() as c:
                if self.meta(c) is None:return native.unknown()
                b=self._fence(c)
                if b is None:return native.unknown()
                dg=native.digest(req);old=c.execute("SELECT receipt FROM fence_receipts WHERE request_digest=?",(dg,)).fetchone()
                expected=req["expected_epoch"]+(1 if req["operation"]=="close" else 0);opened=req["operation"]=="open"
                if old is not None:
                    out={"status":"ack","receipt":native.parse(old["receipt"])}
                    return out if verify_ack(self.receipt_pub,req,out,expected,opened) else native.unknown()
                if b["epoch"]!=req["expected_epoch"] or b["open"] is opened or not native.integer(expected):return native.deny()
                activation=secrets.token_hex(32) if opened else None
                self._set_fence(c,expected,opened,activation);r=native.signed(self.receipt,b"fence-ack",{**self._state_body(expected,opened,activation),"request_digest":dg})
                c.execute("INSERT INTO fence_receipts VALUES(?,?)",(dg,native.enc(r).decode("ascii")));return {"status":"ack","receipt":r}
        except Exception:return native.unknown()
    def _guard_valid(self,t,g):
        try:
            if not self._valid(t) or not native.verified(self.issuer,b"epoch-guard",g,G_FIELDS) or self.policy_resources.get(t["resource"])!=g["object"] or not native.integer(g["epoch"]) or type(g["activation"]) is not str or not native.HEX.fullmatch(g["activation"]):return False
            b=direct.body(t,self.authority,g["subject"],g["object"])
            return all(type(g[k]) is type(v) and g[k]==v for k,v in b.items())
        except Exception:return False
    def _guard_open(self,c,g):
        b=self._fence(c)
        return b is not None and b["open"] is True and b["epoch"]==g["epoch"] and b["activation"]==g["activation"]
    def guarded_apply(self,t,g,value):
        if not self._guard_valid(t,g) or not native.valid_value(value) or t["payload_digest"]!=native.digest(value):return native.deny()
        try:
            with self.tx() as c:
                if self.meta(c) is None:return native.deny()
                old=self._terminal(c,t)
                if old is not None:
                    if old["status"]=="historical" and self._guard_record(c,t)!=g:return native.deny()
                    return old
                if not self._guard_open(c,g):return native.deny()
                n=self._advance(c);r=self._state(c,t["resource"])
                if n is None or n>=t["expires_ms"] or r is None or r[0]!=t["expected_version"] or r[0]>=native.MAX:return native.deny()
                for rel,op in (("can_view","read"),("can_edit","write")):
                    try:
                        self.checks+=1;decision=self.policy_check(Binding(self.authority.namespace,g["subject"],g["object"],rel,op))
                    except Exception:return native.unknown()
                    if decision is False:return native.deny()
                    if decision is not True:return native.unknown()
                # Deliberately external to the FGA transaction: a test can
                # cause an authority mutation at this precise residual gap.
                self.before_commit()
                n=self._advance(c)
                if n is None or n>=t["expires_ms"] or not self._guard_open(c,g):return native.deny()
                v=r[0]+1
                if c.execute("UPDATE docs SET version=?,value=?,signature=? WHERE resource=? AND version=?",(v,value,self._doc_seal(t["resource"],v,value),t["resource"],r[0])).rowcount!=1:raise RuntimeError("CAS")
                c.execute("INSERT INTO policy_guard_v94 VALUES(?,?,?)",(t["operation_id"],native.enc(g).decode("ascii"),self._sealed_guard(c,t,g)))
                return self._write_terminal(c,t,"committed")
        except Exception:return native.unknown()
class Handler(direct.Handler):
    def do_POST(self):
        if self.path=="/v2/replace":self.reply(403,native.deny());return
        if self.path not in ("/v3/replace","/v3/status","/v3/fence"):return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            v=native.parse(self.rfile.read(int(n[0])));p=self.server.provider
            if self.path=="/v3/replace":
                if type(v) is not dict or set(v)!={"ticket","guard","value"}:raise ValueError("shape")
                x=p.guarded_apply(v["ticket"],v["guard"],v["value"])
                if p.drop(x["status"]):self.close_connection=True;return
            elif self.path=="/v3/status":x=p.epoch_status(v)
            else:
                x=p.fence(v)
                with p.lock:
                    lost=p.drop_fence and x["status"]=="ack"
                    if lost:p.drop_fence=False
                if lost:self.close_connection=True;return
            self.reply(200 if x["status"] in ("committed","historical","cancelled","current","ack") else 503 if x["status"]=="unknown" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,native.deny())
def start(p):
    if type(p) is not Provider:raise ValueError("epoch fictional provider required")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p;t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
stop=native.stop
def rpc(port,path,v):
    if type(port) is not int or not 1<=port<=65535 or path not in ("/v3/replace","/v3/fence","/v3/status"):return native.unknown()
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=10)
    try:
        c.request("POST",path,native.enc(v),{"Content-Type":"application/json"});r=c.getresponse();x=native.parse(r.read(65536))
        return x if type(x) is dict and x.get("status") in ("committed","historical","cancelled","deny","unknown","ack","current") else native.unknown()
    except (OSError,ValueError,TypeError,http.client.HTTPException):return native.unknown()
    finally:c.close()
def submit(port,t,g,value):return rpc(port,"/v3/replace",{"ticket":t,"guard":g,"value":value})
def fence_http(port,req):return rpc(port,"/v3/fence",req)
def status_http(port):
    n=secrets.token_hex(32);x=rpc(port,"/v3/status",n)
    return {**x,"request_nonce":n} if x.get("status")=="current" else native.unknown()
