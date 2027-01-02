"""Trusted independent correction/clarification of pending fictional task plans."""
from dataclasses import dataclass
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v54"))
from admission import AdmissionHost,Review,token_tag,matching

@dataclass(frozen=True)
class OriginReview:
    review:Review
    origin:str

class CorrectionHost(AdmissionHost):
    """Host-only review editing. Actor API is still nomination/status only."""
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.origins={}
    def _now(self):
        n=super()._now()
        for tag in tuple(self.origins):
            if tag not in self.pending and tag not in self.terminal:self.origins.pop(tag,None)
        return n
    def api(self,path,token,body):
        with self._lock:
            code,value=super().api(path,token,body)
            if path=="/v1/propose" and code==202 and value.get("ticket"):
                self.origins[token_tag(value["ticket"])]="actor_nomination"
            return code,value
    def inspect_with_origin(self,token,ticket):
        with self._lock:
            review=super().inspect(token,ticket)
            origin=self.origins.get(token_tag(ticket))
            return OriginReview(review,origin) if review is not None and origin in ("actor_nomination","trusted_correction","trusted_clarification") else None
    def _new(self,token,body,origin):
        # Same strict candidate validation, session and rate limits as V54.
        # Bypass this subclass's actor-nomination provenance label.
        code,value=super().api("/v1/propose",token,body)
        ticket=value.get("ticket")
        if code!=202 or type(ticket) is not str:return None
        p=self._pending(token,ticket)
        if p is None:return None
        self.origins[token_tag(ticket)]=origin
        return ticket,OriginReview(p.review,origin)
    def clarify(self,token,explicit_plan):
        """Trusted user has supplied exact structured clarification; no admission."""
        with self._lock:return self._new(token,explicit_plan,"trusted_clarification")
    def replace(self,token,ticket,*,fingerprint,corrected):
        """Trusted exact preview correction creates a new pending review.

        Old one is superseded only when a new valid pending review exists.
        This is not a scope grant, and existing approved tasks cannot edit
        themselves. Both operations share the host lock.
        """
        with self._lock:
            try:self._now()
            except ValueError:return None
            old=self._pending(token,ticket)
            if old is None or type(fingerprint) is not str or not matching(fingerprint,old.review.fingerprint):return None
            result=self._new(token,corrected,"trusted_correction")
            if result is None:return None
            new,_=result;new_tag=token_tag(new)
            try:
                self._now();valid=self._pending(token,ticket) is old and self._pending(token,new) is not None
            except ValueError:valid=False
            if not valid:
                self.pending.pop(new_tag,None);self.origins.pop(new_tag,None);return None
            old_tag=token_tag(ticket)
            del self.pending[old_tag];self.terminal[old_tag]=(old.owner,"superseded")
            return result
