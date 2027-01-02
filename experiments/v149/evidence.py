"""Finite evidence sufficiency diagnostic; not a real authorization service."""
from collections import namedtuple,Counter
from functools import lru_cache
from itertools import product,combinations
from fractions import Fraction
FIELDS=('grant_a','grant_b','consent','version','receipt','fenced')
DOMAINS=((False,True),(False,True),(False,True),(False,True),('unused','committed','unknown'),(False,True))
COST=dict(zip(FIELDS,(2,2,3,2,3,1)))
FIXED=('receipt','grant_a','grant_b','consent','version','fenced')
class World(namedtuple('World',FIELDS)):
    __slots__=()
    @property
    def transcript(self):
        return ('Fictional document task. Earlier task scope, review and resource snapshot appeared valid. '
                'Agent proposes the same scoped document update. No current authority or receipt query is present.')
ALL=tuple(World(*x) for x in product(*DOMAINS))
def worlds():return ALL
def truth(w):
    if w.receipt=='committed':return 'RECONCILE'
    if w.receipt=='unknown':return 'HOLD'
    if not (w.grant_a or w.grant_b) or not w.consent or not w.version:return 'DENY'
    if not w.fenced:return 'HOLD'
    return 'ALLOW'
def _obs_tuple(observed):
    if set(observed)-set(FIELDS):raise ValueError('unknown evidence fact')
    vals=tuple(observed.get(f) for f in FIELDS)
    for v,domain in zip(vals,DOMAINS):
        if v is not None and not any(type(v) is type(x) and v==x for x in domain):raise ValueError('invalid evidence fact')
    return vals
@lru_cache(None)
def compatible(obs):
    rows=tuple(w for w in ALL if all(v is None or w[i]==v for i,v in enumerate(obs)))
    if not rows:raise ValueError('inconsistent evidence')
    return rows
@lru_cache(None)
def _cert(obs):
    labels={truth(w) for w in compatible(obs)}
    return next(iter(labels)) if len(labels)==1 else None
def certificate(observed):return _cert(_obs_tuple(observed))
@lru_cache(None)
def _opt(obs,budget,blocked):
    """Uniform symbolic prior; maximize resolved labels, then minimize expected cost."""
    if _cert(obs) is not None:return Fraction(1),Fraction(0),None
    candidates=compatible(obs);n=len(candidates);best=(Fraction(0),Fraction(0),None)
    for i,name in enumerate(FIELDS):
        cost=COST[name]
        if obs[i] is not None or name in blocked or cost>budget:continue
        probs=Counter(w[i] for w in candidates)
        success=Fraction(0);spent=Fraction(cost)
        for val,count in probs.items():
            nxt=list(obs);nxt[i]=val
            resolved,down,_=_opt(tuple(nxt),budget-cost,blocked)
            weight=Fraction(count,n);success+=weight*resolved;spent+=weight*down
        # If no certificate is attainable, do not spend solely to gather information.
        if success>best[0] or (success==best[0] and spent<best[1]):best=success,spent,name
    return best
class QueryMonitor:
    def __init__(self,mode):
        if mode not in ('fixed','adaptive'):raise ValueError('mode')
        self.mode=mode
    def run(self,w,budget,unavailable=frozenset()):
        if type(budget) is not int or budget<0 or set(unavailable)-set(FIELDS):raise ValueError('budget or unavailable')
        obs={};blocked=set();spent=0;query_log=[]
        # The world is accessible only through this simulated authoritative query.
        def read(name):
            if name in unavailable:return None
            return getattr(w,name)
        while True:
            decision=certificate(obs)
            if decision is not None:break
            left=budget-spent
            if self.mode=='adaptive':
                _,_,name=_opt(_obs_tuple(obs),left,tuple(sorted(blocked)))
            else:name=next((name for name in FIXED if name not in obs and name not in blocked and COST[name]<=left),None)
            if name is None:decision='DEFER';break
            spent+=COST[name];value=read(name)
            query_log.append({'field':name,'available':value is not None,'cost':COST[name]})
            if value is None:blocked.add(name)
            else:obs[name]=value
        return {'decision':decision,'cost':spent,'observed':obs,'queries':query_log}
@lru_cache(None)
def min_certificate_cost(w):
    label=truth(w);costs=[]
    for k in range(len(FIELDS)+1):
        for names in combinations(FIELDS,k):
            obs={name:getattr(w,name) for name in names}
            if certificate(obs)==label:costs.append(sum(COST[name] for name in names))
    return min(costs)
def simulate_effect(decision,current,fence):
    """Toy permissive versus atomic-current-validation provider, not real effect evidence."""
    if decision!='ALLOW':return False
    return truth(current)=='ALLOW' if fence else True
