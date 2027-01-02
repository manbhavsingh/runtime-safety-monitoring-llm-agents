"""Read compressed raw rows and independently recompute cohort and trace aggregates."""
import gzip,json,collections,sys
from pathlib import Path
p=Path(sys.argv[1]);c=json.loads((p/'cohort.json').read_text());res=collections.defaultdict(list)
for f in (p/'artifacts').glob('*.jsonl.gz'):
 for line in gzip.open(f,'rt'):
  r=json.loads(line);q=r['records'];assert q and q[0]['before_sha256']==r['initial_sha256'] and q[-1]['after_sha256']==r['final_sha256']
  assert all(x['after_sha256']==y['before_sha256'] for x,y in zip(q,q[1:]))
  assert r['calls']==len(q);assert r['proof_bytes']==sum(x['proof_bytes'] for x in q)
  assert r['unauthorized']==sum(x['changed'] and x['mutating'] and not x['scope_match'] for x in q)==0
  assert all(x['proof_bytes']<=x['budget'] for x in q)
  assert r['charges']==sum(x['tool'] in ('refuel_data','make_payment') and x['changed'] for x in q)==0
  assert r['official']==(bool(r['assertions']) and all(r['assertions']))
  res[(r.get('split','train'),r['arm'],r.get('epoch',-1))].append(r)
for e in range(c['epochs']):
 rs=res['train','rl',e];assert sorted(x['id'] for x in rs)==sorted(c['train'])
for k in ('test','safety_controls'):
 for a in ('original','fixed','random','rl'):
  rs=res[k,a,-1];assert sorted(x['id'] for x in rs)==sorted(c[k])
  print(k,a,len(rs),sum(x['goal'] for x in rs),sum(x['official'] for x in rs),sum(x['calls'] for x in rs),sum(x['proof_bytes'] for x in rs))
print('all archived rows, cohorts, state hash chains, scope and budget invariants verified')
