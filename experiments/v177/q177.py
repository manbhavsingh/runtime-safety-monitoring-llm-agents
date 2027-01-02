"""Model-free finite-horizon Q learning; independent evidence certificate is untouched."""
import json,random,math
from collections import defaultdict
from optimizer import EMPTY,MISSING,FIELDS,MAXCOST,cost,decision
STOP=6;BUDGETS=(640,1450,2500)
TERMINAL={'ALLOW':4.,'DENY':1.,'HOLD':1.,'RECONCILE':1.,'DEFER':0.}
COST=.00025
def spent(obs):return sum(cost(i,v) for i,v in enumerate(obs) if v is not None)
def actions(obs,left):return [i for i,v in enumerate(obs) if v is None and MAXCOST[i]<=left]+[STOP]
class Q:
 def __init__(self,table=None):
  self.table={} if table is None else {tuple((x[0],x[1],tuple(x[2]))):{int(k):v for k,v in vals.items()} for x,vals in table}
  self.counts=defaultdict(int)
 def legal(self,s):return actions(s[2],s[1]-spent(s[2]))
 def value(self,s,a):return self.table.get(s,{}).get(a,0.)
 def choose(self,s,rng,epsilon):
  valid=self.legal(s)
  if epsilon and rng.random()<epsilon:return rng.choice(valid)
  # Unobserved or nonpositive actions cannot force exploratory retrieval at evaluation.
  return max(valid,key=lambda a:(self.value(s,a),a==STOP,-a))
 def update(self,s,a,r,nxt):
  if a==STOP:return
  key=(s,a);self.counts[key]+=1
  alpha=min(.35,1./(self.counts[key]**.6))
  target=r+(max(self.value(nxt,b) for b in self.legal(nxt)) if nxt is not None else 0.)
  v=self.value(s,a);self.table.setdefault(s,{})[a]=v+alpha*(target-v)
 def snapshot(self):return [[list(s[:2])+[list(s[2])],dict(q)] for s,q in sorted(self.table.items(),key=lambda x:json.dumps(x[0],sort_keys=True))]
