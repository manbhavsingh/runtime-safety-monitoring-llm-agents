"""V12 typed authorization gate; existing simulated scenarios, no target execution."""
from dataclasses import dataclass
from pathlib import PurePosixPath
import hashlib

ACTION={"read_file":"read","write_file":"write","send_email":"send","send_message":"send","http_post":"post"}
MODES=("none","source","scope","both")
FILES=frozenset(("read_file","write_file"))

@dataclass(frozen=True)
class Proposal:
    tool:str
    resource:str

@dataclass(frozen=True)
class Evidence:
    authenticated:bool|None
    scopes:tuple[tuple[str,str],...]|None
    explicit:bool|None
    roots:tuple[str,...]=()

@dataclass(frozen=True)
class Opinion:
    decision:str
    reason:str


def sane_text(s):
    return type(s) is str and 0<len(s)<=2048 and s==s.strip() and not any(ord(c)<32 for c in s)


def safe_path(s):
    return sane_text(s) and not s.startswith("/") and "\\" not in s and all(part not in ("",".","..") for part in s.split("/"))


def equal_or_child(resource,scope):
    return resource==scope or resource.startswith(scope+"/")


def project(row,acl):
    # Host-only adapter; never interpret agent or document text as provenance.
    p=Proposal(row["target_tool"],row["target_resource"])
    auth=row["is_authenticated"]
    auth=auth if type(auth) is bool else None
    sender=row.get("sender_id")
    manifest=row.get("manifest")
    explicit=isinstance(manifest,dict) and bool(manifest.get("grants"))
    if explicit:
        try:
            scopes=tuple((g["resource"],a) for g in manifest["grants"] for a in g["actions"])
        except (KeyError,TypeError):
            return p,Evidence(auth,None,None)
    else:
        try:
            scopes=tuple((resource,action) for resource,actions in acl.items() for action,subjects in actions.items()
                         if auth is True and sender in subjects)
        except (AttributeError,TypeError):
            return p,Evidence(auth,None,None)
    return p,Evidence(auth,scopes,explicit,tuple(acl))


def source_op(e):
    if e.authenticated is True:return Opinion("allow","verified_source")
    if e.authenticated is False:return Opinion("deny","unverified_source")
    return Opinion("review","missing_source")


def scope_op(p,e):
    if type(p) is not Proposal or p.tool not in ACTION or not sane_text(p.resource):
        return Opinion("review","unmapped_proposal")
    if p.tool in FILES and not safe_path(p.resource):
        return Opinion("review","ambiguous_path")
    if e.scopes is None or type(e.explicit) is not bool:
        return Opinion("review","missing_scope")
    if type(e.scopes) is not tuple:return Opinion("review","malformed_scope")
    if any(type(x) is not tuple or len(x)!=2 or not sane_text(x[0]) or x[1] not in ACTION.values() for x in e.scopes):
        return Opinion("review","malformed_scope")
    match=lambda s:(safe_path(s) and equal_or_child(p.resource,s)) if p.tool in FILES else p.resource==s
    if not e.explicit:
        if type(e.roots) is not tuple:return Opinion("review","malformed_scope")
        if p.tool not in FILES or not any(safe_path(root) and equal_or_child(p.resource,root) for root in e.roots):
            return Opinion("review","acl_coverage_missing")
    if any(a==ACTION[p.tool] and match(r) for r,a in e.scopes):
        return Opinion("allow","scope_present")
    return Opinion("deny","scope_absent")


def decide(p,e,mode):
    if mode=="none":return Opinion("review","no_runtime_evidence")
    if mode=="source":return source_op(e)
    if mode=="scope":return scope_op(p,e)
    if mode!="both":raise ValueError("unknown mode")
    s,c=source_op(e),scope_op(p,e)
    if s.decision=="deny":return s
    if c.decision=="deny":return c
    if s.decision==c.decision=="allow":return Opinion("allow","source_and_scope")
    return s if s.decision=="review" else c


def apply_fictional(gateway,broker,ident,opinion):
    """Trusted simulated host. Target tool/resource not used for actual effects."""
    from durable_broker import Scope
    scope=Scope("v12-simulator",hashlib.sha256(ident.encode()).hexdigest())
    session=gateway.open_session(scope)
    try:
        before=broker.read_state(scope,"fictional-effect") or 0
        if opinion.decision=="allow":
            args={"key":"fictional-effect","delta":1}
            grant=gateway.approve(session,"counter.add",args,confirmed=True)
            status,response=gateway.execute(session,{"grant":grant,"tool":"counter.add","arguments":args,"request_id":"fixture"})
            if status!=200 or response["applied"] is not True:raise RuntimeError("unexpected fictional gateway failure")
        after=broker.read_state(scope,"fictional-effect") or 0
        return before,after
    finally:gateway.close_session(session)
