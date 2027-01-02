"""Local fictional typed proposal API, composed from V8/V14/V16/V17/V18.

Only the existing localhost POST proposal/status endpoints are exposed.
Trusted host calls provisioning and confirmation directly; no real service actions.
"""
from dataclasses import dataclass
from pathlib import Path
import sys
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
for v in ("v14","v16","v17","v18"):sys.path.insert(0,str(HERE.parent/v))
from gateway import Gateway
from review_flow import ReviewFlow,Result
from review_http import Host as HttpHost,make_server
from identity import Host as IdentityHost,ReviewDetails,Request,project,parse
from reconcile import reconcile,unknown

def typed_request(body):
    """Exact wire schema; no model-supplied grant, identity, source or consent."""
    if type(body) is not dict or set(body)!={"tool","resource","arguments","request_id"}:
        raise ValueError("invalid envelope")
    if type(body["tool"]) is not str or body["tool"] not in ("typed.read","typed.write"):
        raise ValueError("unknown tool")
    op=body["tool"].split(".")[1]
    args=body["arguments"]
    if type(args) is not dict or set(args)!=({"provider","account","kind","content"} if op=="write" else {"provider","account","kind"}):
        raise ValueError("invalid typed arguments")
    p={"reference":{**{k:args[k] for k in ("provider","account","kind")},"alias":body["resource"]},
       "operation":op,"request_id":body["request_id"]}
    if op=="write":p["content"]=args["content"]
    parse(p)  # validate before installing authorizing evidence
    return p

class TypedAdapter:
    """Trusted V16 flow interface implemented with current V18 identity policy."""
    def __init__(self,typed,gateway):
        self._typed=typed;self._gateway=gateway
    def open_session(self,scope,source_verified):
        return self._typed.open_session(scope,source_verified)
    def close_session(self,token):return self._typed.close_session(token)
    def set_evidence(self,token,source_verified):
        self._typed.set_source(token,source_verified)
    def issue(self,token,identity,operation,*,ttl):
        self._typed.issue(token,identity,operation,ttl=ttl)
    def revoke(self,token,identity,operation):
        return self._typed.revoke(token,identity,operation)
    def replace_registry(self,entries,*,complete):
        self._typed.replace_registry(entries,complete=complete)
    def submit(self,token,proposal):
        try:p=typed_request(proposal)
        except (ValueError,TypeError,RecursionError):
            return Result("deny","invalid_typed_envelope")
        return self._typed.submit(token,p)
    def inspect_ticket(self,token,ticket):
        return self._typed.inspect(token,ticket)
    def confirm(self,token,ticket,*,confirmed):
        return self._typed.confirm(token,ticket,confirmed=confirmed)

@dataclass(frozen=True)
class Service:
    host:HttpHost
    adapter:TypedAdapter
    server:object

def make_service(broker,entries,*,complete,monotonic=time.monotonic,port=0):
    gateway=Gateway(broker,monotonic=monotonic)
    flow=ReviewFlow(gateway,monotonic=monotonic)
    typed=IdentityHost(flow,entries,complete=complete,monotonic=monotonic)
    adapter=TypedAdapter(typed,gateway)
    host=HttpHost(adapter,monotonic=monotonic)
    return Service(host,adapter,make_server(host,port=port))

def reconcile_review(database,scope,details):
    """Trusted host only; retain exact ReviewDetails plus trusted Scope.
    Historical local outcome, not permission or an automatic retry.
    """
    if type(details) is not ReviewDetails:return unknown("trusted_review_details_required")
    try:
        p=project(Request(details.reference,details.operation,details.request_id,details.content),details.identity)
    except (ValueError,TypeError,RecursionError):return unknown("invalid_review_details")
    return reconcile(database,scope,p)
