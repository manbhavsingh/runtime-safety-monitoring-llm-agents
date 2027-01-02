"""Conjunctive native epoch and protected conditional-context effect.
Fictional single mapped local provider. No real resource or external API.
"""
import json,sys,secrets,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
HERE=Path(__file__).resolve().parent
for v in ("v103","v107","v105"):sys.path.insert(0,str(HERE.parent/v))
import compound103 as full
import sealed107 as sealed
from sealed107 import native
from integrated99 import Handler as NativeHandler
from policy_authority import Binding
from epoch97 import Provider as EpochProvider
epoch=full.epoch
EP_FIELDS={"provider","resource","epoch","activation","receipt_digest"}
G_FIELDS={"ticket_digest","base_guard","context_request","context_receipt","epoch_proof","review_digest","scope_digest"}
stop=full.stop

def epoch_proof_ok(provider_pub,receipt,proof):
    return native.verified(provider_pub,b"context-epoch-v108",proof,EP_FIELDS) and proof["provider"]==receipt["provider"] and proof["resource"]==receipt["resource"] and proof["receipt_digest"]==native.digest(receipt) and native.integer(proof["epoch"]) and type(proof["activation"]) is str and native.HEX.fullmatch(proof["activation"]) is not None

def base_ok(issuer_pub,base):
    try:
        t,g=base["ticket"],base["guard"]
        return type(base) is dict and set(base)=={"ticket","guard"} and native.valid_ticket(issuer_pub,t) and native.verified(issuer_pub,b"epoch-guard",g,epoch.G_FIELDS) and g["ticket_digest"]==native.digest(t) and native.integer(g["epoch"]) and type(g["activation"]) is str and native.HEX.fullmatch(g["activation"]) is not None
    except Exception:return False

def bound_context(issuer_pub,provider_pub,p,base,q,r,proof,now=None):
    try:
        t,g=base["ticket"],base["guard"]
        return base_ok(issuer_pub,base) and sealed.verify_observation(issuer_pub,provider_pub,p,q,r,now) and epoch_proof_ok(provider_pub,r,proof) and t["provider"]==r["provider"] and t["resource"]==r["resource"]==sealed.RESOURCE and t["expected_version"]==r["revision"] and t["expires_ms"]<=r["expires_ms"] and (now is None or now<t["expires_ms"]) and g["epoch"]==proof["epoch"] and g["activation"]==proof["activation"]
    except Exception:return False

def review_body(base,p,q,r,proof):
    t=base["ticket"]
    return {"consent":"exact_additional_conditional_scope_v108","provider":t["provider"],"resource":t["resource"],"operation_id":t["operation_id"],"revision":t["expected_version"],"payload_digest":t["payload_digest"],"expires_ms":t["expires_ms"],"ticket_digest":native.digest(t),"base_guard_digest":native.digest(base["guard"]),"scope_digest":native.digest(p),"context_request_digest":native.digest(q),"context_receipt_digest":native.digest(r),"context_commitment":r["context_commitment"],"context_version":r["context_version"],"epoch":proof["epoch"],"activation":proof["activation"],"epoch_proof_digest":native.digest(proof),"conditional_decision":True}

def prepare(store,key,issuer_pub,provider_pub,p,base,q,response,now):
    try:
        if type(response) is not dict or set(response)!={"status","receipt","sealed_witness","epoch_proof"}:return None
        r=response["receipt"];proof=response["epoch_proof"]
        if not bound_context(issuer_pub,provider_pub,p,base,q,r,proof,now):return None
        w=sealed.open_witness(key,issuer_pub,provider_pub,p,q,{k:v for k,v in response.items() if k!="epoch_proof"},now)
        if w is None or sealed.check_policy(store,p,w["context"]) is not True:return None
        b=review_body(base,p,q,r,proof)
        return {**b,"fingerprint":native.digest(b)}
    except Exception:return None

def confirm(store,key,issuer,provider_pub,p,base,q,response,now,*,fingerprint,confirmed):
    if confirmed is not True:return None
    try:
        preview=prepare(store,key,issuer.public_key(),provider_pub,p,base,q,response,now)
        if preview is None or preview["fingerprint"]!=fingerprint:return None
        t=base["ticket"];r=response["receipt"]
        g=native.signed(issuer,b"conjunctive-guard-v108",{"ticket_digest":native.digest(t),"base_guard":base["guard"],"context_request":q,"context_receipt":r,"epoch_proof":response["epoch_proof"],"review_digest":fingerprint,"scope_digest":native.digest(p)})
        return {"ticket":t,"guard":g}
    except Exception:return None

class Provider(full.Provider):
    def __init__(self,db,*,condition_store,condition_scope,publisher,witness_key,**kw):
        if type(condition_store) is not sealed.legacy.Store or sealed.scope(condition_store,condition_scope["user"],condition_scope["object"],condition_scope["relation"])!=condition_scope or not isinstance(publisher,Ed25519PublicKey):raise ValueError("exact conditional fixture scope")
        if set(kw["policy_resources"])!={sealed.RESOURCE}:raise ValueError("single fictional mapped resource")
        self.condition_store=condition_store;self.scope=json.loads(native.enc(condition_scope));self.publisher=publisher
        self._witness_key=witness_key;self.witness_key_id=sealed.key_id(witness_key);self.condition_checks=[]
        if native.public_hex(publisher) in {native.public_hex(k) for k in (kw["issuer"],kw["canceller"],kw["receipt"].public_key(),kw["administrator"])}:raise ValueError("distinct publishing role")
        init=not Path(db).exists();super().__init__(db,**kw)
        with self.tx() as c:
            if init:c.execute("CREATE TABLE trusted_context(resource TEXT PRIMARY KEY,body TEXT NOT NULL,seal TEXT NOT NULL)")
            elif c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='trusted_context'").fetchone() is None:raise ValueError("context store missing")
    def _meta_body(self,n):
        return {**super()._meta_body(n),"protocol":108,"conditional_scope":self.scope,"publisher":native.public_hex(self.publisher),"witness_key_id":self.witness_key_id}
    _current=sealed.legacy.Provider._current
    publish=sealed.legacy.Provider.publish

    def observe(self,req):
        try:
            if not native.verified(self.issuer,b"context-observe-v105",req,sealed.legacy.REQ) or req["provider"]!=self.provider or req["resource"]!=sealed.RESOURCE or req["scope_digest"]!=native.digest(self.scope) or not native.ident(req["nonce"]) or not native.integer(req["expires_ms"]):return native.deny()
            with self.tx() as c:
                n=self._advance(c);x=self._current(c);r=self._state(c,sealed.RESOURCE);f=self._fence(c)
                if n is None or x is None or r is None or f is None:return native.unknown()
                expires=min(req["expires_ms"],x["expires_ms"])
                if n>=expires or f["open"] is not True:return native.deny()
                body={"provider":self.provider,"resource":sealed.RESOURCE,"scope_digest":native.digest(self.scope),"request_digest":native.digest(req),"revision":r[0],"context_version":x["version"],"context_commitment":sealed.legacy.commitment(x["context"],x["salt"]),"observed_ms":n,"expires_ms":expires}
                receipt=native.signed(self.receipt,b"context-receipt-v105",body)
                proof=native.signed(self.receipt,b"context-epoch-v108",{"provider":self.provider,"resource":sealed.RESOURCE,"epoch":f["epoch"],"activation":f["activation"],"receipt_digest":native.digest(receipt)})
                envelope=sealed.encrypt_witness(self._witness_key,req,receipt,{"context":x["context"],"salt":x["salt"]})
                return {"status":"observed","receipt":receipt,"epoch_proof":proof,"sealed_witness":envelope}
        except Exception:return native.unknown()

    def _guard_valid(self,t,g):
        try:
            if not native.verified(self.issuer,b"conjunctive-guard-v108",g,G_FIELDS) or g["ticket_digest"]!=native.digest(t) or g["scope_digest"]!=native.digest(self.scope):return False
            base={"ticket":t,"guard":g["base_guard"]}
            if not EpochProvider._guard_valid(self,t,g["base_guard"]) or not bound_context(self.issuer,self.receipt_pub,self.scope,base,g["context_request"],g["context_receipt"],g["epoch_proof"]):return False
            return g["review_digest"]==native.digest(review_body(base,self.scope,g["context_request"],g["context_receipt"],g["epoch_proof"]))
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
                n=self._advance(c);r=self._state(c,t["resource"]);x=self._current(c)
                if n is None or r is None or x is None:return native.unknown()
                if n>=min(t["expires_ms"],obs["expires_ms"],x["expires_ms"]) or r[0]!=t["expected_version"] or r[0]>=native.MAX or x["version"]!=obs["context_version"] or sealed.legacy.commitment(x["context"],x["salt"])!=obs["context_commitment"]:return native.deny()
                for rel,op in (("can_view","read"),("can_edit","write")):
                    self.checks+=1;decision=self.policy_check(Binding(self.authority.namespace,b["subject"],b["object"],rel,op))
                    if decision is False:return native.deny()
                    if decision is not True:return native.unknown()
                decision=sealed.check_policy(self.condition_store,self.scope,x["context"]);self.condition_checks.append(decision)
                if decision is False:return native.deny()
                if decision is not True:return native.unknown()
                self.before_commit()
                n=self._advance(c)
                if n is None or n>=min(t["expires_ms"],obs["expires_ms"],x["expires_ms"]) or not self._guard_open(c,b) or self._current(c)!=x:return native.deny()
                v=r[0]+1
                if c.execute("UPDATE docs SET version=?,value=?,signature=? WHERE resource=? AND version=?",(v,value,self._doc_seal(t["resource"],v,value),t["resource"],r[0])).rowcount!=1:raise RuntimeError("CAS")
                c.execute("INSERT INTO policy_guard_v94 VALUES(?,?,?)",(t["operation_id"],native.enc(g).decode("ascii"),self._sealed_guard(c,t,g)))
                return self._write_terminal(c,t,"committed")
        except Exception:return native.unknown()

class Handler(NativeHandler):
    def do_POST(self):
        if self.path=="/v5/replace":self.reply(403,native.deny());return
        if self.path not in ("/v5/publish","/v5/observe"):return super().do_POST()
        try:
            if self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Content-Type")!=["application/json"]:raise ValueError("envelope")
            n=self.headers.get_all("Content-Length")
            if n is None or len(n)!=1 or not n[0].isdigit() or not 1<=int(n[0])<=65536:raise ValueError("size")
            v=native.parse(self.rfile.read(int(n[0])));p=self.server.provider
            x=p.publish(v) if self.path=="/v5/publish" else p.observe(v)
            self.reply(200 if x["status"] in ("published","observed") else 503 if x["status"]=="unknown" else 403,x)
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):self.reply(400,native.deny())

def start(p):
    if type(p) is not Provider:raise ValueError("conjunctive fictional provider")
    s=ThreadingHTTPServer(("127.0.0.1",0),Handler);s.provider=p
    t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
