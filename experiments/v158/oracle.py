"""Independent finite-state proof/byte scorer. No call to evidence.certificate or compiler.best_subset."""
from itertools import product,permutations
from collections import Counter
from functools import lru_cache
import json
from evidence import World,FIELDS,DOMAINS
from provider import ACTION_HASH
FIELDS=tuple(FIELDS);N=len(FIELDS);WORLD=tuple(World(*s) for s in product(*DOMAINS));ALLMASK=(1<<N)-1
BUDGETS=(320,640,1000,1450,2500)
AVAILABILITY=((),)+tuple((f,) for f in FIELDS)
DEFER_BYTES=len(b'{"status":"defer"}')
def label(w):
    # Independent truth implementation, including priority of known receipts.
    if w[4]=='committed':return 'RECONCILE'
    if w[4]=='unknown':return 'HOLD'
    if w[2] is False or w[3] is False or (w[0] is False and w[1] is False):return 'DENY'
    if w[5] is False:return 'HOLD'
    return 'ALLOW'
def form(w,mask):return tuple(w[i] if mask&(1<<i) else None for i in range(N))
@lru_cache(None)
def labels(obs):return frozenset(label(w) for w in WORLD if all(o is None or w[i]==o for i,o in enumerate(obs)))
def valid(w,mask):return mask!=0 and len(labels(form(w,mask)))==1
@lru_cache(None)
def byte_cost(w,mask):
    # Calculate exact response-envelope bytes using dummy fixed-width signatures and IDs.
    # The controlled clock fixes the serialized expiry width; HMAC hex length is always 64.
    pieces=[]
    for i,f in enumerate(FIELDS):
        if mask&(1<<i):
            obj={'provider_id':'0'*24,'action_hash':ACTION_HASH,'epoch':1,'field':f,'value':w[i],'expires_ns':1030000000000,'sig':'0'*64}
            pieces.append(len(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()))
    return len(b'{"claims":[')+sum(pieces)+max(0,len(pieces)-1)+len(b'],"status":"ok"}')
def avail_mask(missing):return sum(1<<i for i,f in enumerate(FIELDS) if f not in missing)
@lru_cache(None)
def optimum(w,available):
    costs=[(byte_cost(w,m),m.bit_count(),m) for m in range(1,ALLMASK+1) if m&~available==0 and valid(w,m)]
    return min(costs) if costs else None
@lru_cache(None)
def prefix(w,available,order):
    m=0
    for i in order:
        if not available&(1<<i):continue
        m|=1<<i
        if valid(w,m):return m
    return 0

def strong_orders():
    # Exhaustive all 720 fixed orders per availability/budget. Baseline privileged by knowing
    # the entire declared policy universe, not a sampled training prior.
    out={};metrics={}
    for missing in AVAILABILITY:
        a=avail_mask(missing);best={b:None for b in BUDGETS}
        for order in permutations(range(N)):
            prefix_costs=[(label(w),byte_cost(w,m) if (m:=prefix(w,a,order)) else None) for w in WORLD]
            for b in BUDGETS:
                retained=sum(d=='ALLOW' and c is not None and c<=b for d,c in prefix_costs)
                resolved=sum(c is not None and c<=b for d,c in prefix_costs)
                cost=sum(c if c is not None and c<=b else DEFER_BYTES for d,c in prefix_costs)
                q=(-retained,-resolved,cost,order)
                if best[b] is None or q<best[b]:best[b]=q
        for b,q in best.items():out[(missing,b)]=tuple(FIELDS[i] for i in q[3]);metrics[(missing,b)]=q[:3]
    return out,metrics

def expected(w,missing,budget,mode,order):
    a=avail_mask(missing)
    if mode=='minimum':o=optimum(w,a);cost=None if o is None else o[0]
    else:
        m=a if mode=='full' else prefix(w,a,tuple(FIELDS.index(f) for f in order))
        cost=byte_cost(w,m) if valid(w,m) else None
    return (label(w),cost) if cost is not None and cost<=budget else ('DEFER',DEFER_BYTES)
