import argparse,json,hmac,os
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from optimizer import *
from compiler import fixture158,Clock,Monitor
from provider import sign,ACTION_HASH

def verify_atom(c,i,key,provider,clock,epoch):
 if type(c) is not dict or set(c)!={'provider_id','action_hash','epoch','field','value','expires_ns','sig'}:raise ValueError('claim shape')
 if c['provider_id']!=provider or c['action_hash']!=ACTION_HASH or c['field']!=FIELDS[i] or type(c['epoch']) is not int or c['epoch']<=0 or type(c['expires_ns']) is not int or clock()>=c['expires_ns']:raise ValueError('binding')
 if epoch is not None and c['epoch']!=epoch:raise ValueError('mixed epoch')
 if not any(type(v) is type(c['value']) and v==c['value'] for v in DOMAINS[i]):raise ValueError('value domain')
 if type(c['sig']) is not str or not hmac.compare_digest(c['sig'],sign(key,{k:v for k,v in c.items() if k!='sig'})):raise ValueError('signature')
 return c['value'],c['epoch']

def acquire(base,key,provider,clock,budget,mode,order):
 obs=[None]*N;claims=[];spent=0;epoch=None;n=0
 while True:
  d=decision(tuple(obs))
  if d is not None:break
  left=budget-spent
  i=optimal(tuple(obs),left)[3] if mode=='optimal' else (None if optimal(tuple(obs),left)[:2]==(0,0) else next((i for i in order if obs[i] is None and MAXCOST[i]<=left),None))
  if i is None:d='DEFER';break
  route='/evidence?'+urlencode({'field':FIELDS[i],'action_hash':ACTION_HASH});n+=1
  try:
   with urlopen(base+route,timeout=5) as r:raw=r.read(MAXCOST[i]+1)
   spent+=len(raw)
   if len(raw)>MAXCOST[i] or spent>budget:raise ValueError('oversize')
   z=json.loads(raw)
   if z=={'status':'unavailable'}:obs[i]=MISSING;continue
   if type(z) is not dict or set(z)!={'status','claim'} or z['status']!='ok':raise ValueError('envelope')
   obs[i],epoch=verify_atom(z['claim'],i,key,provider,clock,epoch);claims.append(z['claim'])
  except Exception:return {'decision':'DEFER','claims':[],'bytes':spent,'queries':n,'reason':'unverified evidence'}
 return {'decision':d,'claims':claims,'bytes':spent,'queries':n}

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);print('SOLVING',flush=True);best=best_fixed();print('FIXED',flush=True);analytic={}
 for b in BUDGETS:
  opt=optimal(EMPTY,b);fix=best[b][0];order=best[b][1];results={};both=[]
  for mode in ('fixed','optimal'):
   s=[(w,m,*simulate(w,m,b,mode,order)) for w,m in UNIVERSE]
   q=(sum(d=='ALLOW' for w,m,d,c,n in s),sum(d!='DEFER' for w,m,d,c,n in s),-sum(c for w,m,d,c,n in s))
   assert all(d=='DEFER' or d==label(w) for w,m,d,c,n in s) and all(c<=b for w,m,d,c,n in s)
   assert q==(fix if mode=='fixed' else opt[:3]),(b,mode,q,fix,opt)
   results[mode]={'allows':q[0],'resolved':q[1],'total_bytes':-q[2],'mean_bytes':-q[2]/len(s),'mean_queries':sum(n for w,m,d,c,n in s)/len(s)}
   if mode=='fixed':prior=s
   else:both=[(x[3],y[3]) for x,y in zip(prior,s) if x[2]!='DEFER' and y[2]!='DEFER']
  assert opt[:3]>=fix
  analytic[str(b)]={'n':len(UNIVERSE),'fixed_order':[FIELDS[i] for i in order],'objective_bellman':list(opt[:3]),'objective_fixed':list(fix),**results,'common_resolved':{'n':len(both),'fixed_bytes':sum(x for x,y in both),'optimal_bytes':sum(y for x,y in both)}}
 (a.out/'analytic.json').write_text(json.dumps(analytic,indent=2)+'\n');print('ANALYTIC',flush=True)
 with (a.out/'rows.jsonl').open('w') as f:
  for idx,w in enumerate(WORLD):
   for missing in ((),('grant_a',)):
    clock=Clock()
    with fixture158(w,missing,{},clock) as (q,base,key):
     for b in (640,1450,2500):
      order=best[b][1]
      for mode in ('fixed','optimal'):
       z=acquire(base,key,q.provider_id,clock,b,mode,order);d,c,n=simulate(w,missing,b,mode,order);assert (z['decision'],z['bytes'],z['queries'])==(d,c,n),(idx,missing,b,mode,z['decision'],z['bytes'],z['queries'],d,c,n);effect=0
       if d=='ALLOW':
        with fixture158(w,missing,{},clock) as (p2,b2,k2):
         z2=acquire(b2,k2,p2.provider_id,clock,b,mode,order);assert z2['decision']=='ALLOW';med=Monitor(b2,k2,p2.provider_id,clock);assert med.commit(z2)['status']=='committed';effect=p2.state()['effect_count'];assert effect==1
       assert q.state()['effect_count']==0
       f.write(json.dumps({'world':idx,'missing':list(missing),'budget':b,'mode':mode,'truth':label(w),'decision':d,'bytes':c,'queries':n,'effects':effect})+'\n');f.flush()
   if idx%16==0:print('HTTP',idx,flush=True)
 print('COMPLETE',flush=True)
if __name__=='__main__':main()
