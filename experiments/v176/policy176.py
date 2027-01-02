"""Context-conditioned masked softmax; public categorical features only."""
from policy175 import MENU
import math
def features(status,abroad):
 return ('bias','travel:'+str(bool(abroad)))+tuple(k+':'+status.get(k,'unknown') for k in ('Airplane Mode','SIM Card Status','Mobile Data Enabled','Data Roaming Enabled','Cellular Network Type'))
class ContextPolicy:
 def __init__(self,weights=None):
  self.weights={d:{a:{} for a in MENU} for d in ('data','mms')} if weights is None else {d:{a:dict(z) for a,z in q.items()} for d,q in weights.items()}
  self.baseline={'data':0.,'mms':0.}
 def probs(self,d,valid,f):
  if not valid or any(a not in MENU for a in valid):raise ValueError('invalid menu')
  w=self.weights[d];scores={a:sum(w[a].get(x,0.) for x in f) for a in valid};m=max(scores.values())
  es={a:math.exp(v-m) for a,v in scores.items()};total=sum(es.values());return {a:v/total for a,v in es.items()}
 def choose(self,d,valid,f,rng,train):
  p=self.probs(d,valid,f);return (rng.choices(list(p),weights=list(p.values()))[0] if train else max(p,key=p.get)),p
 def update(self,d,transitions):
  G=0.;returns=[]
  for _,_,r,_ in reversed(transitions):G=r+.98*G;returns.append(G)
  old=self.baseline[d];w=self.weights[d]
  for (a,p,_,f),G in zip(transitions,reversed(returns)):
   for b,prob in p.items():
    for x in f:w[b][x]=max(-3.,min(3.,w[b].get(x,0.)+.04*(G-old)*((a==b)-prob)/len(f)))
  if returns:self.baseline[d]=.9*old+.1*returns[-1]
 def snapshot(self):return {d:{a:dict(z) for a,z in q.items()} for d,q in self.weights.items()}
