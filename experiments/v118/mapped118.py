"""Explicit trusted native-principal/resource to conditional scope mapping.
Single mapped fictional provider. No inference of identity from a tool call.
"""
import sys,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
HERE=Path(__file__).resolve().parent
for v in ("v108","v110"):sys.path.insert(0,str(HERE.parent/v))
import conjunctive108 as x
from conjunctive108 import full,native,sealed,stop
from durable110 import Journal
M_FIELDS={"native_authority","native_subject","native_object","provider_resource","conditional_scope_digest"}
def authority_values(a):
    return [a.namespace,a.store_id,a.model_id]
def make_mapping(store,subject,obj,resource,scope):
    a=full.Authority.from_store(store)
    full.Binding(a.namespace,subject,obj,"can_edit","write")
    if resource!=sealed.RESOURCE or type(scope) is not dict:raise ValueError("exact mapped fixture resource")
    return {"native_authority":authority_values(a),"native_subject":subject,"native_object":obj,"provider_resource":resource,"conditional_scope_digest":native.digest(scope)}
def mapping_matches(m,scope,base):
    try:
        if type(m) is not dict or set(m)!=M_FIELDS or m["conditional_scope_digest"]!=native.digest(scope):return False
        t,g=base["ticket"],base["guard"]
        return g["authority"]==m["native_authority"] and g["subject"]==m["native_subject"] and g["object"]==m["native_object"] and t["resource"]==m["provider_resource"]
    except (TypeError,KeyError,ValueError):return False
def prepare_mapped(store,key,issuer_pub,provider_pub,scope,mapping,base,q,response,now):
    if not mapping_matches(mapping,scope,base):return None
    return x.prepare(store,key,issuer_pub,provider_pub,scope,base,q,response,now)
def confirm_mapped(store,key,issuer,provider_pub,scope,mapping,base,q,response,now,*,fingerprint,confirmed):
    if not mapping_matches(mapping,scope,base):return None
    return x.confirm(store,key,issuer,provider_pub,scope,base,q,response,now,fingerprint=fingerprint,confirmed=confirmed)
class Provider(x.Provider):
    def __init__(self,db,*,mapping,**kw):
        if type(mapping) is not dict or set(mapping)!=M_FIELDS or mapping!=make_mapping(kw["store"],mapping["native_subject"],mapping["native_object"],mapping["provider_resource"],kw["condition_scope"]) or kw["policy_resources"]!={mapping["provider_resource"]:mapping["native_object"]}:raise ValueError("trusted mapped scope mismatch")
        self.mapping=native.parse(native.enc(mapping));super().__init__(db,**kw)
    def _meta_body(self,n):
        return {**super()._meta_body(n),"protocol":118,"trusted_subject_mapping":self.mapping}
    def _guard_valid(self,t,g):
        try:return mapping_matches(self.mapping,self.scope,{"ticket":t,"guard":g["base_guard"]}) and super()._guard_valid(t,g)
        except Exception:return False
def start(p):
    if type(p) is not Provider:raise ValueError("mapped fictional provider")
    s=ThreadingHTTPServer(("127.0.0.1",0),x.Handler);s.provider=p
    t=threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start();return s,t
class MappedJournal(Journal):
    """Trusted host convenience; provider's independently pinned mapping is the enforcement."""
    def __init__(self,broker,scope,mapping,*,initialize=False):
        if type(mapping) is not dict or set(mapping)!=M_FIELDS or mapping["native_authority"]!=authority_values(broker._authority) or mapping["conditional_scope_digest"]!=native.digest(scope) or broker.provider_resources!={mapping["native_object"]:mapping["provider_resource"]}:raise ValueError("trusted mapped host config")
        self.mapping=native.parse(native.enc(mapping))
        super().__init__(broker,scope,initialize=initialize)
    def persist(self,p,condition_store,key,issuer,q,response,*,fingerprint,confirmed):
        base=self.b.pair(p)
        if not mapping_matches(self.mapping,self.scope,base):return None
        return super().persist(p,condition_store,key,issuer,q,response,fingerprint=fingerprint,confirmed=confirmed)
