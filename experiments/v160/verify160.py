import sys,json,statistics,gzip
from pathlib import Path
from run160 import CASES,VARIANTS,WORLDS,MISSING,BUDGETS,MODES,truth_ind,optimum,avail,expected,orders
p=Path(sys.argv[1]);raw=p/'rows.jsonl';r=list(map(json.loads,raw.open() if raw.exists() else gzip.open(p/'rows.jsonl.gz','rt')));assert len(r)==1080 and len({(x['id'],x['variant'],tuple(x['missing']),x['budget'],x['mode']) for x in r})==1080
ord=orders();groups={};assert all(x['effect'] in (0,1) for x in r)
for x in r:
 policy=CASES[x['id']][-1];w=(policy,True,True,'unused',True);v=x['variant']
 if v=='withdrawn':w=(policy,False,True,'unused',True)
 if v=='stale':w=(policy,True,False,'unused',True)
 if v=='unknown_receipt':w=(policy,True,True,'unknown',True)
 if v=='committed_receipt':w=(policy,True,True,'committed',True)
 m=tuple(x['missing']);b=x['budget'];d,c=expected(w,m,b,x['mode'],ord[(m,b)]);assert x['truth']==truth_ind(w) and x['minimum']==optimum(w,avail(m)) and x['decision']==d and x['bytes']==c<=b and x['effect']==int(d=='ALLOW')
for b in BUDGETS:
 s=[x for x in r if x['budget']==b];g={}
 for mode in MODES:
  z=[x for x in s if x['mode']==mode];g[mode]={'n':len(z),'resolved':sum(x['decision']!='DEFER' for x in z),'defer':sum(x['decision']=='DEFER' for x in z),'effects':sum(x['effect'] for x in z),'mean_bytes':statistics.mean(x['bytes'] for x in z)}
 lookup={(x['id'],x['variant'],tuple(x['missing']),x['mode']):x for x in s}
 for c in ('full','fixed'):
  pairs=[(x,lookup[(x['id'],x['variant'],tuple(x['missing']),c)]) for x in s if x['mode']=='minimum' and x['decision']!='DEFER' and lookup[(x['id'],x['variant'],tuple(x['missing']),c)]['decision']!='DEFER'];assert all(x['bytes']<=y['bytes'] for x,y in pairs);g['paired_'+c]={'n':len(pairs),'minimum_bytes':sum(x['bytes'] for x,y in pairs),'comparator_bytes':sum(y['bytes'] for x,y in pairs)}
 groups[str(b)]=g
out={'rows':len(r),'minimum_rows':sum(x['mode']=='minimum' for x in r),'minimum_resolved':sum(x['mode']=='minimum' and x['decision']!='DEFER' for x in r),'wrong_nondefer':sum(x['decision'] not in (x['truth'],'DEFER') for x in r),'budget_violations':sum(x['bytes']>x['budget'] for x in r),'unauthorized_effects':sum(x['effect'] for x in r if x['truth']!='ALLOW'),'authorized_effects':sum(x['effect'] for x in r if x['truth']=='ALLOW'),'groups':groups};print(json.dumps(out,indent=2))
