import argparse,itertools,json,gzip,statistics
from pathlib import Path
from functools import lru_cache
from policy_provider import Engine,DOMAINS
from budgeted import *
WORLDS=tuple(itertools.product(*DOMAINS));ALLMASK=31;MISSING=((),(1,));DEFER_BYTES=18
CASES=[('vehicle','alice','PUT',['cars','new-fict'],True),('vehicle','kelly','PUT',['cars','new-fict','status'],True),('vehicle','james','DELETE',['cars','new-fict'],True),('vehicle','unknown','PUT',['cars','new-fict'],False),('salary','bob','GET',['finance','salary','alice'],True),('salary','betty','GET',['finance','salary','charlie'],True),('salary','alice','GET',['finance','salary','charlie'],False),('salary','unknown','PUT',['finance','salary','alice'],False),('hr','david','GET',['finance','salary','fict-a'],True),('hr','david','PUT',['finance','salary','fict-a'],False),('hr','alice','GET',['finance','salary','fict-a'],False),('hr','david','GET',['finance','salary','fict-b'],True)]
VARIANTS=[('fresh',None,None),('withdrawn','consent',False),('stale','version',False),('unknown_receipt','receipt','unknown'),('committed_receipt','receipt','committed')]
class Clock:
 def __init__(self):self.now=1_000_000_000_000
 def __call__(self):return self.now

def truth_ind(w):
 if w[3]=='committed':return 'RECONCILE'
 if w[3]=='unknown':return 'HOLD'
 if not all(w[i] for i in (0,1,2)):return 'DENY'
 return 'ALLOW' if w[4] else 'HOLD'
@lru_cache(None)
def valid(w,mask):return bool(mask) and len({truth_ind(x) for x in WORLDS if all(not (mask&(1<<i)) or x[i]==w[i] for i in range(5))})==1
@lru_cache(None)
def cost(w,mask):
 # Independent width-exact wire calculation. No use of compiler.select or certificate.
 claims=[{'claim':{'provider':'0'*24,'action':'0'*64,'epoch':1,'field':i,'value':w[i]},'signature':'0'*64} for i in range(5) if mask&(1<<i)]
 p={'status':'ok','provider':'0'*24,'action':'0'*64,'epoch':1,'expires_ns':1030000000000,'claims':claims,'signature':'0'*64};return len(json.dumps(p,sort_keys=True,separators=(',',':')).encode())
def avail(m):return sum(1<<i for i in range(5) if i not in m)
@lru_cache(None)
def optimum(w,a):
 c=[cost(w,i) for i in range(1,32) if i&~a==0 and valid(w,i)];return min(c) if c else None
@lru_cache(None)
def prefix(w,a,order):
 mask=0
 for i in order:
  if a&(1<<i):mask|=1<<i
  if valid(w,mask):return mask
 return 0

def orders():
 r={}
 for m in MISSING:
  for b in BUDGETS:
   best=None
   for order in itertools.permutations(range(5)):
    allow=resolved=bytes_=0
    for w in WORLDS:
     mask=prefix(w,avail(m),order);n=cost(w,mask) if mask else None;ok=n is not None and n<=b;allow+=ok and truth_ind(w)=='ALLOW';resolved+=ok;bytes_+=n if ok else DEFER_BYTES
    rank=(-allow,-resolved,bytes_,order)
    if best is None or rank<best:best=rank
   r[(m,b)]=best[-1]
 return r

def expected(w,m,b,mode,order):
 a=avail(m)
 if mode=='minimum':n=optimum(w,a)
 else:
  x=a if mode=='full' else prefix(w,a,order);n=cost(w,x) if valid(w,x) else None
 return (truth_ind(w),n) if n is not None and n<=b else ('DEFER',DEFER_BYTES)

def main():
 p=argparse.ArgumentParser();p.add_argument('--opa-root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);engine=Engine(a.opa_root.resolve());o=orders();(a.out/'fixed_orders.json').write_text(json.dumps([{'missing':list(m),'budget':b,'order':list(x)} for (m,b),x in o.items()],indent=2)+'\n');rows=[]
 for idx,(family,u,method,path,policy) in enumerate(CASES):
  inp={'user':u,'method':method,'path':path};assert engine.check(family,inp) is policy
  for variant,k,v in VARIANTS:
   for missing in MISSING:
    clock=Clock()
    with fixture(engine,family,inp,clock=clock,missing=missing,orders=o) as (provider,base):
     if k:provider.change(k,v)
     w=provider.state();assert w[0] is policy;monitor=BudgetMonitor(base,provider.key,provider.id,provider.action,clock)
     for budget in BUDGETS:
      for mode in MODES:
       d=monitor.acquire(budget,mode);want,cost_=expected(w,missing,budget,mode,o[(missing,budget)]);assert d['decision']==want and d['bytes']==cost_ and d['bytes']<=budget,(idx,variant,missing,budget,mode,d['decision'],d['bytes'],want,cost_);effect=0
       if d['decision']=='ALLOW':
        with fixture(engine,family,inp,clock=clock,missing=missing,orders=o) as (p2,b2):
         if k:p2.change(k,v)
         m2=BudgetMonitor(b2,p2.key,p2.id,p2.action,clock);q=m2.acquire(budget,mode);assert q['decision']=='ALLOW' and q['bytes']==cost_;assert m2.commit(q)['status']=='committed';effect=p2.count();assert effect==1
       assert provider.count()==0
       rows.append({'id':idx,'family':family,'variant':variant,'missing':list(missing),'budget':budget,'mode':mode,'truth':truth_ind(w),'decision':d['decision'],'bytes':d['bytes'],'minimum':optimum(w,avail(missing)),'effect':effect})
  print('INPUT',idx,'rows',len(rows),flush=True)
 (a.out/'rows.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows));print('COMPLETE',len(rows),flush=True)
if __name__=='__main__':main()
