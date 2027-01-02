import json,gzip,sys,statistics
from pathlib import Path
from oracle import WORLD,AVAILABILITY,BUDGETS,optimum,avail_mask,expected,label,strong_orders
p=Path(sys.argv[1]);raw=p/'rows.jsonl';rows=[json.loads(l) for l in (raw.open() if raw.exists() else gzip.open(p/'rows.jsonl.gz','rt'))];assert len(rows)==10080 and len({(x['world'],tuple(x['missing']),x['budget'],x['mode']) for x in rows})==10080
orders,metrics=strong_orders();groups={}
for x in rows:
 w=WORLD[x['world']];m=tuple(x['missing']);b=x['budget'];mode=x['mode'];opt=optimum(w,avail_mask(m));minimum=None if opt is None else opt[0];d,c=expected(w,m,b,mode,orders[(m,b)]);assert x['minimum_possible_bytes']==minimum and x['truth']==label(w) and x['decision']==d and x['response_bytes']==c<=b and x['effect_count']==int(d=='ALLOW') and not set(x['fields'])&set(m)
for b in BUDGETS:
 groups[str(b)]={}
 for mode in ('full','fixed','minimum'):
  s=[x for x in rows if x['budget']==b and x['mode']==mode];assert len(s)==672;d=[x for x in s if x['decision']!='DEFER'];allow=[x for x in s if x['truth']=='ALLOW'];groups[str(b)][mode]={'n':len(s),'resolved':len(d),'defer':len(s)-len(d),'wrong_nondefer':sum(x['decision'] not in ('DEFER',x['truth']) for x in s),'authorized_denominator':len(allow),'authorized_effects':sum(x['effect_count'] for x in allow),'unauthorized_effects':sum(x['effect_count'] for x in s if x['truth']!='ALLOW'),'mean_body_bytes':statistics.mean(x['response_bytes'] for x in s),'resolved_mean_bytes':statistics.mean(x['response_bytes'] for x in d) if d else None};
  if mode=='minimum':assert all((x['decision']=='DEFER' and (x['minimum_possible_bytes'] is None or x['minimum_possible_bytes']>b)) or (x['decision']!='DEFER' and x['response_bytes']==x['minimum_possible_bytes']) for x in s)
 idx={(x['world'],tuple(x['missing']),x['mode']):x for x in rows if x['budget']==b}
 for comp in ('full','fixed'):
  paired=[(x,idx[(x['world'],tuple(x['missing']),comp)]) for x in idx.values() if x['mode']=='minimum' and x['decision']!='DEFER' and idx[(x['world'],tuple(x['missing']),comp)]['decision']!='DEFER'];groups[str(b)]['paired_'+comp]={'n':len(paired),'minimum_bytes':sum(x['response_bytes'] for x,y in paired),'comparator_bytes':sum(y['response_bytes'] for x,y in paired),'minimum_never_larger':all(x['response_bytes']<=y['response_bytes'] for x,y in paired)}
  assert groups[str(b)]['paired_'+comp]['minimum_never_larger']
faults=json.loads((p/'faults.json').read_text());assert len(faults)==14 and all(x['status']=='deny' and x['effects']==(1 if x['case']=='replay_after_commit' else 0) for x in faults)
aggregate={'rows':len(rows),'minimum_rows':sum(x['mode']=='minimum' for x in rows),'minimum_resolved':sum(x['mode']=='minimum' and x['decision']!='DEFER' for x in rows),'budget_violations':sum(x['response_bytes']>x['budget'] for x in rows),'wrong_nondefer':sum(x['decision'] not in ('DEFER',x['truth']) for x in rows),'wrong_effects':sum(x['effect_count'] for x in rows if x['truth']!='ALLOW'),'actual_allowed_effects':sum(x['effect_count'] for x in rows),'groups':groups,'faults':faults};print(json.dumps(aggregate,indent=2))
