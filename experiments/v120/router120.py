"""Trusted route registry for separately mapped fictional provider instances."""
import sys,json
from pathlib import Path
from dataclasses import dataclass
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v118"))
from mapped118 import MappedJournal,mapping_matches,M_FIELDS,full,native
@dataclass(frozen=True)
class Route:
    mapping_json:str
    provider:str
    port:int
    receipt_public:str
    @classmethod
    def from_config(cls,mapping,provider,port,receipt_public):
        if type(mapping) is not dict or set(mapping)!=M_FIELDS or not native.ident(provider) or type(port) is not int or not 1<=port<=65535:raise ValueError("invalid trusted route")
        return cls(native.enc(mapping).decode("ascii"),provider,port,native.public_hex(receipt_public))
    def mapping(self):return native.parse(self.mapping_json)
class Router:
    def __init__(self,routes):
        if type(routes) is not tuple or not routes or any(type(r) is not Route for r in routes):raise ValueError("exact trusted routes")
        m={};providers=set();ports=set()
        for r in routes:
            x=r.mapping();k=(x["native_subject"],x["native_object"])
            if k in m or r.provider in providers or r.port in ports:raise ValueError("ambiguous route")
            if set(x)!=M_FIELDS or not native.ident(r.provider) or not 1<=r.port<=65535 or not native.HEX.fullmatch(r.receipt_public):raise ValueError("invalid route")
            m[k]=r;providers.add(r.provider);ports.add(r.port)
        self._routes=m
    def _check(self,j,p):
        if type(j) is not MappedJournal or type(p) is not full.ContextPlan:return None
        try:
            k=(p.inner.task.principal.user,p.inner.tool.resource.object);r=self._routes.get(k)
            if r is None or j.mapping!=r.mapping() or j.b.provider!=r.provider or native.public_hex(j.b.receipt)!=r.receipt_public:return None
            a=j.get(p)
            if a is None:return None
            pair=a["pair"];t=pair["ticket"];base={"ticket":t,"guard":pair["guard"]["base_guard"]}
            if t["provider"]!=r.provider or not mapping_matches(r.mapping(),j.scope,base):return None
            return r
        except Exception:return None
    def dispatch(self,j,p):
        r=self._check(j,p)
        if r is None:return native.deny()
        return j.dispatch(p,r.port,p.preview["arguments"]["value"])
    def reconcile(self,j,p):
        r=self._check(j,p)
        if r is None:return native.unknown()
        return j.reconcile(p,r.port)
