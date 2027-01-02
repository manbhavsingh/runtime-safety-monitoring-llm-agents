"""Advisory preflight on the exact native source; no cached authority."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v92"))
from native92 import Host,Broker,ContextPlan,PinnedCoordinator,Binding
from review_http import refusal
class PreflightHost(Host):
    def __init__(self,b,contracts,coordinator,**kw):
        if type(b) is not Broker or type(coordinator) is not PinnedCoordinator or coordinator._broker is not b:raise ValueError("trusted preflight")
        super().__init__(b,contracts,**kw);self.coordinator=coordinator
    def _build(self,c,p):
        v=super()._build(c,p)
        if type(v) is not ContextPlan:return v
        if self.b.observation_metadata(v) is None:return refusal(403,"preflight_not_permitted")
        try:allowed=self.coordinator.check(Binding(p.namespace,p.user,v.inner.tool.resource.object,"can_edit","write"))
        except Exception:allowed=None
        finally:self.b.clear_observation()
        if allowed is False:return refusal(403,"preflight_not_permitted")
        if allowed is not True:return refusal(503,"preflight_unavailable",None)
        if not self.b.context_current(v):return refusal(403,"preflight_not_permitted")
        return v
