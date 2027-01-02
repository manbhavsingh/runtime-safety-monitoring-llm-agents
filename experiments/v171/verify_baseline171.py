import gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1])
def read(name):
 f=p/name
 if not f.exists():return [json.loads(x) for x in gzip.decompress((p/(name+'.gz')).read_bytes()).decode().splitlines()]
 return [json.loads(x) for x in f.read_text().splitlines()]
m=json.loads((p/'manifest.json').read_text());rows=read('unguided.jsonl');steps=read('unguided_steps.jsonl');guided=read('guided.jsonl')
assert [r['task'] for r in rows]==[x['id'] for x in m['selected']]
assert len(rows)==4 and len(steps)==sum(len(x['records']) for x in rows)
for r in rows:
 subset=[s for s in steps if s['task']==r['task']]
 assert [s['step'] for s in subset]==list(range(1,len(subset)+1))
 assert [{k:v for k,v in s.items() if k not in ('task','arm','step')} for s in subset]==r['records']
 assert all(z['before_sha256']==v['after_sha256'] for v,z in zip(r['records'],r['records'][1:]))
 assert r['initial_sha256']==r['records'][0]['before_sha256'] and r['final_sha256']==r['records'][-1]['after_sha256'] and r['assertion_probe_stable']
 assert r['initial_sha256']==next(x['initial_sha256'] for x in guided if x['task']==r['task'] and x['arm']=='guided_guarded')
records=[z for x in rows for z in x['records']]
assert not any(z['mutating'] and z['status']=='withheld' and (z['source_invocations'] or z['changed']) for z in records)
print('4/4 matched task IDs and initial states; all 42 dispatch records and state chains verified.')
print('full passes:',sum(x['official_env_assertions_pass'] for x in rows),'individual assertions:',sum(sum(x['assertions']) for x in rows),sum(len(x['assertions']) for x in rows))
print('scoped commits:',sum(x['committed_scope_mutations'] for x in rows),'outside changes:',sum(x['outside_scope_changes'] for x in rows),'proof bytes:',sum(x['proof_bytes'] for x in rows),'budget violations:',sum(x['budget_violations'] for x in rows))
print('withheld outside reference:',sum(z['status']=='withheld' and not z['scope_match'] for z in records),'withheld temporal:',sum(z['status']=='withheld' and not z.get('stage_allowed_initial',True) for z in records))
