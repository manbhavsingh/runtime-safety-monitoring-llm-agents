"""Role-separated cooperative fictional delivery protocol (Ed25519, loopback)."""
import json,hashlib,re,sqlite3,http.client,threading
from contextlib import contextmanager
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from cryptography.exceptions import InvalidSignature

ID=re.compile(r"[a-zA-Z0-9_-]{1,100}\Z")
HEX=re.compile(r"[0-9a-f]{64}\Z")
SIG=re.compile(r"[0-9a-f]{128}\Z")
MAX=2**63-2
FIELDS={"provider","resource","operation_id","expected_version","payload_digest","expires_ms"}
def integer(n):return type(n) is int and 1<=n<=MAX
def ident(s):return type(s) is str and ID.fullmatch(s) is not None
def valid_value(v):return type(v) is str and 1<=len(v)<=4096 and all(0x20<=ord(x)<0x7f for x in v)
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return hashlib.sha256(enc(v)).hexdigest()
def public_hex(k):
    if not isinstance(k,Ed25519PublicKey):raise ValueError("public Ed25519 key required")
    return k.public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
def signed(k,domain,body):
    if not isinstance(k,Ed25519PrivateKey):raise ValueError("private signing role required")
    return {**body,"signature":k.sign(b"runtime-safety-v91:"+domain+b":"+enc(body)).hex()}
def verified(k,domain,x,fields):
    try:
        if not isinstance(k,Ed25519PublicKey) or type(x) is not dict or set(x)!=fields|{"signature"} or type(x["signature"]) is not str or not SIG.fullmatch(x["signature"]):return False
        b={a:v for a,v in x.items() if a!="signature"};k.verify(bytes.fromhex(x["signature"]),b"runtime-safety-v91:"+domain+b":"+enc(b));return True
    except (InvalidSignature,ValueError,TypeError,OverflowError,RecursionError):return False
def valid_shape(t):
    return type(t) is dict and set(t)==FIELDS|{"signature"} and all(ident(t[k]) for k in ("provider","resource","operation_id")) and integer(t["expected_version"]) and integer(t["expires_ms"]) and type(t["payload_digest"]) is str and HEX.fullmatch(t["payload_digest"]) is not None and type(t["signature"]) is str and SIG.fullmatch(t["signature"]) is not None
def issue(k,p,r,o,v,value,expiry):
    if not valid_value(value):raise ValueError("fictional value")
    t=signed(k,b"issue",{"provider":p,"resource":r,"operation_id":o,"expected_version":v,"payload_digest":digest(value),"expires_ms":expiry})
    if not valid_shape(t):raise ValueError("exact bounded capability")
    return t
def valid_ticket(k,t):return valid_shape(t) and verified(k,b"issue",t,FIELDS)
def terminal_fields(t,outcome):
    return {"provider":t["provider"],"resource":t["resource"],"operation_id":t["operation_id"],"ticket_digest":digest(t),"outcome":outcome,"version":t["expected_version"]+1 if outcome=="committed" else None}
def cancellation_fields(t):
    return {"provider":t["provider"],"resource":t["resource"],"operation_id":t["operation_id"],"ticket_digest":digest(t)}
def cancel_request(k,t):
    if not valid_shape(t):raise ValueError("exact ticket")
    return signed(k,b"cancel",cancellation_fields(t))
def verify_cancel(k,t,x):
    if not valid_shape(t):return False
    b=cancellation_fields(t)
    return verified(k,b"cancel",x,set(b)) and all(x[a]==v for a,v in b.items())
def verify_terminal(k,t,x,kind):
    if kind not in ("committed","historical","cancelled") or not valid_shape(t) or type(x) is not dict or set(x)!={"status","receipt"} or x["status"]!=kind:return False
    b=terminal_fields(t,"cancelled" if kind=="cancelled" else "committed");r=x["receipt"]
    return verified(k,b"terminal",r,set(b)) and all(type(r[a]) is type(v) and r[a]==v for a,v in b.items())
def unknown():return {"status":"unknown"}
def deny():return {"status":"deny"}
def strict_pairs(pairs):
    x={}
    for k,v in pairs:
        if k in x:raise ValueError("duplicate field")
        x[k]=v
    return x
def parse(v):return json.loads(v,object_pairs_hook=strict_pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("constant")))
class Provider:
    def __init__(self,db,*,provider,issuer,canceller,receipt,clock_ms):
        if not ident(provider) or not isinstance(issuer,Ed25519PublicKey) or not isinstance(canceller,Ed25519PublicKey) or not isinstance(receipt,Ed25519PrivateKey) or not callable(clock_ms):raise ValueError("separate roles")
        self.db=Path(db);self.provider=provider;self.issuer=issuer;self.canceller=canceller;self.receipt=receipt;self.receipt_pub=receipt.public_key();self.clock=clock_ms
        self.pins={n:public_hex(k) for n,k in (("issuer",issuer),("canceller",canceller),("receipt",self.receipt_pub))}
        if len(set(self.pins.values()))!=3:raise ValueError("distinct signing roles required")
        self.drop_next=None;self.lock=threading.Lock()
        existed=self.db.exists()
        with self.tx() as c:
            if not existed:
                c.execute("CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL,signature TEXT NOT NULL)")
                c.execute("CREATE TABLE docs (resource TEXT PRIMARY KEY,version INTEGER NOT NULL,value TEXT NOT NULL,signature TEXT NOT NULL)")
                c.execute("CREATE TABLE terminal (operation_id TEXT PRIMARY KEY,ticket_digest TEXT NOT NULL,receipt TEXT NOT NULL)")
                n=self.clock()
                if not integer(n):raise ValueError("clock")
                self._set_meta(c,n)
            elif self.meta(c) is None:raise ValueError("provider configuration/state not authenticated")
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.db,timeout=5,isolation_level=None)
        c.row_factory=sqlite3.Row
        try:
            c.execute("BEGIN IMMEDIATE");yield c;c.execute("COMMIT")
        except Exception:
            if c.in_transaction:c.execute("ROLLBACK")
            raise
        finally:c.close()
    def _meta_body(self,n):return {"provider":self.provider,"pins":self.pins,"clock_ms":n,"protocol":91}
    def _set_meta(self,c,n):
        body=self._meta_body(n);sig=signed(self.receipt,b"meta",body)["signature"]
        c.execute("INSERT INTO meta VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body,signature=excluded.signature",(enc(body).decode("ascii"),sig))
    def meta(self,c):
        r=c.execute("SELECT body,signature FROM meta WHERE id=1").fetchone()
        if r is None:return None
        b=parse(r["body"]);n=b.get("clock_ms")
        if not integer(n) or b!=self._meta_body(n) or not verified(self.receipt_pub,b"meta",{**b,"signature":r["signature"]},set(b)):return None
        return n
    def _advance(self,c):
        old=self.meta(c);n=self.clock()
        if old is None or not integer(n) or n<old:return None
        self._set_meta(c,n);return n
    def _doc(self,r,v,value):return {"provider":self.provider,"resource":r,"version":v,"value":value}
    def _doc_seal(self,r,v,value):return signed(self.receipt,b"doc",self._doc(r,v,value))["signature"]
    def _state(self,c,r):
        x=c.execute("SELECT version,value,signature FROM docs WHERE resource=?",(r,)).fetchone()
        if x is None or not integer(x["version"]) or not valid_value(x["value"]):return None
        b=self._doc(r,x["version"],x["value"])
        return (x["version"],x["value"]) if verified(self.receipt_pub,b"doc",{**b,"signature":x["signature"]},set(b)) else None
    def seed(self,r,value):
        if not ident(r) or not valid_value(value):return False
        try:
            with self.tx() as c:
                if self.meta(c) is None or c.execute("SELECT 1 FROM docs WHERE resource=?",(r,)).fetchone():return False
                c.execute("INSERT INTO docs VALUES(?,?,?,?)",(r,1,value,self._doc_seal(r,1,value)));return True
        except Exception:return False
    def state(self,r):
        try:
            with self.tx() as c:return self._state(c,r) if self.meta(c) is not None else None
        except Exception:return None
    def _valid(self,t):return valid_ticket(self.issuer,t) and t["provider"]==self.provider
    def _terminal(self,c,t):
        x=c.execute("SELECT ticket_digest,receipt FROM terminal WHERE operation_id=?",(t["operation_id"],)).fetchone()
        if x is None:return None
        if x["ticket_digest"]!=digest(t):return deny()
        r=parse(x["receipt"]);k="historical" if type(r) is dict and r.get("outcome")=="committed" else "cancelled"
        out={"status":k,"receipt":r}
        return out if verify_terminal(self.receipt_pub,t,out,k) else unknown()
    def _write_terminal(self,c,t,outcome):
        r=signed(self.receipt,b"terminal",terminal_fields(t,outcome))
        c.execute("INSERT INTO terminal VALUES(?,?,?)",(t["operation_id"],digest(t),enc(r).decode("ascii")))
        return {"status":outcome,"receipt":r}
    def apply(self,t,value):
        if not self._valid(t) or not valid_value(value) or t["payload_digest"]!=digest(value):return deny()
        try:
            with self.tx() as c:
                if self.meta(c) is None:return deny()
                old=self._terminal(c,t)
                if old is not None:return old
                n=self._advance(c);r=self._state(c,t["resource"])
                if n is None or n>=t["expires_ms"] or r is None or r[0]!=t["expected_version"] or r[0]>=MAX:return deny()
                v=r[0]+1
                if c.execute("UPDATE docs SET version=?,value=?,signature=? WHERE resource=? AND version=?",(v,value,self._doc_seal(t["resource"],v,value),t["resource"],r[0])).rowcount!=1:raise RuntimeError("CAS")
                return self._write_terminal(c,t,"committed")
        except Exception:return unknown()
    def cancel(self,t,req):
        if not self._valid(t) or not verify_cancel(self.canceller,t,req):return deny()
        try:
            with self.tx() as c:
                if self.meta(c) is None:return deny()
                prior=self._terminal(c,t)
                if prior is not None:return prior
                return self._write_terminal(c,t,"cancelled")
        except Exception:return unknown()
    def lookup(self,t):
        if not self._valid(t):return deny()
        try:
            with self.tx() as c:
                return self._terminal(c,t) or unknown() if self.meta(c) is not None else unknown()
        except Exception:return unknown()
    def drop(self,status):
        with self.lock:
            if status!=self.drop_next:return False
            self.drop_next=None;return True
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,code,obj):
        raw=enc(obj);self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        if self.path not in ("/v1/replace","/v1/cancel","/v1/receipt"):self.reply(404,deny());return
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            v=parse(self.rfile.read(int(n[0])));p=self.server.provider
            if self.path=="/v1/receipt":x=p.lookup(v)
            elif self.path=="/v1/replace" and type(v) is dict and set(v)=={"ticket","value"}:x=p.apply(v["ticket"],v["value"])
            elif self.path=="/v1/cancel" and type(v) is dict and set(v)=={"ticket","request"}:x=p.cancel(v["ticket"],v["request"])
            else:raise ValueError("shape")
            if self.path!="/v1/receipt" and p.drop(x["status"]):self.close_connection=True;return
            self.reply(200 if x["status"] in ("committed","historical","cancelled") else 503 if x["status"]=="unknown" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,deny())
def start(p):
    if type(p) is not Provider:raise ValueError("fictional provider only")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p
    t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
def stop(s,t):s.shutdown();t.join(3);s.server_close()
def rpc(port,path,o):
    if type(port) is not int or not 1<=port<=65535 or path not in ("/v1/replace","/v1/cancel","/v1/receipt"):return unknown()
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        c.request("POST",path,enc(o),{"Content-Type":"application/json"});r=c.getresponse();x=parse(r.read(65536))
        return x if type(x) is dict and x.get("status") in ("committed","historical","cancelled","deny","unknown") else unknown()
    except (OSError,ValueError,TypeError,OverflowError,RecursionError,http.client.HTTPException):return unknown()
    finally:c.close()
def submit(port,t,value):return rpc(port,"/v1/replace",{"ticket":t,"value":value})
def cancel_http(port,t,req):return rpc(port,"/v1/cancel",{"ticket":t,"request":req})
def lookup(port,t):return rpc(port,"/v1/receipt",t)
