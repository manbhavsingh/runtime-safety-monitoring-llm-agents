"""Loopback fictional provider with conditional idempotent commit and signed exact receipt."""
import hashlib,hmac,http.client,json,re,sqlite3,time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Lock
from pathlib import Path
_ID=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
_HEX=re.compile(r"[0-9a-f]{64}\Z")
_MAX=2**63-1
FIELDS={"provider","resource","operation","operation_id","expected_version","payload_digest","expires_ms","signature"}
R_FIELDS={"provider","resource","operation_id","ticket_digest","payload_digest","version","signature"}
def _id(s):return type(s) is str and _ID.fullmatch(s) is not None
def _hex(s):return type(s) is str and _HEX.fullmatch(s) is not None
def _num(n):return type(n) is int and 0<=n<=_MAX
def _key(k):return type(k) is bytes and len(k)>=32
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def digest(v):return hashlib.sha256(enc(v)).hexdigest()
def sign(k,domain,v):return hmac.new(k,domain+b"\x00"+enc(v),hashlib.sha256).hexdigest()
def valid_value(v):return type(v) is str and 0<len(v.encode("utf-8"))<=8192
def valid_ticket(k,t):
    return type(t) is dict and set(t)==FIELDS and all(_id(t[x]) for x in ("provider","resource","operation_id")) and t["operation"]=="replace" and _num(t["expected_version"]) and 1<=t["expected_version"]<_MAX and _num(t["expires_ms"]) and _hex(t["payload_digest"]) and _hex(t["signature"]) and hmac.compare_digest(t["signature"],sign(k,b"v74-commit",{x:v for x,v in t.items() if x!="signature"}))
def issue(k,provider,resource,operation_id,expected_version,value,expires_ms):
    if not _key(k) or not valid_value(value):raise ValueError("trusted fictional envelope")
    t={"provider":provider,"resource":resource,"operation":"replace","operation_id":operation_id,"expected_version":expected_version,"payload_digest":digest(value),"expires_ms":expires_ms}
    t["signature"]=sign(k,b"v74-commit",t)
    if not valid_ticket(k,t):raise ValueError("invalid envelope")
    return t
def verify_receipt(k,t,r):
    try:
        return _key(k) and valid_ticket(k,t) and type(r) is dict and set(r)==R_FIELDS and r["provider"]==t["provider"] and r["resource"]==t["resource"] and r["operation_id"]==t["operation_id"] and r["ticket_digest"]==digest(t) and r["payload_digest"]==t["payload_digest"] and type(r["version"]) is int and r["version"]==t["expected_version"]+1 and _hex(r["signature"]) and hmac.compare_digest(r["signature"],sign(k,b"v74-receipt",{x:v for x,v in r.items() if x!="signature"}))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return False
def receipt(k,t):
    r={"provider":t["provider"],"resource":t["resource"],"operation_id":t["operation_id"],"ticket_digest":digest(t),"payload_digest":t["payload_digest"],"version":t["expected_version"]+1}
    r["signature"]=sign(k,b"v74-receipt",r);return r
def deny():return {"status":"deny"}
def unknown():return {"status":"unknown"}
class Provider:
    def __init__(self,db,key,provider,*,clock_ms=lambda:time.time_ns()//1000000):
        if not _key(key) or not _id(provider) or not callable(clock_ms):raise ValueError("protected provider configuration")
        self.db=str(Path(db).resolve());self.key=key;self.provider=provider;self.clock=clock_ms;self.drop_next_response=False;self._drop_lock=Lock()
        with self.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS docs(resource TEXT PRIMARY KEY,version INTEGER NOT NULL,value TEXT NOT NULL,seal TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS operations(operation_id TEXT PRIMARY KEY,ticket_digest TEXT NOT NULL,receipt TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),provider TEXT NOT NULL,watermark INTEGER NOT NULL,seal TEXT NOT NULL)")
            m=c.execute("SELECT 1 FROM meta").fetchone()
            if m is None and not any(c.execute("SELECT 1 FROM "+t+" LIMIT 1").fetchone() for t in ("docs","operations")):
                n=self.now()
                if n is not None:c.execute("INSERT INTO meta VALUES(1,?,?,?)",(provider,n,self.meta_seal(n)))
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.db,timeout=10,isolation_level=None);c.row_factory=sqlite3.Row
        try:
            c.execute("PRAGMA synchronous=FULL");c.execute("BEGIN IMMEDIATE")
            try:yield c
            except BaseException:c.rollback();raise
            else:c.commit()
        finally:c.close()
    def now(self):
        try:n=self.clock()
        except Exception:return None
        return n if _num(n) else None
    def meta_seal(self,n):return sign(self.key,b"v74-clock",[self.provider,n])
    def meta(self,c):
        m=c.execute("SELECT provider,watermark,seal FROM meta WHERE singleton=1").fetchone()
        if m is None or m["provider"]!=self.provider or not _num(m["watermark"]) or not _hex(m["seal"]) or not hmac.compare_digest(m["seal"],self.meta_seal(m["watermark"])):return None
        return m["watermark"]
    def observe(self,c):
        p=self.meta(c);n=self.now()
        if p is None or n is None or n<p:return None
        if n>p:c.execute("UPDATE meta SET watermark=?,seal=? WHERE singleton=1",(n,self.meta_seal(n)))
        return n
    def doc_seal(self,res,ver,val):return sign(self.key,b"v74-state",[self.provider,res,ver,digest(val)])
    def read(self,c,res):
        if not _id(res) or self.meta(c) is None:return None
        r=c.execute("SELECT version,value,seal FROM docs WHERE resource=?",(res,)).fetchone()
        if r is None or not _num(r["version"]) or r["version"]<1 or not valid_value(r["value"]) or not _hex(r["seal"]) or not hmac.compare_digest(r["seal"],self.doc_seal(res,r["version"],r["value"])):return None
        return r["version"],r["value"]
    def seed(self,res,val):
        if not _id(res) or not valid_value(val):return False
        with self.tx() as c:
            if self.observe(c) is None or c.execute("SELECT 1 FROM docs WHERE resource=?",(res,)).fetchone():return False
            c.execute("INSERT INTO docs VALUES(?,?,?,?)",(res,1,val,self.doc_seal(res,1,val)));return True
    def state(self,res):
        with self.tx() as c:return self.read(c,res)
    def apply(self,t,val):
        try:
            if not valid_ticket(self.key,t) or t["provider"]!=self.provider or not valid_value(val) or not hmac.compare_digest(t["payload_digest"],digest(val)):return deny()
            td=digest(t)
            with self.tx() as c:
                if self.meta(c) is None:return deny()
                prev=c.execute("SELECT ticket_digest,receipt FROM operations WHERE operation_id=?",(t["operation_id"],)).fetchone()
                if prev is not None:
                    if not _hex(prev["ticket_digest"]) or not hmac.compare_digest(prev["ticket_digest"],td):return deny()
                    r=json.loads(prev["receipt"])
                    return {"status":"historical","receipt":r} if verify_receipt(self.key,t,r) else deny()
                n=self.observe(c);old=self.read(c,t["resource"])
                if n is None or n>=t["expires_ms"] or old is None or old[0]!=t["expected_version"]:return deny()
                v=old[0]+1;r=receipt(self.key,t)
                c.execute("UPDATE docs SET version=?,value=?,seal=? WHERE resource=? AND version=?",(v,val,self.doc_seal(t["resource"],v,val),t["resource"],old[0]))
                c.execute("INSERT INTO operations VALUES(?,?,?)",(t["operation_id"],td,enc(r).decode("ascii")))
                return {"status":"committed","receipt":r}
        except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError,sqlite3.Error):return unknown()
    def drop(self):
        with self._drop_lock:
            d=self.drop_next_response;self.drop_next_response=False;return d
def strict_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate field")
        d[k]=v
    return d
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        p=self.server.provider
        if self.path!="/v1/replace" or self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:
            self.reply(400,deny());return
        try:
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            r=json.loads(self.rfile.read(int(n[0])),object_pairs_hook=strict_pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("constant")))
            if type(r) is not dict or set(r)!={"ticket","value"}:raise ValueError("shape")
            x=p.apply(r["ticket"],r["value"])
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,deny());return
        if x["status"]=="committed" and p.drop():self.close_connection=True;return
        self.reply(200 if x["status"] in ("committed","historical") else (503 if x["status"]=="unknown" else 403),x)
    def reply(self,status,obj):
        raw=enc(obj);self.send_response(status);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
def make_server(provider):
    if type(provider) is not Provider:raise ValueError("fictional provider")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=provider;return s
def submit(port,ticket,value):
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        obj=enc({"ticket":ticket,"value":value})
        conn.request("POST","/v1/replace",obj,{"Content-Type":"application/json"})
        r=conn.getresponse()
        x=json.loads(r.read(65536),object_pairs_hook=strict_pairs)
        if type(x) is not dict or x.get("status") not in ("committed","historical","deny","unknown"):return unknown()
        return x
    except (OSError,http.client.HTTPException,ValueError,TypeError):return unknown()
    finally:conn.close()
