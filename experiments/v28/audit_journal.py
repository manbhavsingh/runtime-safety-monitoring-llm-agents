"""Host-keyed metadata-only local journal, independently anchored.

Tamper evident relative to an external trusted key and head/count checkpoint.
Not an immutable audit service and not atomic with the separate effect DB.
"""
from contextlib import closing
from dataclasses import dataclass
import hashlib,hmac,json,re,sqlite3
from pathlib import Path
from threading import RLock
HEX=re.compile(r"[0-9a-f]{64}\Z")
ZERO="0"*64
PHASES=frozenset(("proposal_intent","proposal_check","proposal_result","confirmation_intent","confirmation_check","confirmation_result"))
STATES=frozenset(("pending","allow","deny","review","unknown"))
REASONS=frozenset(("intent","policy_allowed","policy_denied","policy_unavailable","independent_confirmation_required",
      "committed","outcome_unknown","trusted_context_changed","source_unavailable","unverified_source",
      "confirmation_missing","inactive_review","invalid_mcp_envelope","invalid_bound_context","audit_unavailable",
      "duplicate_or_capacity","grant_unavailable","other"))
@dataclass(frozen=True)
class Anchor:
    count:int
    head:str
def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def valid_hash(s):return type(s) is str and HEX.fullmatch(s) is not None
def validate(phase,request,context,state,applied,reason):
    if (type(phase) is not str or phase not in PHASES or not valid_hash(request) or not valid_hash(context)
        or type(state) is not str or state not in STATES or (applied is not None and type(applied) is not bool)
        or type(reason) is not str or reason not in REASONS):
        raise ValueError("invalid metadata-only record")
def valid_anchor(a):
    return type(a) is Anchor and type(a.count) is int and a.count>=0 and valid_hash(a.head)
class Journal:
    def __init__(self,path,key,*,checkpoint=None):
        if type(key) is not bytes or len(key)!=32:raise ValueError("host-only 32-byte key required")
        if checkpoint is not None and not valid_anchor(checkpoint):raise ValueError("invalid trusted checkpoint")
        self._path=Path(path).resolve();self._key=key;self._lock=RLock()
        with closing(self._connect()) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS records(
                 seq INTEGER PRIMARY KEY, phase TEXT NOT NULL, req TEXT NOT NULL, ctx TEXT NOT NULL,
                 state TEXT NOT NULL, applied INTEGER CHECK(applied IN(0,1) OR applied IS NULL),
                 reason TEXT NOT NULL, prev TEXT NOT NULL, chain TEXT NOT NULL)""")
            c.commit()
            observed=self._walk(c)
            if checkpoint is None and observed.count:raise ValueError("existing journal requires trusted checkpoint")
            if checkpoint is not None and observed!=checkpoint:raise ValueError("trusted checkpoint mismatch")
            self._anchor=observed
    def _connect(self):
        c=sqlite3.connect(self._path,timeout=5,isolation_level=None)
        c.execute("PRAGMA synchronous=FULL")
        return c
    def _mac(self,domain,data):
        return hmac.new(self._key,domain.encode()+b"\x00"+encoded(data),hashlib.sha256).hexdigest()
    def tag(self,domain,value):
        if domain not in ("request","context"):raise ValueError("tag domain")
        if len(encoded(value))>8192:raise ValueError("unbounded tag input")
        return self._mac("tag:"+domain,value)
    def _walk(self,c):
        count=0;head=ZERO
        for seq,phase,req,ctx,state,stored,reason,prev,chain in c.execute("SELECT seq,phase,req,ctx,state,applied,reason,prev,chain FROM records ORDER BY seq"):
            if stored is not None and (type(stored) is not int or stored not in (0,1)):raise ValueError("invalid stored applied state")
            applied=None if stored is None else bool(stored)
            validate(phase,req,ctx,state,applied,reason)
            if seq!=count+1 or prev!=head or not valid_hash(chain):raise ValueError("broken journal order")
            expected=self._mac("entry",[seq,phase,req,ctx,state,applied,reason,prev])
            if not hmac.compare_digest(expected,chain):raise ValueError("journal authentication mismatch")
            count=seq;head=chain
        return Anchor(count,head)
    def checkpoint(self):
        with self._lock:return self._anchor
    def verify(self,expected=None):
        with self._lock,closing(self._connect()) as c:
            c.execute("BEGIN")
            observed=self._walk(c)
            anchor=self._anchor if expected is None else expected
            if not valid_anchor(anchor) or observed!=anchor:raise ValueError("journal trusted checkpoint mismatch")
            return observed
    def append(self,phase,request,context,state,applied,reason):
        validate(phase,request,context,state,applied,reason)
        with self._lock,closing(self._connect()) as c:
            c.execute("BEGIN IMMEDIATE")
            actual=self._walk(c)
            if actual!=self._anchor:raise ValueError("journal trusted checkpoint mismatch")
            seq=actual.count+1;head=actual.head
            chain=self._mac("entry",[seq,phase,request,context,state,applied,reason,head])
            c.execute("INSERT INTO records VALUES(?,?,?,?,?,?,?,?,?)",(seq,phase,request,context,state,None if applied is None else int(applied),reason,head,chain))
            c.commit()
            self._anchor=Anchor(seq,chain)
            return self._anchor
