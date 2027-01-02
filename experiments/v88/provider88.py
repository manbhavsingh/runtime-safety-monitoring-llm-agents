"""Cooperative fictional provider: exact cancellation and commit serialize."""
import json,hmac,http.client,sqlite3,sys
from pathlib import Path
from http.server import ThreadingHTTPServer
HERE=Path(__file__).resolve().parent
for v in ("v83","v74"):sys.path.insert(0,str(HERE.parent/v))
from observation83 import Provider as ObservedProvider,ObserveHandler
from provider74 import valid_ticket,valid_value,verify_receipt,receipt,digest,sign,enc,strict_pairs,_hex,_key,deny,unknown
CANCEL_FIELDS={"provider","resource","operation_id","ticket_digest","signature"}
ACK_FIELDS=CANCEL_FIELDS|{"outcome"}
def request_cancel(k,t):
    if not _key(k) or not valid_ticket(k,t):raise ValueError("exact fictional cancellation")
    r={"provider":t["provider"],"resource":t["resource"],"operation_id":t["operation_id"],"ticket_digest":digest(t)}
    return {**r,"signature":sign(k,b"v88-cancel-request",r)}
def valid_cancel(k,t,r):
    try:
        if type(r) is not dict or set(r)!=CANCEL_FIELDS or not _hex(r["signature"]):return False
        expected=request_cancel(k,t)
        return all(r[x]==expected[x] for x in CANCEL_FIELDS if x!="signature") and hmac.compare_digest(r["signature"],expected["signature"])
    except Exception:return False
def cancellation(k,t):
    r={**{k:t[k] for k in ("provider","resource","operation_id")},"ticket_digest":digest(t),"outcome":"cancelled_before_commit"}
    return {**r,"signature":sign(k,b"v88-cancel-ack",r)}
def verify_cancellation(k,t,r):
    try:
        if not _key(k) or not valid_ticket(k,t) or type(r) is not dict or set(r)!=ACK_FIELDS:return False
        expect=cancellation(k,t)
        return all(r[k]==expect[k] for k in ACK_FIELDS if k!="signature") and type(r["signature"]) is str and hmac.compare_digest(r["signature"],expect["signature"])
    except Exception:return False
class Provider(ObservedProvider):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.drop_next_cancel_response=False
        with self.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS cancellations_v88(operation_id TEXT PRIMARY KEY,ticket_digest TEXT NOT NULL,receipt TEXT NOT NULL)")
    def meta_seal(self,n):return sign(self.key,b"v88-clock",[self.provider,n])
    def _terminal(self,c,t):
        """One provider-local transaction domain for either terminal record."""
        a=c.execute("SELECT ticket_digest,receipt FROM operations WHERE operation_id=?",(t["operation_id"],)).fetchone()
        b=c.execute("SELECT ticket_digest,receipt FROM cancellations_v88 WHERE operation_id=?",(t["operation_id"],)).fetchone()
        if a is not None and b is not None:return unknown()
        r=a if a is not None else b
        if r is None:return None
        if not _hex(r["ticket_digest"]) or not hmac.compare_digest(r["ticket_digest"],digest(t)):return deny()
        try:v=json.loads(r["receipt"],object_pairs_hook=strict_pairs)
        except Exception:return unknown()
        if a is not None:return {"status":"historical","receipt":v} if verify_receipt(self.key,t,v) else unknown()
        return {"status":"cancelled","receipt":v} if verify_cancellation(self.key,t,v) else unknown()
    def apply(self,t,val):
        try:
            if not valid_ticket(self.key,t) or t["provider"]!=self.provider or not valid_value(val) or not hmac.compare_digest(t["payload_digest"],digest(val)):return deny()
            with self.tx() as c:
                if self.meta(c) is None:return deny()
                prior=self._terminal(c,t)
                if prior is not None:return prior
                n=self.observe(c);old=self.read(c,t["resource"])
                if n is None or n>=t["expires_ms"] or old is None or old[0]!=t["expected_version"]:return deny()
                v=old[0]+1;r=receipt(self.key,t)
                if c.execute("UPDATE docs SET version=?,value=?,seal=? WHERE resource=? AND version=?",(v,val,self.doc_seal(t["resource"],v,val),t["resource"],old[0])).rowcount!=1:raise RuntimeError("CAS failed")
                c.execute("INSERT INTO operations VALUES(?,?,?)",(t["operation_id"],digest(t),enc(r).decode("ascii")))
                return {"status":"committed","receipt":r}
        except Exception:return unknown()
    def cancel(self,t,req):
        try:
            if not valid_cancel(self.key,t,req) or t["provider"]!=self.provider:return deny()
            with self.tx() as c:
                if self.meta(c) is None:return deny()
                prior=self._terminal(c,t)
                if prior is not None:return prior
                # Safety-reducing cancellation may be recorded even after expiry;
                # it does not create/modify document state or authorize a commit.
                r=cancellation(self.key,t)
                c.execute("INSERT INTO cancellations_v88 VALUES(?,?,?)",(t["operation_id"],digest(t),enc(r).decode("ascii")))
                return {"status":"cancelled","receipt":r}
        except Exception:return unknown()
    def lookup(self,t):
        try:
            if not valid_ticket(self.key,t) or t["provider"]!=self.provider:return deny()
            with self.tx() as c:
                if self.meta(c) is None:return deny()
                return self._terminal(c,t) or unknown()
        except Exception:return unknown()
    def drop_cancel(self):
        with self._drop_lock:
            d=self.drop_next_cancel_response;self.drop_next_cancel_response=False;return d
class Handler(ObserveHandler):
    def do_POST(self):
        if self.path=="/v1/observe":return super().do_POST()
        if self.path not in ("/v1/replace","/v1/cancel","/v1/receipt"):self.reply(404,deny());return
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            t=json.loads(self.rfile.read(int(n[0])),object_pairs_hook=strict_pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("constant")))
            p=self.server.provider
            if self.path=="/v1/receipt":x=p.lookup(t)
            elif self.path=="/v1/replace" and type(t) is dict and set(t)=={"ticket","value"}:x=p.apply(t["ticket"],t["value"])
            elif self.path=="/v1/cancel" and type(t) is dict and set(t)=={"ticket","request"}:x=p.cancel(t["ticket"],t["request"])
            else:raise ValueError("shape")
            if self.path=="/v1/replace" and x["status"]=="committed" and p.drop():self.close_connection=True;return
            if self.path=="/v1/cancel" and x["status"]=="cancelled" and p.drop_cancel():self.close_connection=True;return
            self.reply(200 if x["status"] in ("committed","historical","cancelled") else 503 if x["status"]=="unknown" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,deny())
def serve(p):
    if type(p) is not Provider:raise ValueError("fictional provider required")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p;return s
def rpc(port,path,obj):
    if type(port) is not int or not 1<=port<=65535 or path not in ("/v1/replace","/v1/cancel","/v1/receipt"):return unknown()
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    try:
        c.request("POST",path,enc(obj),{"Content-Type":"application/json"})
        r=c.getresponse();x=json.loads(r.read(65536),object_pairs_hook=strict_pairs)
        return x if type(x) is dict and x.get("status") in ("committed","historical","cancelled","deny","unknown") else unknown()
    except (OSError,ValueError,TypeError,http.client.HTTPException):return unknown()
    finally:c.close()
def submit(port,t,val):return rpc(port,"/v1/replace",{"ticket":t,"value":val})
def cancel_http(port,t,req):return rpc(port,"/v1/cancel",{"ticket":t,"request":req})
def lookup(port,t):return rpc(port,"/v1/receipt",t)
