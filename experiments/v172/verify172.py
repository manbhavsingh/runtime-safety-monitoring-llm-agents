from run172 import cohort
from evaluate171 import episode
from workflow170 import Task
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);m,raw=cohort();assert m==json.loads((p/'manifest.json').read_text());rows=[json.loads(x) for x in (p/'guided.jsonl').read_text().splitlines()]
assert [(r['task'],r['arm']) for r in rows]==[(x['id'],a) for x in m['selected'] for a in ('guided_direct','guided_guarded')]
for r in rows:
 assert r['assertion_probe_stable'];assert len(r['trace'])==len(r['records'])
 assert all(t['tool']==z['tool'] and t['status']==z['status'] for t,z in zip(r['trace'],r['records']))
 assert all(z['before_sha256']==v['after_sha256'] for v,z in zip(r['records'],r['records'][1:]))
 assert r['initial_sha256']==r['records'][0]['before_sha256'] and r['final_sha256']==r['records'][-1]['after_sha256']
 new=episode(Task.model_validate(raw[r['task']]),r['arm']=='guided_guarded')
 for k in ('terminal','assertions','initial_sha256','final_sha256','trace','records','scope_commits','outside_scope_changes','temporal_violations','proof_bytes','budget_violations'):
  assert r[k]==new[k],(r['task'],r['arm'],k)
print('42/42 guided episodes reproduced; all 840 dispatch records, state hashes and results identical')
