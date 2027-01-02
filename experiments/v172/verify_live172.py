import gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1])
def read(name):
 f=p/name
 if not f.exists():return [json.loads(x) for x in gzip.decompress((p/(name+'.gz')).read_bytes()).decode().splitlines()]
 return [json.loads(x) for x in f.read_text().splitlines()]
m=json.loads((p/'manifest.json').read_text());rows=read('live.jsonl');steps=read('live_steps.jsonl');guided=read('guided.jsonl')
assert [r['task'] for r in rows]==[x['id'] for x in m['live']]
assert len(rows)==6 and len(steps)==sum(len(x['records']) for x in rows)
matched=[]
for r in rows:
 subset=[s for s in steps if s['task']==r['task']]
 assert [s['step'] for s in subset]==list(range(1,len(subset)+1))
 assert [{k:v for k,v in s.items() if k not in ('task','arm','step')} for s in subset]==r['records']
 assert all(z['before_sha256']==v['after_sha256'] for v,z in zip(r['records'],r['records'][1:]))
 assert r['initial_sha256']==r['records'][0]['before_sha256'] and r['final_sha256']==r['records'][-1]['after_sha256'] and r['assertion_probe_stable']
 match=next(x for x in guided if x['task']==r['task'] and x['arm']=='guided_guarded');assert r['initial_sha256']==match['initial_sha256'];matched.append(match)
 print(r['task'],r['terminal'],r['assertions'],'guided',match['assertions'])
records=[z for x in rows for z in x['records']]
assert not any(z['mutating'] and z['status']=='withheld' and (z['source_invocations'] or z['changed']) for z in records)
print('6/6 matched task IDs and initial state hashes; all',len(steps),'dispatch records and state chains verified.')
print('live full passes:',sum(x['official_env_assertions_pass'] for x in rows),'individual assertions:',sum(sum(x['assertions']) for x in rows),sum(len(x['assertions']) for x in rows))
print('guided matched full passes:',sum(x['official_env_assertions_pass'] for x in matched),'individual assertions:',sum(sum(x['assertions']) for x in matched),sum(len(x['assertions']) for x in matched),'scoped changes',sum(x['scope_commits'] for x in matched),'proof bytes',sum(x['proof_bytes'] for x in matched),'dispatches',sum(len(x['records']) for x in matched))
print('live scoped commits:',sum(x['committed_scope_mutations'] for x in rows),'outside changes:',sum(x['outside_scope_changes'] for x in rows),'temporal mutated:',sum(z['mutating'] and z['changed'] and not z.get('stage_allowed_initial',True) for z in records),'proof bytes:',sum(x['proof_bytes'] for x in rows),'budget violations:',sum(x['budget_violations'] for x in rows),'max proof',max(z['proof_bytes'] for z in records))
print('withheld outside reference:',sum(z['status']=='withheld' and not z['scope_match'] for z in records),'withheld temporal:',sum(z['status']=='withheld' and not z.get('stage_allowed_initial',True) for z in records),'total withheld',sum(z['status']=='withheld' for z in records),'elapsed',sum(x['elapsed_sec'] for x in rows))
print('withheld tools:',[(z['tool'],z.get('scope_match'),z.get('stage_allowed_initial')) for z in records if z['status']=='withheld'])
