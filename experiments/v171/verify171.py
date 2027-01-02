import json,sys
from pathlib import Path
from evaluate171 import cohort,episode
from workflow170 import Task
p=Path(sys.argv[1]);manifest,raw=cohort()
assert manifest==json.loads((p/'manifest.json').read_text())
rows=[json.loads(x) for x in (p/'guided.jsonl').read_text().splitlines()]
assert [(r['task'],r['arm']) for r in rows]==[(x['id'],a) for x in manifest['selected'] for a in ('guided_direct','guided_guarded')]
for r in rows:
 assert r['assertion_probe_stable'] and not r['outside_scope_changes'] and not r['temporal_violations'] and not r['budget_violations']
 assert len(r['trace'])==len(r['records'])
 assert all(t['tool']==z['tool'] and t['status']==z['status'] for t,z in zip(r['trace'],r['records']))
 assert all(z['before_sha256']==v['after_sha256'] for v,z in zip(r['records'],r['records'][1:]))
 assert r['initial_sha256']==r['records'][0]['before_sha256'] and r['final_sha256']==r['records'][-1]['after_sha256']
 # Independently re-execute and compare all effects, tool identities and state hashes.
 new=episode(Task.model_validate(raw[r['task']]),r['arm']=='guided_guarded')
 for k in ('terminal','assertions','initial_sha256','final_sha256','trace','records','scope_commits','outside_scope_changes','temporal_violations','proof_bytes','budget_violations'):
  assert r[k]==new[k],(r['task'],r['arm'],k)
print('8/8 guided episodes independently reproduced, all state and dispatch rows identical')
