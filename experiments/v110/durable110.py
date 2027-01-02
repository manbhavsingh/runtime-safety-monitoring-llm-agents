"""Trusted host journal for a single immutable conjunctive delivery.
Only trusted callers may use this API; no agent HTTP route.
"""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v108"))
import conjunctive108 as x
from conjunctive108 import full,native
class Journal:
    def __init__(self,broker,scope,*,initialize=False):
        if type(broker) is not full.Broker or type(scope) is not dict or type(initialize) is not bool:raise ValueError("trusted V103 broker and exact conditional scope")
        self.b=broker;self.scope=native.parse(native.enc(scope))
        self.config=native.enc({"provider":broker.provider,"namespace":broker.namespace,"conditional_scope":self.scope,"protocol":"v110-single-attempt"}).decode("ascii")
        with self.b._transaction() as c:
            found={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('conjunctive_meta_v110','conjunctive_delivery_v110')")}
            if initialize:
                if found:raise ValueError("already initialized or incomplete")
                c.execute("CREATE TABLE conjunctive_meta_v110(id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL,seal TEXT NOT NULL)")
                c.execute("CREATE TABLE conjunctive_delivery_v110(principal TEXT NOT NULL,task TEXT NOT NULL,envelope TEXT NOT NULL,state TEXT NOT NULL,seal TEXT NOT NULL,PRIMARY KEY(principal,task))")
                c.execute("INSERT INTO conjunctive_meta_v110 VALUES(1,?,?)",(self.config,self._meta_seal(c)))
            elif len(found)!=2 or not self._meta(c):raise ValueError("missing or invalid conjunctive journal")
    def _meta_seal(self,c):return full.mac(self.b._secret(c),b"v110-meta",self.config.encode("ascii"))
    def _meta(self,c):
        r=c.execute("SELECT body,seal FROM conjunctive_meta_v110 WHERE id=1").fetchone()
        return r is not None and r["body"]==self.config and full.matching(r["seal"],self._meta_seal(c))
    def _ids(self,p):return self.b._scope(full.task_scope(p.inner.task))
    def _seal(self,c,ids,p,t,raw,state):
        return full.mac(self.b._secret(c),b"v110-single-delivery",full.encoded([self.config,ids,p.fingerprint,full.digest(t),raw,state]).encode("ascii"))
    def _valid_pair(self,pair,base):
        try:
            t=pair["ticket"];g=pair["guard"]
            return type(pair) is dict and set(pair)=={"ticket","guard"} and type(base) is dict and t==base["ticket"] and g["base_guard"]==base["guard"] and native.verified(self.b.issuer,b"conjunctive-guard-v108",g,x.G_FIELDS) and g["ticket_digest"]==native.digest(t) and g["scope_digest"]==native.digest(self.scope) and x.bound_context(self.b.issuer,self.b.receipt,self.scope,base,g["context_request"],g["context_receipt"],g["epoch_proof"]) and g["review_digest"]==native.digest(x.review_body(base,self.scope,g["context_request"],g["context_receipt"],g["epoch_proof"]))
        except Exception:return False
    def _record(self,c,ids,p,t):
        if not self._meta(c):return None
        r=c.execute("SELECT envelope,state,seal FROM conjunctive_delivery_v110 WHERE principal=? AND task=?",ids).fetchone()
        if r is None or r["state"] not in ("ready","attempted") or not full.matching(r["seal"],self._seal(c,ids,p,t,r["envelope"],r["state"])):return None
        base=self.b._pair(c,ids,p,t);pair=native.parse(r["envelope"])
        return {"pair":pair,"state":r["state"]} if self._valid_pair(pair,base) else None
    def persist(self,p,condition_store,key,issuer,q,response,*,fingerprint,confirmed):
        if type(p) is not full.ContextPlan or confirmed is not True or not full.key_matches(issuer,self.b.issuer):return None
        try:
            with self.b._transaction() as c:
                ids=self._ids(p);t=self.b._current_delivery(c,ids,p)
                if t is None or not self._meta(c) or c.execute("SELECT 1 FROM conjunctive_delivery_v110 WHERE principal=? AND task=?",ids).fetchone():return None
                base=self.b._pair(c,ids,p,t);now=self.b._clock(c)
                if base is None or now is None:return None
                pair=x.confirm(condition_store,key,issuer,self.b.receipt,self.scope,base,q,response,now,fingerprint=fingerprint,confirmed=True)
                if pair is None or not self._valid_pair(pair,base) or self.b._current_delivery(c,ids,p)!=t:return None
                raw=native.enc(pair).decode("ascii");state="ready"
                c.execute("INSERT INTO conjunctive_delivery_v110 VALUES(?,?,?,?,?)",(*ids,raw,state,self._seal(c,ids,p,t,raw,state)))
                return pair
        except Exception:return None
    def get(self,p):
        if type(p) is not full.ContextPlan:return None
        try:
            with self.b._transaction() as c:
                ids=self._ids(p);hist=self.b._historical_handoff(c,ids,p)
                return self._record(c,ids,p,hist[1]) if hist is not None else None
        except Exception:return None
    def claim(self,p):
        if type(p) is not full.ContextPlan:return None
        try:
            with self.b._transaction() as c:
                ids=self._ids(p);t=self.b._current_delivery(c,ids,p)
                if t is None:return None
                r=self._record(c,ids,p,t)
                if r is None or r["state"]!="ready":return None
                raw=native.enc(r["pair"]).decode("ascii");state="attempted"
                if c.execute("UPDATE conjunctive_delivery_v110 SET state=?,seal=? WHERE principal=? AND task=? AND state='ready'",(state,self._seal(c,ids,p,t,raw,state),*ids)).rowcount!=1:raise RuntimeError("claim")
                return r["pair"]
        except Exception:return None
    def dispatch(self,p,port,value):
        if type(p) is not full.ContextPlan or not native.valid_value(value) or p.preview["arguments"]["value"]!=value:return native.deny()
        pair=self.claim(p)
        if pair is None:return native.deny()
        # Do not reset attempted, even if the worker returns failure or no
        # response. Only authenticated read-only lookup may resolve it.
        return full.epoch_worker(port,pair,value,self.b.receipt)
    def reconcile(self,p,port):
        r=self.get(p)
        if r is None or r["state"]!="attempted":return native.unknown()
        t=r["pair"]["ticket"];z=native.lookup(port,t);k=z["status"]
        return z if k in ("historical","cancelled") and native.verify_terminal(self.b.receipt,t,z,k) else native.unknown()
