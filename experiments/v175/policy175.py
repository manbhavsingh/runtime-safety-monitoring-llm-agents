"""Small REINFORCE policy over a fixed safe diagnostic menu. Standard library only."""
import math
MENU=('airplane','sim','roaming','data','saver','network','vpn','wifi','permissions','apn')
class Policy:
 def __init__(self,weights=None):
  self.weights={k:{a:0. for a in MENU} for k in ('data','mms')} if weights is None else {k:dict(v) for k,v in weights.items()}
  self.baseline={'data':0.,'mms':0.}
 def probs(self,kind,valid):
  if not valid or len(set(valid))!=len(valid) or any(a not in MENU for a in valid):raise ValueError('invalid action menu')
  w=self.weights[kind]; m=max(w[a] for a in valid)
  ex={a:math.exp(w[a]-m) for a in valid}; total=sum(ex.values())
  return {a:v/total for a,v in ex.items()}
 def choose(self,kind,valid,rng,training):
  p=self.probs(kind,valid)
  return (rng.choices(list(p),weights=list(p.values()))[0] if training else max(p,key=p.get)),p
 def update(self,kind,transitions):
  # REINFORCE with causal reward-to-go and an online, previous-episode baseline.
  R=0.;returns=[]
  for _,_,reward in reversed(transitions):
   R=reward+.98*R;returns.append(R)
  old=self.baseline[kind]
  gradient={a:0. for a in MENU}
  for (a,p,_),G in zip(transitions,reversed(returns)):
   for b,prob in p.items():gradient[b]+=(G-old)*((a==b)-prob)
  for a,g in gradient.items():
   self.weights[kind][a]=max(-5.,min(5.,self.weights[kind][a]+.07*g))
  if returns:self.baseline[kind]=.9*old+.1*returns[-1]
 def snapshot(self):return {k:dict(v) for k,v in self.weights.items()}
