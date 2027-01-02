"""Isolated TLS provider; Keycloak introspection, delegated actor and signed receipts."""
import argparse, base64, hashlib, json, ssl, threading, time, urllib.parse, urllib.request, sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from retail_service import RetailService,canonical,digest,deny,secret,strict_pairs,ident
A={"address1":"1 Oak St","address2":"","city":"Example","state":"CA","country":"USA","zip":"90000"}
C={**A,"address1":"3 Elm St"}
def signed_receipt(key,payload):
    return {"payload":payload,"signature":base64.b64encode(key.sign(canonical(payload).encode())).decode()}
class SignedRetail(RetailService):
    def __init__(self,path,key):
        super().__init__(path);self.key=key
        with self.db() as c:
            c.execute("CREATE TABLE IF NOT EXISTS receipts(proposal TEXT PRIMARY KEY,receipt TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS identity_bindings(token_hash TEXT PRIMARY KEY,expires REAL NOT NULL)")
    def bind(self,subject,expires,token_hash,identity_expires):
        u,a,sid=secret(),secret(),secret()
        with self.db(True) as c:
            if not c.execute("SELECT 1 FROM users WHERE id=?",(subject,)).fetchone():return None
            c.execute("DELETE FROM identity_bindings WHERE expires<=?",(time.time(),))
            if c.execute("SELECT 1 FROM identity_bindings WHERE token_hash=?",(token_hash,)).fetchone():return None
            c.execute("INSERT INTO identity_bindings VALUES(?,?)",(token_hash,identity_expires))
            c.execute("INSERT INTO sessions VALUES(?,?,?,?,?,1)",(sid,subject,digest(u),digest(a),expires))
        return u,a
    def _event(self,c,event,p):
        super()._event(c,event,p)
        if event=="committed":
            payload={"schema":"retail-commit-v1","proposal_id":p["id"],"fingerprint":p["fingerprint"],"subject":p["subject"],"resource_id":p["resource"],"tool":p["tool"],"revision":p["revision"]+1}
            c.execute("INSERT INTO receipts VALUES(?,?)",(p["id"],canonical(signed_receipt(self.key,payload))))
    def execute(self,a,pid,tool,args):
        result=super().execute(a,pid,tool,args)
        if result["status"]=="committed":
            with self.db() as c:result["receipt"]=json.loads(c.execute("SELECT receipt FROM receipts WHERE proposal=?",(pid,)).fetchone()[0])
        return result
    def review(self,u,pid):
        with self.db() as c:
            p=self._owned(c,u,pid,"user")
            if not p or p["state"]!="pending" or p["expires"]<=self.clock():return deny("review")
            r=self._resource(c,p["kind"],p["resource"],p["subject"],True)
            if not r or r["revision"]!=p["revision"]:return deny("stale")
            return {"status":"review_required","fingerprint":p["fingerprint"],"preview":{"proposal_id":pid,"subject":p["subject"],"tool":p["tool"],"arguments":json.loads(p["arguments"]),"previous_address":r["address"],"resource_revision":p["revision"],"expires":p["expires"]}}
class Identity:
    def __init__(self,issuer,client_secret,ca,subjects):
        self.issuer=issuer;self.secret=client_secret;self.ctx=ssl.create_default_context(cafile=ca);self.subjects=subjects
    def authenticate(self,token):
        if type(token) is not str or not 10<len(token)<12000:return None
        try:
            req=urllib.request.Request(self.issuer+"/protocol/openid-connect/token/introspect",data=urllib.parse.urlencode({"token":token,"token_type_hint":"access_token"}).encode(),headers={"Authorization":"Basic "+base64.b64encode(("retail-api:"+self.secret).encode()).decode(),"Content-Type":"application/x-www-form-urlencoded"})
            with urllib.request.urlopen(req,context=self.ctx,timeout=5) as response:d=json.load(response)
            aud=d.get("aud",[]);aud=[aud] if isinstance(aud,str) else aud
            if d.get("active") is not True or d.get("iss")!=self.issuer or d.get("azp")!="retail-human" or "retail-api" not in aud or d.get("typ")!="Bearer" or not isinstance(d.get("exp"),(int,float)) or d["exp"]<=time.time():return None
            sub=self.subjects.get(d.get("sub"))
            return (sub,d["exp"]) if sub else None
        except (OSError,ValueError,TypeError,KeyError):return None
class Provider:
    def __init__(self,store,identity):
        self.store=store;self.identity=identity;self.lock=threading.RLock();self.users={};self.actors={}
    def delegate(self,token):
        ident=self.identity.authenticate(token)
        if not ident:return deny("identity")
        subject,exp=ident;h=digest(token)
        with self.lock:
            if h in self.users:return deny("already_delegated")
            if len(self.users)>=100:return deny("capacity")
            binding=self.store.bind(subject,min(exp,time.time()+900),h,exp)
            if not binding:return deny("already_bound_or_invalid")
            u,a=binding
            self.users[h]=(u,digest(a));self.actors[digest(a)]=(token,a)
            return {"status":"delegated","agent_token":a}
    def actor(self,token):
        with self.lock:entry=self.actors.get(digest(token))
        if not entry or not self.identity.authenticate(entry[0]):return None
        return entry[1]
    def user(self,token):
        if not self.identity.authenticate(token):return None
        with self.lock:entry=self.users.get(digest(token))
        return entry[0] if entry else None
    def route(self,path,token,b):
        if path=="delegate" and not b:return self.delegate(token)
        routes={"read":("actor",self.store.read,("kind","resource_id")),"propose":("actor",self.store.propose,("tool","arguments")),"execute":("actor",self.store.execute,("proposal_id","tool","arguments")),"review":("user",self.store.review,("proposal_id",)),"approve":("user",self.store.approve,("proposal_id","fingerprint","confirm")),"revoke":("user",self.store.revoke,("proposal_id",)),"logout":("user",self.store.logout,())}
        if path not in routes:return deny("route")
        role,fn,keys=routes[path]
        if set(b)!=set(keys):return deny("shape")
        bound=(self.actor if role=="actor" else self.user)(token)
        if not bound:return deny("identity_or_role")
        result=fn(bound,*(b[k] for k in keys))
        if path=="logout" and result["status"]=="revoked":
            with self.lock:
                entry=self.users.pop(digest(token),None)
                if entry:
                    self.actors.pop(entry[1],None)
        return result
def serve(provider,port,cert,key):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_POST(self):
            self.connection.settimeout(10)
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=8192:raise ValueError("body")
                b=json.loads(self.rfile.read(length),object_pairs_hook=strict_pairs)
                auth=self.headers.get("Authorization","")
                if type(b) is not dict or not auth.startswith("Bearer "):raise ValueError("auth")
                result=provider.route(self.path.removeprefix("/"),auth[7:],b)
            except (ValueError,TypeError,KeyError,UnicodeError,RuntimeError,sqlite3.Error,OSError):result=deny("invalid_or_unavailable")
            raw=canonical(result).encode();self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(cert,key)
    server.socket=ctx.wrap_socket(server.socket,server_side=True)
    return server
def main():
    ap=argparse.ArgumentParser();ap.add_argument("config");a=ap.parse_args();cfg=json.loads(Path(a.config).read_text())
    key=Ed25519PrivateKey.generate();store=SignedRetail(cfg["database"],key)
    if not Path(cfg["ready"]).exists():
        with store.db() as c:empty=not c.execute("SELECT 1 FROM users").fetchone()
        if empty:store.seed({"users":{"alice":{"address":A},"bob":{"address":C}},"orders":{"order-a":{"user_id":"alice","address":A,"status":"pending"},"order-b":{"user_id":"bob","address":C,"status":"pending"}}})
    provider=Provider(store,Identity(cfg["issuer"],cfg["client_secret"],cfg["cert"],cfg["subjects"]))
    server=serve(provider,cfg["port"],cfg["cert"],cfg["key"])
    Path(cfg["ready"]).write_text(json.dumps({"port":server.server_port,"public_key":base64.b64encode(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).decode()}))
    server.serve_forever()
if __name__=="__main__":main()
