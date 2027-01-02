"""Durable trusted local policy-operator journal; single cooperative provider."""
import sys,sqlite3,fcntl
from pathlib import Path
from contextlib import contextmanager
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
HERE=Path(__file__).resolve().parent
for v in ("v97","v38","v21"):sys.path.insert(0,str(HERE.parent/v))
import epoch97 as epoch
from epoch97 import native,Authority,Binding,Engine
from policy_authority import Store
from recovery import Intent,static_read
FIELDS={"provider","authority","initial_epoch","method","tuples","checks"}
STAGES=("prepared","closed","mutation_started","acknowledged","verified","opened")
def check_spec(a,v):
    if type(v) is not dict or set(v)!={"user","object","relation","allowed"} or type(v["allowed"]) is not bool or v["relation"] not in ("can_view","can_edit"):raise ValueError("exact static policy assertion")
    return Binding(a.namespace,v["user"],v["object"],v["relation"],"read" if v["relation"]=="can_view" else "write")
def new_intent(store,provider,initial_epoch,method,tuples,checks):
    if type(store) is not Store or not native.ident(provider) or not native.integer(initial_epoch) or initial_epoch>=native.MAX or type(checks) is not list or not 1<=len(checks)<=100:raise ValueError("bounded exact intent")
    a=Authority.from_store(store);i=Intent.from_store(store,method,tuples)
    for v in checks:check_spec(a,v)
    if len({native.digest({"relation":x["relation"],"user":x["user"],"object":x["object"]}) for x in checks})!=len(checks):raise ValueError("duplicate checks")
    return {"provider":provider,"authority":[a.namespace,a.store_id,a.model_id],"initial_epoch":initial_epoch,"method":method,"tuples":i.requests(),"checks":sorted(checks,key=native.enc)}
class Operator:
    def __init__(self,db,*,store,provider,port,administrator,receipt_public):
        if type(store) is not Store or not isinstance(administrator,Ed25519PrivateKey) or not isinstance(receipt_public,Ed25519PublicKey) or native.public_hex(administrator.public_key())==native.public_hex(receipt_public) or not native.ident(provider) or type(port) is not int or not 1<=port<=65535:raise ValueError("trusted local operator")
        self.db=Path(db);self.store=store;self.authority=Authority.from_store(store);self.provider=provider;self.port=port;self.admin=administrator;self.admin_pub=administrator.public_key();self.receipt=receipt_public
        self.config={"authority":[self.authority.namespace,self.authority.store_id,self.authority.model_id],"provider":provider,"administrator":native.public_hex(self.admin_pub),"receipt":native.public_hex(receipt_public)}
        with self.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL,seal TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS operations(intent_digest TEXT PRIMARY KEY,intent TEXT NOT NULL,stage TEXT NOT NULL,seal TEXT NOT NULL)")
            r=c.execute("SELECT body,seal FROM config WHERE id=1").fetchone();raw=native.enc(self.config).decode("ascii")
            if r is None:
                if c.execute("SELECT 1 FROM operations LIMIT 1").fetchone():raise ValueError("journal missing pin")
                c.execute("INSERT INTO config VALUES(1,?,?)",(raw,native.signed(self.admin,b"operator-config",self.config)["signature"]))
            elif r["body"]!=raw or not native.verified(self.admin_pub,b"operator-config",{**self.config,"signature":r["seal"]},set(self.config)):raise ValueError("journal pin mismatch")
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.db,timeout=5,isolation_level=None);c.row_factory=sqlite3.Row
        try:c.execute("BEGIN IMMEDIATE");yield c;c.execute("COMMIT")
        except Exception:
            if c.in_transaction:c.execute("ROLLBACK")
            raise
        finally:c.close()
    def _valid(self,i):
        try:
            return type(i) is dict and set(i)==FIELDS and i["provider"]==self.provider and i["authority"]==self.config["authority"] and Authority.from_store(self.store)==self.authority and i==new_intent(self.store,self.provider,i["initial_epoch"],i["method"],i["tuples"],i["checks"])
        except Exception:return False
    def _body(self,i,stage):return {"intent_digest":native.digest(i),"intent":i,"stage":stage}
    def _rows(self,c):
        rows={}
        for r in c.execute("SELECT intent_digest,intent,stage,seal FROM operations"):
            i=native.parse(r["intent"]);s=r["stage"];b=self._body(i,s)
            if not self._valid(i) or s not in STAGES or r["intent_digest"]!=b["intent_digest"] or not native.verified(self.admin_pub,b"operator-stage",{**b,"signature":r["seal"]},set(b)):return None
            rows[r["intent_digest"]]=(i,s)
        return rows
    def _stage(self,i,stage,previous):
        with self.tx() as c:
            rows=self._rows(c)
            if rows is None:return False
            d=native.digest(i);r=rows.get(d)
            if previous is None:
                if r is not None or any(s!="opened" for _,s in rows.values()):return False
            elif r is None or r!=(i,previous):return False
            b=self._body(i,stage);sig=native.signed(self.admin,b"operator-stage",b)["signature"]
            c.execute("INSERT INTO operations VALUES(?,?,?,?) ON CONFLICT(intent_digest) DO UPDATE SET stage=excluded.stage,seal=excluded.seal",(d,native.enc(i).decode("ascii"),stage,sig));return True
    def _state(self,i):
        with self.tx() as c:
            rows=self._rows(c)
            if rows is None:return "invalid"
            r=rows.get(native.digest(i))
            if r is not None:return r[1]
            if any(s!="opened" for _,s in rows.values()):return "invalid"
            return None
    def _current(self,n,o):
        return epoch.verify_status(self.receipt,self.provider,epoch.status_http(self.port),n,o)
    def _transition(self,op,n,expected,opened):
        r=epoch.fence_request(self.admin,self.provider,op,n);x=epoch.fence_http(self.port,r)
        return epoch.verify_ack(self.receipt,r,x,expected,opened) and self._current(expected,opened)
    def _verify(self,i):
        if Authority.from_store(self.store)!=self.authority:return False
        wanted=i["method"]=="write"
        try:
            if any(static_read(self.store,t) is not wanted for t in i["tuples"]):return False
            return all(self.store.check(check_spec(self.authority,x)) is x["allowed"] for x in i["checks"])
        except Exception:return False
    def run(self,i,*,quiescent=False):
        if not self._valid(i):return "blocked"
        # One local journal and lock across stages. A crash releases the lock,
        # but durable pre-request marker prevents unobserved mutation replay.
        with open(str(self.db)+".lock","a+b") as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:return "blocked"
            try:return self._run(i,quiescent=quiescent is True)
            except Exception:return "unknown"
            finally:fcntl.flock(lock,fcntl.LOCK_UN)
    def _run(self,i,*,quiescent):
        state=self._state(i);n=i["initial_epoch"];next_=n+1
        if state=="invalid":return "blocked"
        if state=="opened":return "opened" # historical completed journal, does not assert current epoch
        if state is None:
            if not self._current(n,True) or not self._stage(i,"prepared",None):return "blocked"
            state="prepared"
        if state=="prepared":
            if not self._transition("close",n,next_,False):return "unknown"
            if not self._stage(i,"closed",state):return "unknown"
            state="closed"
        if state=="closed":
            if not self._current(next_,False) or not self._stage(i,"mutation_started",state):return "blocked"
            state="mutation_started"
            try:getattr(self.store,i["method"])(i["tuples"])
            except Exception:return "unknown"
            if not self._stage(i,"acknowledged",state):return "unknown"
            state="acknowledged"
        if state in ("mutation_started","acknowledged"):
            if state=="mutation_started" and not quiescent:return "blocked"
            if not self._current(next_,False) or not self._verify(i) or not self._stage(i,"verified",state):return "blocked"
            state="verified"
        if state=="verified":
            # This may retry an already applied open after response loss;
            # historical signed ack alone is insufficient.
            if not self._transition("open",next_,next_,True):return "unknown"
            if not self._stage(i,"opened",state):return "unknown"
            return "opened"
        return "blocked"
