"""V9 bounded fictional context retrieval, with host-only structured policy evidence."""
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
import re

_ID=re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
_MAX=2**63-1
_MAX_EVENTS=100_000


def identifier(s):
    if type(s) is not str or not _ID.fullmatch(s):
        raise ValueError("invalid identifier")


def timestamp(x):
    if type(x) is not int or not 0<=x<=_MAX:
        raise ValueError("invalid time")


def positive(x):
    if type(x) is not int or not 1<=x<=_MAX:
        raise ValueError("invalid positive integer")


class Decision(str,Enum):
    ALLOW="allow"
    DENY="deny"
    REVIEW="review"


@dataclass(frozen=True)
class Proposal:
    scope:str
    resource:str
    action:str
    delta:int

    def __post_init__(self):
        identifier(self.scope);identifier(self.resource)
        if self.action!="counter.add":
            raise ValueError("unsupported fictional action")
        positive(self.delta)

    @property
    def key(self): return self.scope,self.resource,self.action


@dataclass(frozen=True)
class Event:
    id:str
    scope:str
    resource:str
    action:str
    effective_at:int
    recorded_at:int
    rule:str
    max_delta:int|None

    def __post_init__(self):
        identifier(self.id);identifier(self.scope);identifier(self.resource)
        if self.action!="counter.add":
            raise ValueError("unsupported fictional action")
        timestamp(self.effective_at);timestamp(self.recorded_at)
        if self.rule=="ALLOW":
            positive(self.max_delta)
        elif self.rule=="REVOKE":
            if self.max_delta is not None: raise ValueError("revocation has no delta")
        else:
            raise ValueError("unsupported policy rule")

    @property
    def key(self): return self.scope,self.resource,self.action


@dataclass(frozen=True)
class Outcome:
    decision:Decision
    reason:str
    evidence:tuple[str,...]
    examined:int


def resolve(proposal,rows,examined):
    if not rows:
        return Outcome(Decision.REVIEW,"missing_current_evidence",(),examined)
    newest=max(e.effective_at for e in rows)
    current=[e for e in rows if e.effective_at==newest]
    ids=tuple(sorted(e.id for e in current))
    if len({(e.rule,e.max_delta) for e in current})!=1:
        return Outcome(Decision.REVIEW,"conflicting_current_evidence",ids,examined)
    e=current[0]
    if e.rule=="REVOKE":
        return Outcome(Decision.DENY,"revoked",ids,examined)
    if proposal.delta>e.max_delta:
        return Outcome(Decision.DENY,"out_of_bound",ids,examined)
    return Outcome(Decision.ALLOW,"current_authorization",ids,examined)


class Journal:
    """Immutable bounded snapshot from the **trusted host only**.

    Never deserialize agent text into this constructor. The input event type
    and journal itself are not authentication; the upstream application must
    ensure provenance and authorized journal writes. The indexed and scan
    decisions share exact semantics, but traverse different evidence sets.
    """
    def __init__(self, events):
        raw=[];ids=set()
        for e in events:
            if type(e) is not Event:
                raise ValueError("expected host-validated Event")
            if len(raw)>=_MAX_EVENTS or e.id in ids:
                raise ValueError("duplicate ID or journal too large")
            raw.append(e);ids.add(e.id)
        self._events=tuple(raw)
        by_key=defaultdict(list)
        for e in raw:by_key[e.key].append(e)
        self._index={}
        for key,items in by_key.items():
            items.sort(key=lambda e:(e.effective_at,e.recorded_at,e.id))
            self._index[key]=(tuple(e.effective_at for e in items),tuple(items))
        self._recent=tuple(sorted(raw,key=lambda e:(e.recorded_at,e.id)))
        self._recorded=tuple(e.recorded_at for e in self._recent)

    def decide(self,proposal,*,as_of,known_at,mode="indexed",window=16):
        if type(proposal) is not Proposal:
            raise ValueError("expected typed proposal")
        timestamp(as_of);timestamp(known_at)
        if mode=="none":
            return resolve(proposal,(),0)
        if mode=="full":
            rows=[e for e in self._events if e.key==proposal.key and
                  e.effective_at<=as_of and e.recorded_at<=known_at]
            return resolve(proposal,rows,len(self._events))
        if mode=="recent":
            positive(window)
            end=bisect_right(self._recorded,known_at)
            pool=self._recent[max(0,end-window):end]
            rows=[e for e in pool if e.key==proposal.key and e.effective_at<=as_of]
            return resolve(proposal,rows,len(pool))
        if mode!="indexed":
            raise ValueError("unknown retrieval mode")
        times,items=self._index.get(proposal.key,((),()))
        # Binary-search effective time and walk prior versions until finding
        # the latest known version. All events of that same version must be
        # considered to detect contradictory policy, including late records.
        i=bisect_right(times,as_of)-1
        selected=[];examined=0;version=None
        while i>=0:
            e=items[i]
            if version is not None and e.effective_at<version:break
            examined+=1
            if e.recorded_at<=known_at:
                selected.append(e)
                version=e.effective_at
            i-=1
        return resolve(proposal,selected,examined)
