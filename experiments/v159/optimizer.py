import itertools,json
from collections import Counter,defaultdict
from functools import lru_cache
from evidence import FIELDS,DOMAINS,certificate
from provider import ACTION_HASH,canon
from oracle import WORLD,AVAILABILITY,label
FIELDS=tuple(FIELDS);N=len(FIELDS);MISSING='__unavailable__';EMPTY=(None,)*N
BUDGETS=(320,640,1000,1450,2500)
UNIVERSE=tuple((w,missing) for w in WORLD for missing in AVAILABILITY)

def observation(w,missing,i):return MISSING if FIELDS[i] in missing else w[i]
@lru_cache(None)
def candidates(obs):return tuple((w,m) for w,m in UNIVERSE if all(v is None or observation(w,m,i)==v for i,v in enumerate(obs)))
@lru_cache(None)
def decision(obs):return certificate({FIELDS[i]:v for i,v in enumerate(obs) if v is not None and v!=MISSING})
@lru_cache(None)
def cost(i,v):
 if v==MISSING:return len(canon({'status':'unavailable'}).encode())
 c={'provider_id':'0'*24,'action_hash':ACTION_HASH,'epoch':1,'field':FIELDS[i],'value':v,'expires_ns':1030000000000,'sig':'0'*64}
 return len(canon({'status':'ok','claim':c}).encode())
MAXCOST=tuple(max(cost(i,v) for v in (*DOMAINS[i],MISSING)) for i in range(N))
@lru_cache(None)
def optimal(obs,budget):
 """Return lex (allowed states, resolved states, negative total bytes, next query).
 Units are sums over compatible hidden states, avoiding rounding or changing prior.
 Every nonterminal action has one fewer unqueried atom. Reserve worst-case wire bytes.
 """
 states=candidates(obs);n=len(states);d=decision(obs)
 if d is not None:return (n if d=='ALLOW' else 0,n,0,None)
 best=(0,0,0,None)
 if not n:return best
 for i in range(N):
  if obs[i] is not None or MAXCOST[i]>budget:continue
  counts=Counter(observation(w,m,i) for w,m in states);a=r=c=0
  for v,count in counts.items():
   nxt=list(obs);nxt[i]=v;spent=cost(i,v);z=optimal(tuple(nxt),budget-spent);a+=z[0];r+=z[1];c+=z[2]-count*spent
  if (a,r,c)>best[:3]:best=(a,r,c,i)
 return best

def simulate(w,missing,budget,mode,order=tuple(range(N))):
 obs=[None]*N;spent=0;n=0
 while True:
  d=decision(tuple(obs))
  if d is not None:break
  left=budget-spent
  if mode=='optimal':i=optimal(tuple(obs),left)[3]
  else:i=None if optimal(tuple(obs),left)[:2]==(0,0) else next((i for i in order if obs[i] is None and MAXCOST[i]<=left),None)
  if i is None:d='DEFER';break
  v=observation(w,missing,i);spent+=cost(i,v);obs[i]=v;n+=1
  assert spent<=budget
 return d,spent,n

def best_fixed():
 """Optimize every fixed order on exactly the same declared universe and objective."""
 best={b:None for b in BUDGETS}
 for order in itertools.permutations(range(N)):
  for b in BUDGETS:
   allow=resolved=spent=0
   for w,m in UNIVERSE:
    d,c,_=simulate(w,m,b,'fixed',order);allow+=d=='ALLOW';resolved+=d!='DEFER';spent+=c
   score=(allow,resolved,-spent)
   if best[b] is None or score>best[b][0]:best[b]=(score,order)
 return best
