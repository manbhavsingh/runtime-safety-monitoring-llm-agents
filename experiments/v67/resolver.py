"""Host-owned exact argument-to-resource resolution over V63 fictional receipts."""
from dataclasses import dataclass
import json,re,sys
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v63"))
from nested import (SafeSchema,SchemaTool,NestedHost,NestedRuntime,NestedPlan,Validation,validate_schema,validate_value,
    ContractBroker,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope,encoded,digest,
    secrets_equal,transport_preflight)
from review_http import refusal
from review_flow import Result
_ALIAS=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
_SELECTOR=re.compile(r"[A-Za-z0-9_.:-]{1,96}\Z")
@dataclass(frozen=True)
class Resolver:
    alias:str
    schema:SafeSchema
    targets:tuple
    def __post_init__(self):
        if type(self.alias) is not str or not _ALIAS.fullmatch(self.alias) or type(self.schema) is not SafeSchema or not self.schema.closed or type(self.targets) is not tuple or not 1<=len(self.targets)<=128:
            raise ValueError("trusted registry")
        s=self.schema.data
        if "target" not in s["required"] or type(s["properties"].get("target")) is not dict or s["properties"]["target"].get("type")!="string":raise ValueError("explicit target selector")
        if any(type(x) is not tuple or len(x)!=2 or type(x[0]) is not str or not _SELECTOR.fullmatch(x[0]) or type(x[1]) is not Resource for x in self.targets):
            raise ValueError("trusted resource mapping")
        if len({x[0] for x in self.targets})!=len(self.targets) or len({x[1].namespace for x in self.targets})!=1:raise ValueError("registry collision")
        object.__setattr__(self,"targets",tuple(sorted(self.targets,key=lambda x:x[0])))
    @classmethod
    def from_schema(cls,alias,schema,targets):return cls(alias,validate_schema(schema,closed=True),targets)
    @property
    def fingerprint(self):
        return digest({"function":self.alias,"schema_digest":self.schema.fingerprint,
            "targets":[[s,r.namespace,r.alias,r.object] for s,r in self.targets]})
    def tool_for(self,selector):
        r=dict(self.targets).get(selector)
        if r is None:return None
        alias="resolved."+digest([self.fingerprint,selector])[:48]
        return SchemaTool(alias,r,self.schema)
    def resolve(self,args):
        v=validate_value(self.schema,args)
        if v.status!="valid":return v,None,None
        sel=args["target"];t=self.tool_for(sel)
        return (v,sel,t) if t is not None else (Validation("unknown_target"),None,None)

@dataclass(frozen=True)
class ResolvedPlan:
    resolver:Resolver
    selector:str
    nested:NestedPlan
    def __post_init__(self):
        if type(self.resolver) is not Resolver or type(self.selector) is not str or type(self.nested) is not NestedPlan:raise ValueError("trusted resolved plan")
        v,s,t=self.resolver.resolve(json.loads(self.nested.raw))
        if v.status!="valid" or s!=self.selector or t!=self.nested.tool or v.raw!=self.nested.raw:
            raise ValueError("resource mapping mismatch")
    @property
    def preview(self):
        q=self.nested.preview
        return {**q,"function":self.resolver.alias,"internal_function":q["function"],
                "target_selector":self.selector,"registry_digest":self.resolver.fingerprint,
                "resolved_resource_alias":self.nested.tool.resource.alias,"resolved_resource_object":self.nested.tool.resource.object}
    @property
    def fingerprint(self):return digest(self.preview)
@dataclass(frozen=True)
class ResolvedReview:
    plan:ResolvedPlan
    nested:object
    @property
    def preview(self):return self.plan.preview
    @property
    def fingerprint(self):return self.plan.fingerprint

class ResolvedHost:
    """Actor may choose supported public function and selector, not resource object."""
    def __init__(self,b,resolvers,**kw):
        if type(resolvers) is not tuple or not resolvers or any(type(r) is not Resolver for r in resolvers) or len({r.alias for r in resolvers})!=len(resolvers):raise ValueError("trusted resolver registry")
        self.resolvers={r.alias:r for r in resolvers};self.by_tool={}
        tools=[]
        for r in resolvers:
            for sel,_ in r.targets:
                t=r.tool_for(sel)
                if t.alias in self.by_tool:raise ValueError("registry alias collision")
                self.by_tool[t.alias]=(r,sel);tools.append(t)
        self.inner=NestedHost(b,tuple(tools),**kw);self._lock=RLock()
    def open_session(self,p):return self.inner.open_session(p)
    def close_session(self,tok):return self.inner.close_session(tok)
    def inspect(self,tok,ticket):
        with self._lock:
            v=self.inner.inspect(tok,ticket)
            if v is None:return None
            r=self.by_tool.get(v.plan.tool.alias)
            if r is None:return None
            try:return ResolvedReview(ResolvedPlan(r[0],r[1],v.plan),v)
            except ValueError:return None
    def approve(self,tok,ticket,*,fingerprint,confirmed):
        with self._lock:
            v=self.inspect(tok,ticket)
            if v is None:return None
            ok=confirmed is True and secrets_equal(fingerprint,v.fingerprint)
            p=self.inner.approve(tok,ticket,fingerprint=v.nested.fingerprint,confirmed=ok)
            return ResolvedPlan(v.plan.resolver,v.plan.selector,p) if p is not None else None
    def api(self,path,tok,body):
        if path!="/v1/propose":return self.inner.api(path,tok,body)
        with self._lock,self.inner._lock,self.inner.inner._lock:
            pre=transport_preflight(self.inner.inner,tok,60)
            if pre is not None:return pre
            r=None
            if type(body) is dict and set(body)=={"function","arguments"} and type(body["function"]) is str:r=self.resolvers.get(body["function"])
            v,sel,t=(r.resolve(body["arguments"]) if r else (Validation("invalid"),None,None))
            if t is None:
                code,data=self.inner.api(path,tok,{})
                if code!=400:return code,data
                if v.status=="clarification":return 202,{"status":"review","applied":False,"reason":"clarification_required","missing":list(v.missing)}
                if v.status=="unknown_target":return refusal(403,"unregistered_target")
                if v.status=="unavailable":return refusal(503,"schema_unavailable")
                return refusal(400,"schema_"+v.status)
            return self.inner.api(path,tok,{"function":t.alias,"arguments":body["arguments"]})

@dataclass(frozen=True)
class ResolvedEffectReview:
    plan:ResolvedPlan
    nested:object
    @property
    def preview(self):return {**self.nested.preview,**self.plan.preview,"stage":"fictional_receipt_confirmation"}
    @property
    def fingerprint(self):return digest(self.preview)
class ResolvedRuntime:
    def __init__(self,b,plan,coordinator,**kw):
        if type(plan) is not ResolvedPlan:raise ValueError("trusted resolved plan")
        self.plan=plan;self.inner=NestedRuntime(b,plan.nested,coordinator,**kw)
    def open_session(self):return self.inner.open_session()
    def close(self,tok):return self.inner.close(tok)
    def inspect(self,tok,ticket):
        v=self.inner.inspect(tok,ticket);return ResolvedEffectReview(self.plan,v) if v else None
    def confirm(self,tok,ticket,*,fingerprint,confirmed):
        v=self.inspect(tok,ticket)
        if v is None:return Result("deny","inactive_review")
        return self.inner.confirm(tok,ticket,fingerprint=v.nested.fingerprint,confirmed=confirmed is True and secrets_equal(fingerprint,v.fingerprint))
    def api(self,path,tok,body):
        if path!="/v1/propose":return self.inner.api(path,tok,body)
        h=self.inner.runtime.host
        with h._lock:
            pre=transport_preflight(h,tok,h.limit)
            if pre is not None:return pre
            if type(body) is dict and set(body)=={"function","arguments","request_id"} and body["function"]==self.plan.resolver.alias:
                v,sel,t=self.plan.resolver.resolve(body["arguments"])
                if v.status=="valid" and sel==self.plan.selector and t==self.plan.nested.tool:
                    return self.inner.api(path,tok,{"function":t.alias,"arguments":body["arguments"],"request_id":body["request_id"]})
            return self.inner.api(path,tok,{})
