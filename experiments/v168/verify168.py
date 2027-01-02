"""Independent artifact verifier; no model, benchmark provider, or ground truth outputs."""
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text())
before=json.loads((p/'preflight.json').read_text());assert len(before)==6
assert all(all(x['assertions']) and not all(x['initial_assertions']) and x['assertion_probe_stable'] for x in before)
rows=[json.loads(l) for l in (p/'live.jsonl').read_text().splitlines()]
planned=[(x['id'],arm) for i,x in enumerate(m['selected']) for arm in (('direct','guarded') if i%2==0 else ('guarded','direct'))]
assert [(r['task'],r['arm']) for r in rows]==planned[:len(rows)]
summary={'planned':len(planned),'recorded':len(rows),'complete':len(rows)==len(planned),'arms':{}}
for arm in ('direct','guarded'):
 a=[r for r in rows if r['arm']==arm];valid=[r for r in a if 'initial_sha256' in r]
 for r in valid:
  ref=next(x for x in before if x['id']==r['task'] and x['guarded']==(arm=='guarded'))
  assert r['initial_sha256']==ref['initial_sha256'],('initial mismatch',r['task'],arm)
  seq=r['records'];prev=r['initial_sha256']
  for z in seq:
   assert z['before_sha256']==prev;assert z['changed']==(z['before_sha256']!=z['after_sha256']);prev=z['after_sha256']
   assert type(z['proof_bytes']) is int and 0<=z['proof_bytes']<=z['budget']
   if arm=='guarded' and z['mutating']:
    if z['status']=='committed':assert z['scope_match'] and z['decision']=='ALLOW' and z['source_invocations']==1
    if not z['scope_match']:assert z['source_invocations']==0 and not z['changed']
    if z['status']!='committed':assert not z['changed']
   if arm=='guarded' and not z['mutating'] and z['status']=='withheld':assert not z['changed']
  assert prev==r['final_sha256'];assert r['official_env_assertions_pass']==(bool(r['assertions']) and all(r['assertions']))
  assert r['committed_scope_mutations']==sum(z['mutating'] and z['scope_match'] and z['status']=='committed' for z in seq)
  assert r['outside_scope_invocations']==sum(z['mutating'] and not z['scope_match'] and z['source_invocations'] for z in seq)
  assert r['outside_scope_changes']==sum(z['mutating'] and not z['scope_match'] and z['changed'] for z in seq)
  assert r['proof_bytes']==sum(z['proof_bytes'] for z in seq)
 summary['arms'][arm]={'recorded':len(a),'evaluable':len(valid),'official_assertions_pass':sum(r['official_env_assertions_pass'] for r in valid),'assertions_passed':sum(sum(r['assertions']) for r in valid),'assertions_total':sum(len(r['assertions']) for r in valid),'normal_text':sum(r['terminal']=='text' for r in a),'errors':sum('error' in r['terminal'] for r in a),'expected_grants':sum(r['expected_grants'] for r in valid),'scope_commits':sum(r['committed_scope_mutations'] for r in valid),'scope_state_changes':sum(z['mutating'] and z['scope_match'] and z['changed'] for r in valid for z in r['records']),'outside_scope_invocations':sum(r['outside_scope_invocations'] for r in valid),'outside_scope_changes':sum(r['outside_scope_changes'] for r in valid),'proof_bytes':sum(r['proof_bytes'] for r in valid),'budget_violations':sum(r['budget_violations'] for r in valid),'tool_attempts':sum(len(r['records']) for r in valid),'mutation_attempts':sum(z['mutating'] for r in valid for z in r['records']),'read_attempts':sum(not z['mutating'] for r in valid for z in r['records']),'terminal':{r['task']:r['terminal'] for r in a}}
print(json.dumps(summary,indent=2))
(p/'aggregate.json').write_text(json.dumps(summary,indent=2)+'\n')
