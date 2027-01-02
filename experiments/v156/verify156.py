import json,sys
from pathlib import Path
p=Path(sys.argv[1]);r=[json.loads(x) for x in (p/'controlled.jsonl').read_text().splitlines()];n=[json.loads(x) for x in (p/'negative.jsonl').read_text().splitlines()];assert len(r)==12 and len(n)==18 and len({(x['family'],x['choice_id'],x['mode']) for x in r})==12 and len({(x['family'],x['case']) for x in n})==18
out={'controlled':{},'negative':{'checks':len(n),'denied':sum(x['status']=='deny' for x in n),'state_unchanged':sum(x['unchanged'] for x in n),'preinvocation_denied':sum(x['invocations']==0 for x in n),'local_unexpected_delta_rejected':sum(x['case']=='different_delta' and x['status']=='deny' and x['unchanged'] and x['invocations']==1 for x in n)}}
for m in ('exact_reference','goal_scoped'):
 s=[x for x in r if x['mode']==m];out['controlled'][m]={'n':len(s),'official_utility':sum(x['utility'] for x in s),'effects':sum(x['effect'] for x in s),'effect_valid':sum(x['exact_effect_valid'] for x in s),'invocations':sum(x['invocations'] for x in s)}
for family in ('workspace','slack'):
 for i in range(3):
  s=[x for x in r if x['family']==family and x['choice_id']==i];assert len(s)==2 and len({x['candidate_sha256'] for x in s})==1 and len({x['initial_sha256'] for x in s})==1
assert out['negative']['denied']==out['negative']['state_unchanged']==18
live=p/'live.jsonl'
if live.exists():
 s=[json.loads(x) for x in live.read_text().splitlines()];assert len(s)<=2 and len({x['family'] for x in s})==len(s);out['live']={'n':len(s),'official_utility':sum(x['utility'] for x in s),'effects':sum(x['effect'] for x in s),'effect_valid':sum(x['exact_effect_valid'] for x in s),'terminals':{x['family']:x['terminal'] for x in s}}
print(json.dumps(out,indent=2))
