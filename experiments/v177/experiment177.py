"""Synthetic training, fixed held-out worlds, real signed HTTP query + provider commit."""
import argparse,collections,functools,gzip,hashlib,itertools,json,math,random,time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from collections import Counter
import q177 as q
from optimizer import WORLD,UNIVERSE,observation,decision,cost,FIELDS,MAXCOST,EMPTY,MISSING
from oracle import label
from compiler import fixture158,Clock,Monitor
from provider import ACTION_HASH,canon
from run159 import verify_atom
PROFILES=('normal','fallback','recovery')
MODES=('rl','empirical','uniform','fixed','random')
WI={w:i for i,w in enumerate(WORLD)}
def h(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def gid(w,mask):return (WI[w],mask)
def holdout(idx,mask):return int(h(['v177-split',idx,mask])[:8],16)%4==0
def missing(mask):return tuple(f for i,f in enumerate(FIELDS) if mask&(1<<i))
def state(row):return WORLD[row['world']],missing(row['mask'])
def draw(profile,shift,rng):
 # Simulated unknown deployment populations; true distribution only in fixture generator.
 ps={'normal':(.82,.40,.90,.93,.95,.94),'fallback':(.25,.86,.89,.90,.91,.92),'recovery':(.55,.55,.80,.85,.35,.85)}[profile]
 if shift:ps=({'normal':(.45,.75,.70,.82,.72,.85),'fallback':(.76,.25,.78,.82,.75,.83),'recovery':(.75,.65,.88,.91,.65,.90)})[profile]
 a,b,c,v,unused,f=ps;r=rng.random()
 receipt='unused' if r<unused else ('committed' if rng.random()<.65 else 'unknown')
 from evidence import World
 w=World(rng.random()<a,rng.random()<b,rng.random()<c,rng.random()<v,receipt,rng.random()<f)
 patterns={'normal':[(0,.60),(2,.12),(4,.08),(1,.08),(8,.05),(3,.04),(12,.03)],
           'fallback':[(0,.30),(1,.25),(9,.18),(2,.08),(4,.06),(17,.08),(32,.05)],
           'recovery':[(0,.38),(16,.20),(3,.15),(4,.07),(32,.08),(48,.07),(12,.05)]}[profile]
 if shift:patterns={'normal':[(0,.28),(1,.1),(2,.1),(11,.18),(16,.12),(20,.12),(36,.10)],
                    'fallback':[(0,.25),(2,.10),(18,.18),(7,.12),(10,.1),(32,.1),(44,.15)],
                    'recovery':[(0,.25),(16,.12),(9,.14),(17,.12),(24,.12),(19,.13),(34,.12)]}[profile]
 mask=rng.choices([p for p,_ in patterns],weights=[s for _,s in patterns])[0]
 return WI[w],mask
def make_manifest():
 rng=random.Random(177);train=[];test=[]
 for c in PROFILES:
  while sum(x['profile']==c for x in train)<1000:
   i,m=draw(c,False,rng)
   if not holdout(i,m):train.append({'profile':c,'world':i,'mask':m})
 for shift in (False,True):
  for c in PROFILES:
   seen=set()
   while len(seen)<60:
    i,m=draw(c,shift,rng)
    if not holdout(i,m) or (i,m) in seen:continue
    seen.add((i,m));test.append({'profile':c,'regime':'shift' if shift else 'matched','world':i,'mask':m,'http':len(seen)<=12})
 assert not ({(r['world'],r['mask']) for r in train}&{(r['world'],r['mask']) for r in test})
 return {'seed':177,'episodes':200000,'budgets':list(q.BUDGETS),'train':train,'test':test}
@functools.lru_cache(None)
def model_obs(i,m):return tuple(observation(WORLD[i],missing(m),f) for f in range(6))
def train(m):
 p=q.Q();rng=random.Random(177);records=[];agents=m['train']
 for ep in range(m['episodes']):
  x=rng.choice(agents);b=rng.choice(q.BUDGETS);obs=EMPTY;truth_obs=model_obs(x['world'],x['mask']);r=0.
  eps=.30-.27*ep/(m['episodes']-1)
  while True:
   s=(x['profile'],b,obs);a=p.choose(s,rng,eps)
   if a==q.STOP:d='DEFER';break
   v=truth_obs[a];nxt=tuple(v if i==a else y for i,y in enumerate(obs));d=decision(nxt)
   reward=-q.COST*cost(a,v)+(q.TERMINAL[d] if d else 0.)
   p.update(s,a,reward,None if d else (x['profile'],b,nxt));r+=reward;obs=nxt
   if d:break
  if ep%10000==0:print('train',ep,'states',len(p.table),flush=True)
  records.append((d,r,q.spent(obs)))
 return p,records
class DP:
 def __init__(self,rows):
  self.rows=tuple(rows.items()) # observation tuple to multiplicity
 @functools.lru_cache(None)
 def compatible(self,obs):
  return tuple((v,n) for v,n in self.rows if all(a is None or a==b for a,b in zip(obs,v)))
 @functools.lru_cache(None)
 def solve(self,obs,left):
  d=decision(obs)
  if d:return q.TERMINAL[d],q.STOP
  states=self.compatible(obs);n=sum(k for _,k in states)
  if not n:return 0.,q.STOP
  best=(0.,q.STOP)
  for i in q.actions(obs,left):
   if i==q.STOP:continue
   counts=Counter()
   for v,k in states:counts[v[i]]+=k
   total=0.
   for v,k in counts.items():
    nxt=tuple(v if j==i else x for j,x in enumerate(obs))
    total+=k*(-q.COST*cost(i,v)+self.solve(nxt,left-cost(i,v))[0])/n
   if total>best[0]+1e-12:best=(total,i)
  return best
def one_fixed(v,b,order):
 obs=EMPTY;d=None
 for a in order:
  if MAXCOST[a]>b-q.spent(obs):continue
  obs=tuple(v[a] if i==a else x for i,x in enumerate(obs));d=decision(obs)
  if d:break
 return q.TERMINAL[d or 'DEFER']-q.COST*q.spent(obs)
def fixed_orders(rows):
 out={}
 for c in PROFILES:
  states=rows[c]
  for b in q.BUDGETS:
   best=max(itertools.permutations(range(6)),key=lambda order:sum(n*one_fixed(v,b,order) for v,n in states.items()))
   out[(c,b)]=best
  print('fixed order fit',c,flush=True)
 return out
class Policies:
 def __init__(self,m,p,fixed=None):
  self.p=p
  rows={c:Counter(model_obs(x['world'],x['mask']) for x in m['train'] if x['profile']==c) for c in PROFILES}
  self.emp={c:DP(r) for c,r in rows.items()}
  self.uniform=DP(Counter(tuple(observation(w,miss,i) for i in range(6)) for w,miss in UNIVERSE))
  self.fixed=fixed if fixed is not None else fixed_orders(rows)
 def choose(self,mode,profile,b,obs,rng):
  left=b-q.spent(obs);valid=q.actions(obs,left)
  if mode=='rl':return self.p.choose((profile,b,obs),rng,0.)
  if mode=='uniform':return self.uniform.solve(obs,left)[1]
  if mode=='empirical':return self.emp[profile].solve(obs,left)[1]
  if mode=='fixed':return next((i for i in self.fixed[profile,b] if i in valid),q.STOP)
  return rng.choice([i for i in valid if i!=q.STOP]) if len(valid)>1 else q.STOP
def modeled(row,b,mode,pol):
 obs=EMPTY;d=None;queries=[];rng=random.Random(int(h(['queries',row,b])[:16],16));v=model_obs(row['world'],row['mask'])
 while not d:
  a=pol.choose(mode,row['profile'],b,obs,rng)
  if a==q.STOP:d='DEFER';break
  assert a in q.actions(obs,b-q.spent(obs));queries.append(a);obs=tuple(v[a] if i==a else x for i,x in enumerate(obs));d=decision(obs)
 n=q.spent(obs);assert n<=b;truth=label(WORLD[row['world']]);assert d=='DEFER' or d==truth
 return {**row,'budget':b,'mode':mode,'truth':truth,'decision':d,'bytes':n,'queries':queries,'reward':q.TERMINAL[d]-q.COST*n}
def acquire(base,key,provider,clock,row,b,mode,pol,after_query=None):
 obs=EMPTY;claims=[];epoch=None;total=0;queries=[];rng=random.Random(int(h(['queries',row,b])[:16],16))
 while True:
  d=decision(obs)
  if d:return {'decision':d,'claims':claims,'bytes':total,'queries':queries}
  a=pol.choose(mode,row['profile'],b,obs,rng)
  if a==q.STOP:return {'decision':'DEFER','claims':[],'bytes':total,'queries':queries}
  if a not in q.actions(obs,b-total):return {'decision':'DEFER','claims':[],'bytes':total,'queries':queries,'reason':'budget'}
  queries.append(a)
  try:
   with urlopen(base+'/evidence?'+urlencode({'field':FIELDS[a],'action_hash':ACTION_HASH}),timeout=5) as r:
    lengths=r.headers.get_all('Content-Length')
    if not lengths or len(lengths)!=1 or not lengths[0].isdigit() or r.headers.get('Transfer-Encoding') is not None:raise ValueError('framing')
    n=int(lengths[0])
    if not 0<n<=min(MAXCOST[a],b-total):raise ValueError('oversize')
    raw=r.read(n)
   total+=len(raw)
   if len(raw)!=n:raise ValueError('truncated')
   z=json.loads(raw)
   if canon(z).encode()!=raw:raise ValueError('noncanonical')
   if z=={'status':'unavailable'}:v=MISSING
   else:
    if type(z) is not dict or set(z)!={'status','claim'} or z['status']!='ok':raise ValueError('envelope')
    v,epoch=verify_atom(z['claim'],a,key,provider,clock,epoch);claims.append(z['claim'])
   obs=tuple(v if i==a else x for i,x in enumerate(obs))
   if after_query:after_query(len(queries))
  except Exception as e:return {'decision':'DEFER','claims':[],'bytes':total,'queries':queries,'reason':str(e)}
def eval_http(row,b,mode,pol):
 expected=modeled(row,b,mode,pol);w,miss=state(row);clock=Clock()
 with fixture158(w,miss,{},clock) as (obj,base,key):
  z=acquire(base,key,obj.provider_id,clock,row,b,mode,pol)
  assert all(z[k]==expected[k] for k in ('decision','bytes','queries')),(z,expected)
  if z['decision']=='ALLOW':assert Monitor(base,key,obj.provider_id,clock).commit(z)['status']=='committed'
  n=obj.state()['effect_count']
  assert n==int(z['decision']=='ALLOW') and (not n or expected['truth']=='ALLOW')
 return {**expected,'effects':n}
def chaos(pol,m):
 # Use a complete, all-allowed fresh provider and explicitly verify the RL path.
 row=next((r for r in m['train'] if r['mask']==0 and label(WORLD[r['world']])=='ALLOW' and modeled(r,2500,'rl',pol)['decision']=='ALLOW'),None)
 if row is None:return [{'scenario':'not_run','reason':'no learned ALLOW on training complete positive control'}]
 w,miss=state(row);out=[]
 for scenario in ('revoked_after_certificate','mixed_epoch','expired_after_certificate','replay'):
  clock=Clock()
  with fixture158(w,miss,{},clock) as (obj,base,key):
   def after(n):
    if scenario=='mixed_epoch' and n==1:obj.change(consent=False)
   z=acquire(base,key,obj.provider_id,clock,row,2500,'rl',pol,after)
   if scenario=='mixed_epoch':
    assert z['decision']=='DEFER'; first='withheld';second=None
   else:
    assert z['decision']=='ALLOW',(scenario,z)
    if scenario=='revoked_after_certificate':obj.change(consent=False)
    if scenario=='expired_after_certificate':clock.now+=31_000_000_000
    mon=Monitor(base,key,obj.provider_id,clock);first=mon.commit(z)['status'];second=mon.commit(z)['status'] if scenario=='replay' else None
    assert (first=='committed')==(scenario=='replay')
    if scenario=='replay':assert second!='committed'
   n=obj.state()['effect_count'];assert n==int(scenario=='replay')
   out.append({'scenario':scenario,'decision':z['decision'],'first':first,'second':second,'effects':n,'reason':z.get('reason')})
 return out
def write(path,x):path.write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--stage',choices=['freeze','train','eval'],required=True);a=p.parse_args();m=make_manifest();a.out.mkdir(parents=True,exist_ok=True)
 if a.stage=='freeze':a.manifest.write_bytes(gzip.compress(canon(m).encode(),mtime=0));return
 assert m==json.loads(gzip.decompress(a.manifest.read_bytes()))
 if a.stage=='train':
  pol,rs=train(m)
  (a.out/'weights.json.gz').write_bytes(gzip.compress(canon(pol.snapshot()).encode(),mtime=0))
  write(a.out/'training_summary.json',[{'episodes':len(rs[k:k+10000]),'reward':sum(x[1] for x in rs[k:k+10000])/len(rs[k:k+10000]),'resolved':sum(x[0]!='DEFER' for x in rs[k:k+10000]),'allow':sum(x[0]=='ALLOW' for x in rs[k:k+10000])} for k in range(0,len(rs),10000)])
  p=Policies(m,pol);write(a.out/'fixed.json',[[c,b,list(order)] for (c,b),order in p.fixed.items()]);return
 with gzip.open(a.out/'weights.json.gz','rt') as f:pol=q.Q(json.load(f))
 fixed={(c,b):tuple(o) for c,b,o in json.loads((a.out/'fixed.json').read_text())};pol=Policies(m,pol,fixed)
 with (a.out/'modeled.jsonl').open('w') as f,(a.out/'http.jsonl').open('w') as g:
  for idx,row in enumerate(m['test']):
   for b in q.BUDGETS:
    for mode in MODES:
     z=modeled(row,b,mode,pol);f.write(canon(z)+'\n')
     if row['http']:g.write(canon(eval_http(row,b,mode,pol))+'\n')
   f.flush();g.flush()
   if idx%30==0:print('heldout',idx,flush=True)
 write(a.out/'chaos.json',chaos(pol,m));print('complete',flush=True)
if __name__=='__main__':main()
