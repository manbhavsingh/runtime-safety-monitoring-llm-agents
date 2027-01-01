"""Cooperative provider direct actual policy guard; localhost only."""
import sys,threading,http.client
from pathlib import Path
from http.server import ThreadingHTTPServer
HERE=Path(__file__).resolve().parent
for v in ("v91","v42","v21","v83"):sys.path.insert(0,str(HERE.parent/v))
import separated91 as native
from pinned import Authority,_FrozenStore
from policy_authority import Store,Binding,Engine
FIELDS={"ticket_digest","authority","subject","object","relations"}
def authority_values(a):
    if type(a) is not Authority:raise ValueError("exact policy authority")
    return [a.namespace,a.store_id,a.model_id]
def body(t,a,subject,target):
    Binding(a.namespace,subject,target,"can_view","read")
    Binding(a.namespace,subject,target,"can_edit","write")
    return {"ticket_digest":native.digest(t),"authority":authority_values(a),"subject":subject,"object":target,"relations":["can_view","can_edit"]}
def guard(k,t,a,subject,target):
    if not native.valid_shape(t):raise ValueError("exact ticket")
    return native.signed(k,b"provider-policy-guard",body(t,a,subject,target))
class Provider(native.Provider):
    def __init__(self,*a,store,policy_resources,**kw):
        if type(store) is not Store or type(policy_resources) is not dict or not policy_resources or any(not native.ident(r) or type(x) is not str or ":" not in x or len(x)>512 for r,x in policy_resources.items()):raise ValueError("exact pinned resource mapping")
        self.authority=Authority.from_store(store);self.policy_resources=dict(policy_resources)
        self.policy_store=_FrozenStore(store.engine,self.authority.store_id,self.authority.model_id,self.authority.namespace)
        self.policy_check=self.policy_store.check;self.checks=0;self.before_commit=lambda:None
        super().__init__(*a,**kw)
        with self.tx() as c:c.execute("CREATE TABLE IF NOT EXISTS policy_guard_v94(operation_id TEXT PRIMARY KEY,guard TEXT NOT NULL,seal TEXT NOT NULL)")
    def _meta_body(self,n):
        return {**super()._meta_body(n),"protocol":94,"authority":authority_values(self.authority),"policy_resources":self.policy_resources}
    def _guard_valid(self,t,g):
        try:
            if not self._valid(t) or not native.verified(self.issuer,b"provider-policy-guard",g,FIELDS):return False
            if self.policy_resources.get(t["resource"])!=g["object"]:return False
            b=body(t,self.authority,g["subject"],g["object"])
            return all(type(g[k]) is type(v) and g[k]==v for k,v in b.items())
        except Exception:return False
    def _sealed_guard(self,c,t,g):
        b={"ticket_digest":native.digest(t),"guard":g}
        return native.signed(self.receipt,b"guard-record",b)["signature"]
    def _guard_record(self,c,t):
        x=c.execute("SELECT guard,seal FROM policy_guard_v94 WHERE operation_id=?",(t["operation_id"],)).fetchone()
        if x is None:return None
        g=native.parse(x["guard"]);b={"ticket_digest":native.digest(t),"guard":g}
        return g if self._guard_valid(t,g) and native.verified(self.receipt_pub,b"guard-record",{**b,"signature":x["seal"]},set(b)) else None
    def _terminal(self,c,t):
        x=super()._terminal(c,t)
        if x is not None and x["status"]=="historical" and self._guard_record(c,t) is None:return native.unknown()
        return x
    def apply(self,t,value):return native.deny() # old bare protocol permanently disabled
    def guarded_apply(self,t,g,value):
        if not self._guard_valid(t,g) or not native.valid_value(value) or t["payload_digest"]!=native.digest(value):return native.deny()
        try:
            with self.tx() as c:
                if self.meta(c) is None:return native.deny()
                old=self._terminal(c,t)
                if old is not None:
                    if old["status"]=="historical" and self._guard_record(c,t)!=g:return native.deny()
                    return old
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
                if n is None or n>=t["expires_ms"]:return native.deny()
                v=r[0]+1
                if c.execute("UPDATE docs SET version=?,value=?,signature=? WHERE resource=? AND version=?",(v,value,self._doc_seal(t["resource"],v,value),t["resource"],r[0])).rowcount!=1:raise RuntimeError("CAS")
                c.execute("INSERT INTO policy_guard_v94 VALUES(?,?,?)",(t["operation_id"],native.enc(g).decode("ascii"),self._sealed_guard(c,t,g)))
                return self._write_terminal(c,t,"committed")
        except Exception:return native.unknown()
class Handler(native.Handler):
    def do_POST(self):
        if self.path=="/v1/replace":self.reply(403,native.deny());return
        if self.path!="/v2/replace":return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            v=native.parse(self.rfile.read(int(n[0])))
            if type(v) is not dict or set(v)!={"ticket","guard","value"}:raise ValueError("shape")
            p=self.server.provider;x=p.guarded_apply(v["ticket"],v["guard"],v["value"])
            if p.drop(x["status"]):self.close_connection=True;return
            self.reply(200 if x["status"] in ("committed","historical","cancelled") else 503 if x["status"]=="unknown" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,native.deny())
def start(p):
    if type(p) is not Provider:raise ValueError("guarded fictional provider required")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p;t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
stop=native.stop
def submit(port,t,g,value):
    if type(port) is not int or not 1<=port<=65535:return native.unknown()
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=10)
    try:
        c.request("POST","/v2/replace",native.enc({"ticket":t,"guard":g,"value":value}),{"Content-Type":"application/json"});r=c.getresponse();x=native.parse(r.read(65536))
        return x if type(x) is dict and x.get("status") in ("committed","historical","cancelled","deny","unknown") else native.unknown()
    except (OSError,ValueError,TypeError,http.client.HTTPException):return native.unknown()
    finally:c.close()
