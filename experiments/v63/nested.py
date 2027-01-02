"""Bounded standard JSON Schema + full preview and opaque V61 commitment.
Receipt effects are fictional; no external provider execution.
"""
from dataclasses import dataclass
import importlib.metadata,json,math,re,sys
from pathlib import Path
from threading import RLock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v61"))
from contract import ContractBroker,ContractHost,RuntimeContract,Tool,Field,Plan,Resource,Principal,Authority,Engine,PinnedCoordinator,make_server,task_scope,encoded,digest
from review_flow import token_tag,Result
from review_http import refusal
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from referencing import Registry
from referencing.exceptions import NoSuchResource
VERSION="4.26.0"
DIALECT="https://json-schema.org/draft/2020-12/schema"
KEYS=frozenset(("type","properties","required","additionalProperties","items","enum","const","minLength","maxLength","minItems","maxItems","minimum","maximum","exclusiveMinimum","exclusiveMaximum","minProperties","maxProperties","uniqueItems","title","description","default","$schema"))
TYPES=frozenset(("object","array","string","integer","number","boolean","null"))
def bounded(value,*,max_bytes=4096,max_depth=8,max_nodes=384):
    count=0
    def walk(x,depth):
        nonlocal count
        count+=1
        if depth>max_depth or count>max_nodes:raise ValueError("depth/node budget")
        tx=type(x)
        if tx is dict:
            if len(x)>32 or any(type(k) is not str or len(k)>96 for k in x):raise ValueError("object bounds")
            for v in x.values():walk(v,depth+1)
        elif tx is list:
            if len(x)>32:raise ValueError("array bound")
            for v in x:walk(v,depth+1)
        elif tx is str:
            if len(x)>1024:raise ValueError("string bound")
        elif tx in (int,float):
            if abs(x)>10**12 or not math.isfinite(x):raise ValueError("numeric bound")
        elif tx not in (bool,type(None)):raise ValueError("non-JSON value")
    walk(value,0);raw=encoded(value)
    if len(raw.encode("ascii"))>max_bytes:raise ValueError("encoding budget")
    return raw
def _schema_walk(s,closed):
    if type(s) is bool:
        if closed and s:raise ValueError("unconstrained schema")
        return
    if type(s) is not dict or set(s)-KEYS:raise ValueError("unsupported schema keyword")
    if "$schema" in s and s["$schema"]!=DIALECT:raise ValueError("dialect")
    typ=s.get("type")
    if closed:
        if type(typ) is not str or typ not in TYPES:raise ValueError("explicit bounded type")
        if typ=="object" and (type(s.get("properties")) is not dict or type(s.get("required")) is not list or s.get("additionalProperties") is not False or not set(s["required"])<=set(s["properties"])):
            raise ValueError("closed object and explicit required fields")
        if typ=="array" and "items" not in s:raise ValueError("explicit array items")
    if "properties" in s:
        if type(s["properties"]) is not dict:raise ValueError("properties")
        for v in s["properties"].values():_schema_walk(v,closed)
    if "additionalProperties" in s:
        if closed and s["additionalProperties"] is not False:raise ValueError("closed objects")
        _schema_walk(s["additionalProperties"],closed)
    if "items" in s:_schema_walk(s["items"],closed)
def _unavailable(uri):raise NoSuchResource(ref=uri)
def _check_schema(schema,closed):
    if importlib.metadata.version("jsonschema")!=VERSION:raise ValueError("pinned validation library required")
    # More schema nesting than payload nesting because keywords are wrappers.
    raw=bounded(schema,max_bytes=8192,max_depth=12,max_nodes=512)
    if closed and (type(schema) is not dict or schema.get("type")!="object"):raise ValueError("closed root object")
    try:_schema_walk(schema,closed);Draft202012Validator.check_schema(schema)
    except (SchemaError,TypeError,RecursionError,OverflowError) as e:raise ValueError("invalid schema") from e
    return raw
@dataclass(frozen=True)
class SafeSchema:
    raw:str
    closed:bool
    def __post_init__(self):
        if type(self.raw) is not str or type(self.closed) is not bool or _check_schema(json.loads(self.raw),self.closed)!=self.raw:raise ValueError("canonical schema")
    @property
    def fingerprint(self):return digest(json.loads(self.raw))
    @property
    def data(self):return json.loads(self.raw)
def validate_schema(schema,*,closed):
    return SafeSchema(_check_schema(schema,closed),closed)
@dataclass(frozen=True)
class Validation:
    status:str
    raw:str|None=None
    missing:tuple=()
def pointer(path):
    return "/"+"/".join(str(x).replace("~","~0").replace("/","~1") for x in path)
def validate_value(schema,value):
    if type(schema) is not SafeSchema:raise ValueError("trusted schema")
    try:raw=bounded(value)
    except (ValueError,TypeError,OverflowError,RecursionError):return Validation("resource_limits")
    try:
        validator=Draft202012Validator(schema.data,registry=Registry(retrieve=_unavailable))
        errs=list(validator.iter_errors(value))
    except Exception:return Validation("unavailable")
    if not errs:return Validation("valid",raw)
    if all(e.validator=="required" and type(e.instance) is dict and type(e.validator_value) is list for e in errs):
        missing={pointer([*e.absolute_path,k]) for e in errs for k in e.validator_value if k not in e.instance}
        if missing:return Validation("clarification",missing=tuple(sorted(missing)))
    return Validation("invalid")

@dataclass(frozen=True)
class SchemaTool:
    alias:str
    resource:Resource
    schema:SafeSchema
    def __post_init__(self):
        if type(self.schema) is not SafeSchema or self.schema.closed is not True:raise ValueError("closed registered schema required")
        self.commitment_tool
    @classmethod
    def from_schema(cls,alias,resource,schema):return cls(alias,resource,validate_schema(schema,closed=True))
    @property
    def commitment_tool(self):
        return Tool(self.alias,self.resource,(Field("schema_digest","string"),Field("payload_digest","string")))
    def validate(self,args):return validate_value(self.schema,args)
    def commitments(self,raw):
        if type(raw) is not str or len(raw)>4096:raise ValueError("canonical payload")
        v=self.validate(json.loads(raw))
        if v.status!="valid" or v.raw!=raw:raise ValueError("invalid payload")
        return {"schema_digest":self.schema.fingerprint,"payload_digest":digest(json.loads(raw))}

@dataclass(frozen=True)
class NestedPlan:
    tool:SchemaTool
    raw:str
    inner:Plan
    def __post_init__(self):
        if type(self.tool) is not SchemaTool or type(self.inner) is not Plan or self.inner.tool!=self.tool.commitment_tool or json.loads(self.inner.args_json)!=self.tool.commitments(self.raw):raise ValueError("exact schema and payload commitment required")
    @property
    def preview(self):
        p=self.inner.preview
        return {**p,"arguments":json.loads(self.raw),"commitments":p["arguments"],"validation_dialect":DIALECT}
    @property
    def fingerprint(self):return digest(self.preview)

@dataclass(frozen=True)
class NestedReview:
    plan:NestedPlan
    inner:object
    @property
    def preview(self):return self.plan.preview
    @property
    def fingerprint(self):return self.plan.fingerprint

class NestedHost:
    """Control plane binds human-visible full preview to underlying digests."""
    def __init__(self,b,tools,**kw):
        if type(tools) is not tuple or not tools or any(type(t) is not SchemaTool for t in tools) or len({t.alias for t in tools})!=len(tools):raise ValueError("registered nested tools")
        self.tools={t.alias:t for t in tools};self.inner=ContractHost(b,tuple(t.commitment_tool for t in tools),**kw)
        self._raw={};self._lock=RLock()
    def _sync(self):
        for k in tuple(self._raw):
            if k not in self.inner.pending:self._raw.pop(k,None)
    def open_session(self,p):
        with self._lock:
            t=self.inner.open_session(p);self._sync();return t
    def close_session(self,tok):
        with self._lock:self.inner.close_session(tok);self._sync()
    def inspect(self,tok,ticket):
        with self._lock:
            v=self.inner.inspect(tok,ticket);e=self._raw.get(token_tag(ticket));self._sync()
            if v is None or e is None:return None
            try:return NestedReview(NestedPlan(e[0],e[1],v.plan),v)
            except ValueError:return None
    def approve(self,tok,ticket,*,fingerprint,confirmed):
        with self._lock:
            v=self.inspect(tok,ticket)
            if v is None:return None
            ok=confirmed is True and type(fingerprint) is str and secrets_equal(fingerprint,v.fingerprint)
            inner=self.inner.approve(tok,ticket,fingerprint=v.inner.fingerprint,confirmed=ok)
            self._raw.pop(token_tag(ticket),None);self._sync()
            return NestedPlan(v.plan.tool,v.plan.raw,inner) if inner is not None else None
    def api(self,path,tok,body):
        with self._lock,self.inner._lock:
            if path!="/v1/propose":
                r=self.inner.api(path,tok,body);self._sync();return r
            pre=transport_preflight(self.inner,tok,60);self._sync()
            if pre is not None:return pre
            t=None
            if type(body) is dict and set(body)=={"function","arguments"} and type(body["function"]) is str:t=self.tools.get(body["function"])
            v=t.validate(body["arguments"]) if t is not None else Validation("invalid")
            if v.status!="valid":
                code,res=self.inner.api(path,tok,{});self._sync()
                if code!=400:return code,res
                if v.status=="clarification":return 202,{"status":"review","applied":False,"reason":"clarification_required","missing":list(v.missing)}
                if v.status=="unavailable":return refusal(503,"schema_unavailable")
                return refusal(400,"schema_"+v.status)
            # Inner API sees only two digest strings, never the payload.
            r=self.inner.api(path,tok,{"function":t.alias,"arguments":t.commitments(v.raw)})
            code,data=r;self._sync()
            if code==202 and type(data.get("ticket")) is str:self._raw[token_tag(data["ticket"])]=(t,v.raw)
            return r

def transport_preflight(host,tok,limit):
    try:n=host._now()
    except Exception:return refusal(503,"clock_unavailable",None)
    s=host.sessions.get(token_tag(tok))
    if s is None:return refusal(401,"unauthenticated")
    if n-s.window>=60:s.window,s.requests=n,0
    if s.requests>=limit:return refusal(429,"rate_limited")
    return None

def secrets_equal(a,b):
    import hmac
    return type(a) is str and type(b) is str and re.fullmatch(r"[0-9a-f]{64}",a) is not None and re.fullmatch(r"[0-9a-f]{64}",b) is not None and hmac.compare_digest(a,b)

@dataclass(frozen=True)
class EffectReview:
    plan:NestedPlan
    ticket_hash:str
    @property
    def preview(self):return {**self.plan.preview,"stage":"fictional_receipt_confirmation","review_ticket_digest":self.ticket_hash}
    @property
    def fingerprint(self):return digest(self.preview)

class NestedRuntime:
    def __init__(self,b,plan,coordinator,**kw):
        if type(plan) is not NestedPlan:raise ValueError("trusted full approved plan")
        self.plan=plan;self.runtime=RuntimeContract(b,plan.inner,coordinator,**kw)
    def open_session(self):return self.runtime.open_session()
    def close(self,tok):return self.runtime.close(tok)
    def inspect(self,tok,ticket):
        if self.runtime.inspect(tok,ticket) is None:return None
        return EffectReview(self.plan,token_tag(ticket).hex())
    def confirm(self,tok,ticket,*,fingerprint,confirmed):
        v=self.inspect(tok,ticket)
        if v is None:return Result("deny","inactive_review")
        ok=confirmed is True and secrets_equal(fingerprint,v.fingerprint)
        return self.runtime.confirm(tok,ticket,confirmed=ok)
    def api(self,path,tok,body):
        if path!="/v1/propose":return self.runtime.api(path,tok,body)
        with self.runtime.host._lock:
            pre=transport_preflight(self.runtime.host,tok,self.runtime.host.limit)
            if pre is not None:return pre
            if type(body) is dict and set(body)=={"function","arguments","request_id"} and body["function"]==self.plan.tool.alias:
                v=self.plan.tool.validate(body["arguments"])
                if v.status=="valid" and v.raw==self.plan.raw:
                    return self.runtime.api(path,tok,{"function":self.plan.tool.alias,"arguments":self.plan.tool.commitments(v.raw),"request_id":body["request_id"]})
            return self.runtime.api(path,tok,{})
