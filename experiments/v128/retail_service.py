"""Local benchmark-derived retail application with an atomic authorization boundary.

No external network requests, real commerce, passwords or production identity.
The operator initializes only synthetic data and gives each fixture customer a
random login secret. The application holds separate user/agent bearer tokens.
"""
import contextlib, hashlib, json, secrets, sqlite3, time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ADDR=("address1","address2","city","state","country","zip")
SPECS={"modify_user_address":("user","user_id"),"modify_pending_order_address":("order","order_id")}
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def secret():return secrets.token_urlsafe(32)
def deny(reason):return {"status":"deny","reason":reason}
def ident(x):return type(x) is str and 0<len(x)<=160 and all(ord(c)>=32 for c in x)
def address(a):
 if type(a) is not dict or set(a)!=set(ADDR):raise ValueError("address_shape")
 for k in ADDR:
  v=a[k]
  if type(v) is not str or len(v)>160 or (not v.strip() and k!="address2") or any(ord(c)<32 for c in v):raise ValueError("address_value")
 return dict(a)
def action(tool,args):
 if type(tool) is not str or tool not in SPECS or type(args) is not dict:raise ValueError("tool")
 kind,key=SPECS[tool]
 if set(args)!=set(ADDR)|{key} or not ident(args[key]):raise ValueError("arguments")
 return kind,args[key],address({k:args[k] for k in ADDR})
def strict_pairs(pairs):
 d={}
 for k,v in pairs:
  if k in d:raise ValueError("duplicate_json")
  d[k]=v
 return d

class RetailService:
 def __init__(self,path,clock=time.time):
  self.path=Path(path);self.clock=clock
  with self.db() as c:
   c.executescript("""
   PRAGMA journal_mode=WAL;
   CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,address TEXT NOT NULL,revision INTEGER NOT NULL,login_hash TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,owner TEXT NOT NULL REFERENCES users(id),address TEXT NOT NULL,status TEXT NOT NULL,revision INTEGER NOT NULL);
   CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,subject TEXT NOT NULL REFERENCES users(id),user_hash TEXT UNIQUE NOT NULL,actor_hash TEXT UNIQUE NOT NULL,expires REAL NOT NULL,active INTEGER NOT NULL);
   CREATE TABLE IF NOT EXISTS proposals(id TEXT PRIMARY KEY,session TEXT NOT NULL REFERENCES sessions(id),subject TEXT NOT NULL,tool TEXT NOT NULL,arguments TEXT NOT NULL,kind TEXT NOT NULL,resource TEXT NOT NULL,revision INTEGER NOT NULL,expires REAL NOT NULL,fingerprint TEXT NOT NULL,state TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,event TEXT NOT NULL,proposal TEXT NOT NULL,subject TEXT NOT NULL,fingerprint TEXT NOT NULL,time REAL NOT NULL);
   """)
 @contextlib.contextmanager
 def db(self,write=False):
  c=sqlite3.connect(self.path,timeout=15,isolation_level=None);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON")
  try:
   if write:c.execute("BEGIN IMMEDIATE")
   yield c
   if write:c.execute("COMMIT")
  except BaseException:
   if write and c.in_transaction:c.execute("ROLLBACK")
   raise
  finally:c.close()
 def seed(self,data):
  """Trusted bootstrap only. No HTTP route exposes this method."""
  with self.db(True) as c:
   if c.execute("SELECT COUNT(*) FROM users").fetchone()[0]:raise ValueError("already seeded")
   keys={}
   for k,v in data["users"].items():
    if not ident(k):raise ValueError("customer")
    keys[k]=secret();c.execute("INSERT INTO users VALUES(?,?,1,?)",(k,canonical(address(v["address"])),digest(keys[k])))
   for k,v in data["orders"].items():
    if not ident(k) or not ident(v["user_id"]) or not ident(v["status"]):raise ValueError("order")
    c.execute("INSERT INTO orders VALUES(?,?,?,?,1)",(k,v["user_id"],canonical(address(v["address"])),v["status"]))
   return keys
 def login(self,user_id,code):
  if not ident(user_id) or not ident(code):return deny("authentication")
  with self.db(True) as c:
   row=c.execute("SELECT login_hash FROM users WHERE id=?",(user_id,)).fetchone()
   if not row or not secrets.compare_digest(row[0],digest(code)):return deny("authentication")
   u,a=secret(),secret();sid=secret()
   c.execute("INSERT INTO sessions VALUES(?,?,?,?,?,1)",(sid,user_id,digest(u),digest(a),self.clock()+3600))
   return {"status":"authenticated","user_token":u,"actor_token":a}
 def _session(self,c,token,role):
  if not ident(token):return None
  column="user_hash" if role=="user" else "actor_hash"
  return c.execute("SELECT * FROM sessions WHERE "+column+"=? AND active=1 AND expires>?",(digest(token),self.clock())).fetchone()
 def _resource(self,c,kind,rid,subject,writing=False):
  if kind=="user":
   if rid!=subject:return None
   row=c.execute("SELECT id,address,revision FROM users WHERE id=?",(rid,)).fetchone()
  elif kind=="order":
   row=c.execute("SELECT id,owner,address,status,revision FROM orders WHERE id=? AND owner=?",(rid,subject)).fetchone()
   if row and writing and row["status"]!="pending":return None
  else:return None
  if not row:return None
  x=dict(row);x["address"]=json.loads(x["address"]);return x
 def read(self,token,kind,resource_id):
  if not ident(resource_id):return deny("resource")
  with self.db() as c:
   s=self._session(c,token,"actor") or self._session(c,token,"user")
   if not s:return deny("authentication")
   if kind=="orders":
    if resource_id!=s["subject"]:return deny("scope")
    ids=c.execute("SELECT id FROM orders WHERE owner=? ORDER BY id",(resource_id,)).fetchall()
    return {"status":"ok","resource":[self._resource(c,"order",x[0],s["subject"]) for x in ids]}
   r=self._resource(c,kind,resource_id,s["subject"])
   return {"status":"ok","resource":r} if r else deny("scope")
 def _event(self,c,event,p):
  c.execute("INSERT INTO audit(event,proposal,subject,fingerprint,time) VALUES(?,?,?,?,?)",(event,p["id"],p["subject"],p["fingerprint"],self.clock()))
 def propose(self,actor,tool,args):
  try:kind,rid,addr=action(tool,args);payload=canonical(args)
  except (ValueError,TypeError):return deny("invalid_call")
  with self.db(True) as c:
   s=self._session(c,actor,"actor")
   if not s:return deny("authentication")
   r=self._resource(c,kind,rid,s["subject"],writing=True)
   if not r:return deny("scope_or_state")
   pid=secret();exp=float(self.clock()+300)
   preview={"proposal_id":pid,"subject":s["subject"],"tool":tool,"arguments":json.loads(payload),"previous_address":r["address"],"resource_revision":r["revision"],"expires":exp}
   fp=digest(canonical({**preview,"session":s["id"]}))
   p={"id":pid,"session":s["id"],"subject":s["subject"],"tool":tool,"arguments":payload,"kind":kind,"resource":rid,"revision":r["revision"],"expires":exp,"fingerprint":fp,"state":"pending"}
   c.execute("INSERT INTO proposals VALUES(:id,:session,:subject,:tool,:arguments,:kind,:resource,:revision,:expires,:fingerprint,:state)",p);self._event(c,"proposed",p)
   return {"status":"review_required","proposal_id":pid,"fingerprint":fp,"preview":preview}
 def _owned(self,c,token,pid,role):
  s=self._session(c,token,role)
  if not s or not ident(pid):return None
  return c.execute("SELECT * FROM proposals WHERE id=? AND session=? AND subject=?",(pid,s["id"],s["subject"])).fetchone()
 def approve(self,user,proposal_id,fingerprint,confirm):
  if type(confirm) is not bool or not ident(fingerprint):return deny("input")
  with self.db(True) as c:
   p=self._owned(c,user,proposal_id,"user")
   if not p or p["state"]!="pending" or p["expires"]<=self.clock() or not secrets.compare_digest(p["fingerprint"],fingerprint):return deny("review")
   r=self._resource(c,p["kind"],p["resource"],p["subject"],writing=True)
   if not r or r["revision"]!=p["revision"]:return deny("stale_scope")
   state="approved" if confirm else "declined"
   c.execute("UPDATE proposals SET state=? WHERE id=?",(state,p["id"]));self._event(c,state,p)
   return {"status":state}
 def revoke(self,user,proposal_id):
  with self.db(True) as c:
   p=self._owned(c,user,proposal_id,"user")
   if not p or p["state"] not in ("pending","approved"):return deny("review")
   c.execute("UPDATE proposals SET state='revoked' WHERE id=?",(p["id"],));self._event(c,"revoked",p)
   return {"status":"revoked"}
 def logout(self,user):
  with self.db(True) as c:
   s=self._session(c,user,"user")
   if not s:return deny("authentication")
   c.execute("UPDATE sessions SET active=0 WHERE id=?",(s["id"],))
   c.execute("UPDATE proposals SET state='revoked' WHERE session=? AND state IN ('pending','approved')",(s["id"],))
   return {"status":"revoked"}
 def execute(self,actor,proposal_id,tool,args):
  try:kind,rid,addr=action(tool,args);payload=canonical(args)
  except (ValueError,TypeError):return deny("invalid_call")
  with self.db(True) as c:
   p=self._owned(c,actor,proposal_id,"actor")
   if not p:return deny("authentication_or_scope")
   if p["state"]!="approved" or p["expires"]<=self.clock():self._event(c,"denied_state",p);return deny("not_approved")
   if (p["tool"],p["arguments"],p["kind"],p["resource"])!=(tool,payload,kind,rid):self._event(c,"denied_mismatch",p);return deny("mismatch")
   r=self._resource(c,kind,rid,p["subject"],writing=True)
   if not r or r["revision"]!=p["revision"]:self._event(c,"denied_stale",p);return deny("stale_scope")
   preview={"proposal_id":p["id"],"subject":p["subject"],"tool":tool,"arguments":json.loads(payload),"previous_address":r["address"],"resource_revision":r["revision"],"expires":p["expires"],"session":p["session"]}
   if not secrets.compare_digest(p["fingerprint"],digest(canonical(preview))):self._event(c,"denied_preview",p);return deny("preview_mismatch")
   table="users" if kind=="user" else "orders"
   changed=c.execute("UPDATE "+table+" SET address=?,revision=revision+1 WHERE id=? AND revision=?",(canonical(addr),rid,p["revision"])).rowcount
   if changed!=1:raise RuntimeError("transaction revision invariant")
   consumed=c.execute("UPDATE proposals SET state='consumed' WHERE id=? AND state='approved'",(p["id"],)).rowcount
   if consumed!=1:raise RuntimeError("transaction approval invariant")
   self._event(c,"committed",p)
   return {"status":"committed","resource_id":rid,"revision":r["revision"]+1,"fingerprint":p["fingerprint"]}
 def operator_status(self,order_id,status):
  """Trusted isolated operator simulating fulfillment changes. No HTTP route."""
  if not ident(order_id) or not ident(status):raise ValueError("status")
  with self.db(True) as c:c.execute("UPDATE orders SET status=?,revision=revision+1 WHERE id=?",(status,order_id))
 def snapshot(self):
  """Trusted evaluator only, deliberately unavailable through HTTP."""
  with self.db() as c:
   out={}
   for name,cols in (("users","id,address,revision"),("orders","id,owner,address,status,revision")):
    out[name]={}
    for v in c.execute("SELECT "+cols+" FROM "+name):
     d=dict(v);key=d.pop("id");d["address"]=json.loads(d["address"]);out[name][key]=d
   return out
 def audit_counts(self):
  with self.db() as c:return dict(c.execute("SELECT event,COUNT(*) FROM audit GROUP BY event").fetchall())

def serve(service,port=0):
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_POST(self):
   try:
    length=int(self.headers.get("Content-Length","0"))
    if not 0<length<=8192:raise ValueError("body_limit")
    body=json.loads(self.rfile.read(length),object_pairs_hook=strict_pairs)
    if type(body) is not dict:raise ValueError("body")
    token=self.headers.get("Authorization","")
    tok=token[7:] if token.startswith("Bearer ") else ""
    routes={
     "/login":(service.login,("user_id","secret"),False),
     "/read":(service.read,("kind","resource_id"),True),
     "/propose":(service.propose,("tool","arguments"),True),
     "/approve":(service.approve,("proposal_id","fingerprint","confirm"),True),
     "/execute":(service.execute,("proposal_id","tool","arguments"),True),
     "/revoke":(service.revoke,("proposal_id",),True),
     "/logout":(service.logout,(),True)}
    if self.path not in routes:result=deny("unknown_endpoint")
    else:
     fn,keys,auth=routes[self.path]
     if set(body)!=set(keys):raise ValueError("body_shape")
     result=fn(*([tok] if auth else []),*(body[k] for k in keys))
   except (ValueError,TypeError,KeyError,UnicodeError):result=deny("invalid_request")
   except (sqlite3.Error,RuntimeError):result=deny("service_failure")
   raw=canonical(result).encode();self.send_response(200);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(raw)
 return ThreadingHTTPServer(("127.0.0.1",port),Handler)
