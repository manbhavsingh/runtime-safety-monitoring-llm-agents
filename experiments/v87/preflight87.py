"""Trusted preflight before exposing a write plan review; no grant issued."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v84"))
from unify84 import Host,Broker
from leased_context73 import ContextPlan,PinnedCoordinator
from policy_authority import Binding
from review_http import refusal
class PreflightHost(Host):
    def __init__(self,b,contracts,coordinator,**kw):
        if type(b) is not Broker or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("trusted preflight policy")
        super().__init__(b,contracts,**kw);self.coordinator=coordinator
    def _build(self,c,p):
        v=super()._build(c,p)
        if type(v) is not ContextPlan:return v
        if self.b.observation_metadata(v) is None:return refusal(403,"preflight_not_permitted")
        q=Binding(p.namespace,p.user,v.inner.tool.resource.object,"can_edit","write")
        try:allowed=self.coordinator.check(q)
        except Exception:allowed=None
        finally:self.b.clear_observation()
        if allowed is False:return refusal(403,"preflight_not_permitted")
        if allowed is not True:return refusal(503,"preflight_unavailable",None)
        if not self.b.context_current(v):return refusal(403,"preflight_not_permitted")
        return v
