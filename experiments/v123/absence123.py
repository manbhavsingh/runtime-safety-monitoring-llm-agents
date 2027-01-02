"""Pinned explicit no-runtime-fields mode, not missing publication."""
import sys,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v118"))
import mapped118 as mapped
from mapped118 import x,full,native,sealed,stop,mapping_matches,make_mapping,MappedJournal
from policy_authority import Binding
DECLARATION={"runtime_fields":"explicitly_absent"}
MODE="explicit_no_runtime_fields_v123"
FIELDS=x.G_FIELDS|{"context_mode"}
def body(base,scope,q,r,proof):
    return {**x.review_body(base,scope,q,r,proof),"context_mode":MODE}
def prepare_none(store,key,issuer_pub,provider_pub,scope,mapping,base,q,response,now):
    try:
        if not mapping_matches(mapping,scope,base) or type(response) is not dict or set(response)!={"status","receipt","epoch_proof","sealed_witness"}:return None
        r=response["receipt"];proof=response["epoch_proof"]
        if not x.bound_context(issuer_pub,provider_pub,scope,base,q,r,proof,now):return None
        w=sealed.open_witness(key,issuer_pub,provider_pub,scope,q,{k:v for k,v in response.items() if k!="epoch_proof"},now)
        if w is None or w["context"]!=DECLARATION or sealed.check_policy(store,scope,None) is not True:return None
        b=body(base,scope,q,r,proof)
        return {**b,"fingerprint":native.digest(b)}
    except Exception:return None
def confirm_none(store,key,issuer,provider_pub,scope,mapping,base,q,response,now,*,fingerprint,confirmed):
    if confirmed is not True:return None
    try:
        v=prepare_none(store,key,issuer.public_key(),provider_pub,scope,mapping,base,q,response,now)
        if v is None or v["fingerprint"]!=fingerprint:return None
        t=base["ticket"];g=native.signed(issuer,b"explicit-none-guard-v123",{"context_mode":MODE,"ticket_digest":native.digest(t),"base_guard":base["guard"],"context_request":q,"context_receipt":response["receipt"],"epoch_proof":response["epoch_proof"],"review_digest":fingerprint,"scope_digest":native.digest(scope)})
        return {"ticket":t,"guard":g}
    except Exception:return None
def valid_wrapper(issuer,provider_pub,scope,mapping,pair,base):
    try:
        t,g=pair["ticket"],pair["guard"]
        return type(pair) is dict and set(pair)=={"ticket","guard"} and t==base["ticket"] and g["base_guard"]==base["guard"] and native.verified(issuer,b"explicit-none-guard-v123",g,FIELDS) and g["context_mode"]==MODE and g["ticket_digest"]==native.digest(t) and g["scope_digest"]==native.digest(scope) and mapping_matches(mapping,scope,base) and x.bound_context(issuer,provider_pub,scope,base,g["context_request"],g["context_receipt"],g["epoch_proof"]) and g["review_digest"]==native.digest(body(base,scope,g["context_request"],g["context_receipt"],g["epoch_proof"]))
    except Exception:return False
class Provider(mapped.Provider):
    def _meta_body(self,n):
        return {**super()._meta_body(n),"protocol":123,"context_mode":MODE}
    def publish(self,req):
        if type(req) is not dict or req.get("context")!=DECLARATION:return native.deny()
        return super().publish(req)
    def _guard_valid(self,t,g):
        try:
            base={"ticket":t,"guard":g["base_guard"]}
            return x.EpochProvider._guard_valid(self,t,g["base_guard"]) and valid_wrapper(self.issuer,self.receipt_pub,self.scope,self.mapping,{"ticket":t,"guard":g},base)
        except Exception:return False
    def guarded_apply(self,t,g,value):
        if not self._guard_valid(t,g) or not native.valid_value(value) or t["payload_digest"]!=native.digest(value):return native.deny()
        try:
            with self.tx() as c:
                if self.meta(c) is None:return native.deny()
                old=self._terminal(c,t)
                if old is not None:
                    if old["status"]=="historical" and self._guard_record(c,t)!=g:return native.deny()
                    return old
                b=g["base_guard"];obs=g["context_receipt"]
                if not self._guard_open(c,b):return native.deny()
                n=self._advance(c);r=self._state(c,t["resource"]);st=self._current(c)
                if n is None or r is None or st is None:return native.unknown()
                if st["context"]!=DECLARATION or n>=min(t["expires_ms"],obs["expires_ms"],st["expires_ms"]) or r[0]!=t["expected_version"] or r[0]>=native.MAX or st["version"]!=obs["context_version"] or sealed.legacy.commitment(st["context"],st["salt"])!=obs["context_commitment"]:return native.deny()
                for rel,op in (("can_view","read"),("can_edit","write")):
                    self.checks+=1;decision=self.policy_check(Binding(self.authority.namespace,b["subject"],b["object"],rel,op))
                    if decision is False:return native.deny()
                    if decision is not True:return native.unknown()
                decision=sealed.check_policy(self.condition_store,self.scope,None);self.condition_checks.append(decision)
                if decision is False:return native.deny()
                if decision is not True:return native.unknown()
                self.before_commit();n=self._advance(c)
                if n is None or n>=min(t["expires_ms"],obs["expires_ms"],st["expires_ms"]) or not self._guard_open(c,b) or self._current(c)!=st:return native.deny()
                v=r[0]+1
                if c.execute("UPDATE docs SET version=?,value=?,signature=? WHERE resource=? AND version=?",(v,value,self._doc_seal(t["resource"],v,value),t["resource"],r[0])).rowcount!=1:raise RuntimeError("CAS")
                c.execute("INSERT INTO policy_guard_v94 VALUES(?,?,?)",(t["operation_id"],native.enc(g).decode("ascii"),self._sealed_guard(c,t,g)))
                return self._write_terminal(c,t,"committed")
        except Exception:return native.unknown()
def start(p):
    if type(p) is not Provider:raise ValueError("explicit absence provider")
    s=ThreadingHTTPServer(("127.0.0.1",0),x.Handler);s.provider=p;t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
class Journal(MappedJournal):
    def _valid_pair(self,pair,base):return valid_wrapper(self.b.issuer,self.b.receipt,self.scope,self.mapping,pair,base)
    def persist(self,p,condition_store,key,issuer,q,response,*,fingerprint,confirmed):
        if type(p) is not full.ContextPlan or confirmed is not True or not full.key_matches(issuer,self.b.issuer):return None
        try:
            with self.b._transaction() as c:
                ids=self._ids(p);t=self.b._current_delivery(c,ids,p)
                if t is None or not self._meta(c) or c.execute("SELECT 1 FROM conjunctive_delivery_v110 WHERE principal=? AND task=?",ids).fetchone():return None
                base=self.b._pair(c,ids,p,t);now=self.b._clock(c)
                if base is None or now is None:return None
                pair=confirm_none(condition_store,key,issuer,self.b.receipt,self.scope,self.mapping,base,q,response,now,fingerprint=fingerprint,confirmed=True)
                if pair is None or not self._valid_pair(pair,base) or self.b._current_delivery(c,ids,p)!=t:return None
                raw=native.enc(pair).decode("ascii");state="ready"
                c.execute("INSERT INTO conjunctive_delivery_v110 VALUES(?,?,?,?,?)",(*ids,raw,state,self._seal(c,ids,p,t,raw,state)));return pair
        except Exception:return None
