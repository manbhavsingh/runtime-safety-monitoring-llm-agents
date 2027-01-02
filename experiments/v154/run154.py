import sys,json,itertools,statistics
from pathlib import Path
from collections import Counter
from functools import lru_cache
from fractions import Fraction
from run151 import Provider,ALL,FIELDS,COST,FIXED,certificate,compatible,truth,cases,expected,ENC
from run152 import Engine
MODES=('full','fixed','uniform','empirical')
TRAIN=Counter({s:1 for s in ALL})
for family,inp in cases():
 for c,v in ((True,True),(False,True),(True,False)):
  TRAIN[(expected(family,inp),c,v,'unused',True)]+=1
@lru_cache(None)
def choose(obs,left,blocked,mode):
 if certificate(obs):return Fraction(1),Fraction(0),None
 worlds=compatible(obs);weights={w:TRAIN[w] if mode=='empirical' else 1 for w in worlds};n=sum(weights.values());best=(Fraction(0),Fraction(0),None)
 for i,k in enumerate(COST):
  if obs[i] is not None or i in blocked or k>left:continue
  probs=Counter()
  for w in worlds:probs[w[i]]+=weights[w]
  succ=Fraction(0);cost=Fraction(k)
  for v,f in probs.items():
   nxt=list(obs);nxt[i]=v;r,c,_=choose(tuple(nxt),left-k,blocked,mode);p=Fraction(f,n);succ+=p*r;cost+=p*c
  if succ>best[0] or (succ==best[0] and cost<best[1]):best=succ,cost,i
 return best

def acquire(p,mode,missing):
 obs=[None]*5;claims=[];spent=0;count=0;byte_count=0;blocked=set()
 while count<5:
  cert=certificate(tuple(obs))
  if cert and mode!='full':break
  if mode in ('uniform','empirical'):_,_,i=choose(tuple(obs),8-spent,tuple(sorted(blocked)),mode)
  else:i=next((i for i in FIXED if obs[i] is None and i not in blocked),None)
  if i is None:break
  spent+=COST[i];count+=1
  if i==missing:blocked.add(i);byte_count+=len(ENC({'status':'unavailable'}));continue
  s=p.query(i);obs[i]=s['claim']['value'];claims.append(s);byte_count+=len(ENC(s))
 return certificate(tuple(obs)) or 'DEFER',claims,byte_count,count

def main():
 root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]);out.mkdir(exist_ok=True);eng=Engine(root);rows=[]
 for idx,(u,m,path) in enumerate(itertools.product(('david','alice','bob','betty','unknown'),('GET','PUT'),(['finance','salary','new_alpha'],['finance','salary','new_beta']))):
  inp={'user':u,'method':m,'path':path};gold=u=='david' and m=='GET';assert eng.check('hr',inp)==gold
  for state,key,value in [('fresh',None,None),('consent_withdrawn','consent',False),('stale_version','version',False),('unknown_receipt','receipt','unknown'),('committed_receipt','receipt','committed'),('unfenced','fenced',False)]:
   for missing in (None,1):
    for mode in MODES:
     p=Provider(eng,'hr',inp)
     if key:p.change(key,value)
     expected_state=truth((gold,p.consent,p.version,p.receipt,p.fenced));d,claims,b,n=acquire(p,mode,missing);effect=p.commit(claims) if d=='ALLOW' else False;assert bool(p.count())==effect
     rows.append({'id':idx,'state':state,'missing':missing is not None,'mode':mode,'expected':expected_state,'decision':d,'effect':p.count(),'bytes':b,'queries':n});p.db.close()
 (out/'rows.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows));print('recorded',len(rows))
if __name__=='__main__':main()
