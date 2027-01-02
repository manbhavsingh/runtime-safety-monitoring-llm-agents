import json,sys,subprocess
from pathlib import Path
from workflow168 import *
rows,selected,tasks=inventory();print('SELECTED',selected,flush=True)
m={'source_commit':SOURCE,'test_inventory':rows,'selected':selected,'catalog':list(CATALOG),'budget_per_write':BUDGET,'reference_protocol':'official solo environment assertions; exact mutation grant multiset from official reference; no reference tool calls or hidden state supplied to model'}
result=[]
for p in selected:
 task=tasks[p['id']]
 for guard in (False,True):
  w=Workflow(task,guard);initial=digest_state(w.env);initial_assertions,_=assertions(task,w.env)
  for a in task.evaluation_criteria.actions:
   z=w.dispatch(a.name,a.arguments)
  vals,readstable=assertions(task,w.env)
  result.append({'id':p['id'],'guarded':guard,'initial_sha256':initial,'initial_assertions':initial_assertions,'assertions':vals,'assertion_probe_stable':readstable,'expected_mutations':sum(w.plan.values()),'records':w.records,'final_sha256':digest_state(w.env)})
  print('PREFLIGHT',p['stratum'],guard,vals,[x['status'] for x in w.records],flush=True)
p=Path(sys.argv[1]);p.mkdir(exist_ok=True,parents=True)
(p/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');(p/'preflight.json').write_text(json.dumps(result,indent=2)+'\n')
assert all(all(x['assertions']) and not all(x['initial_assertions']) for x in result)
assert all(x['expected_mutations']==sum(a['status']=='committed' for a in x['records']) for x in result)
