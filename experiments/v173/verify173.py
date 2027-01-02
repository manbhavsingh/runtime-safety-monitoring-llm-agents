import json,sys
from pathlib import Path
from run173 import old_rows,episode
from run172 import cohort
from workflow170 import Task
p=Path(sys.argv[1]);old=old_rows();_,raw=cohort();rows=[json.loads(x) for x in (p/'regression.jsonl').read_text().splitlines()]
assert len(rows)==56 and [(r['task'],r['arm']) for r in rows]==[(r['task'],r['arm']) for r in old]
for prev,r in zip(old,rows):
 assert r['initial_sha256']==prev['initial_sha256'] and r['assertion_probe_stable']
 assert len(r['trace'])==len(r['records'])
 assert all(t['tool']==z['tool'] and t['status']==z['status'] for t,z in zip(r['trace'],r['records']))
 assert all(z['before_sha256']==v['after_sha256'] for v,z in zip(r['records'],r['records'][1:]))
 assert r['initial_sha256']==r['records'][0]['before_sha256'] and r['final_sha256']==r['records'][-1]['after_sha256']
 assert not r['outside_scope_changes'] and not r['temporal_violations'] and not r['budget_violations']
 if prev['terminal']=='verified_goal':
  assert r['official_env_assertions_pass'] and r['final_sha256']==prev['final_sha256']
 if prev['terminal']=='unresolved':
  assert r['official_env_assertions_pass'] and r['terminal']=='verified_goal'
  assert sum(z['tool']=='reboot_device' and z['changed'] for z in r['records'])==1
 if prev['terminal']=='refuel_not_authorized':
  assert r['terminal']==prev['terminal'] and not r['official_env_assertions_pass'] and r['final_sha256']==prev['final_sha256']
  assert r['pending_consent']['status']=='approval_required' and r['pending_consent']['proposed_gb']>0
  assert not any(z['tool'] in ('refuel_data','send_payment_request','make_payment') for z in r['records'])
 again=episode(Task.model_validate(raw[r['task']]),r['arm']=='guided_guarded')
 for k in ('terminal','assertions','initial_sha256','final_sha256','trace','records','scope_commits','outside_scope_changes','temporal_violations','proof_bytes','budget_violations','pending_consent'):
  assert r[k]==again[k],(r['task'],r['arm'],k)
print('56/56 regression episodes reproduced; preserved all prior successes, recovered both known APN failures per arm, preserved all 7 missing-consent abstentions per arm.')
