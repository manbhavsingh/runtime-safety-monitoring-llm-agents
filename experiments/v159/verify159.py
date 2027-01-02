"""Independent Bellman count recurrence and actual trace aggregate."""
import json,itertools,sys,gzip
from pathlib import Path
from functools import lru_cache
from collections import Counter
from oracle import WORLD,FIELDS,DOMAINS,AVAILABILITY,label,labels
from provider import ACTION_HASH
N=len(FIELDS);M='?UNAVAILABLE';STATES=tuple((w,m) for w in WORLD for m in AVAILABILITY);BUDGETS=(320,640,1000,1450,2500)
@lru_cache(None)
def wire(i,v):
 if v==M:return len(b'{"status":"unavailable"}')
 d={'status':'ok','claim':{'provider_id':'0'*24,'action_hash':ACTION_HASH,'epoch':1,'field':FIELDS[i],'value':v,'expires_ns':1030000000000,'sig':'0'*64}}
 return len(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
LIMIT=tuple(max(wire(i,x) for x in (*DOMAINS[i],M)) for i in range(N))
def val(s,i):return M if FIELDS[i] in s[1] else s[0][i]
@lru_cache(None)
def support(obs):return tuple(s for s in STATES if all(x is None or val(s,i)==x for i,x in enumerate(obs)))
@lru_cache(None)
def proof(obs):
 ls=labels(tuple(None if x==M else x for x in obs));return next(iter(ls)) if len(ls)==1 else None
@lru_cache(None)
def exhaustive(obs,left):
 # Independent root objective with an explicit set of all feasible first-query alternatives.
 S=support(obs);n=len(S);p=proof(obs)
 if p:return (n if p=='ALLOW' else 0,n,0)
 if not S:return (0,0,0)
 vals=[(0,0,0)]
 for i in range(N):
  if obs[i] is not None or LIMIT[i]>left:continue
  c=Counter(val(s,i) for s in S);u=r=b=0
  for value,n in c.items():
   o=obs[:i]+(value,)+obs[i+1:];a,d,neg=exhaustive(o,left-wire(i,value));u+=a;r+=d;b+=neg-n*wire(i,value)
  vals.append((u,r,b))
 return max(vals)
p=Path(sys.argv[1]);analytic=json.loads((p/'analytic.json').read_text());raw=p/'rows.jsonl';r=list(map(json.loads,raw.open() if raw.exists() else gzip.open(p/'rows.jsonl.gz','rt')));assert len(r)==1152 and len({(x['world'],tuple(x['missing']),x['budget'],x['mode']) for x in r})==1152
for b in BUDGETS:assert tuple(analytic[str(b)]['objective_bellman'])==exhaustive((None,)*N,b)
for x in r:assert x['truth']==label(WORLD[x['world']]) and x['decision'] in (x['truth'],'DEFER') and 0<=x['bytes']<=x['budget'] and x['effects']==int(x['decision']=='ALLOW')
result={'actual_rows':len(r),'wrong_nondefer':0,'unauthorized_effects':0,'budget_violations':0,'actual':{},'independent_root_check':True}
for b in (640,1450,2500):
 group={}
 for m in ('fixed','optimal'):
  s=[x for x in r if x['budget']==b and x['mode']==m];assert len(s)==192;group[m]={'n':len(s),'resolved':sum(x['decision']!='DEFER' for x in s),'effects':sum(x['effects'] for x in s),'bytes':sum(x['bytes'] for x in s),'mean_queries':sum(x['queries'] for x in s)/len(s)}
 result['actual'][str(b)]=group
print(json.dumps(result,indent=2))
