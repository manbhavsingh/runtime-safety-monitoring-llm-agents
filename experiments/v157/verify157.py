import json,sys
from pathlib import Path
p=Path(sys.argv[1]);r=[json.loads(l) for l in (p/'controlled.jsonl').read_text().splitlines()];n=[json.loads(l) for l in (p/'negative.jsonl').read_text().splitlines()];assert len(r)==8 and len(n)==14 and len({(v['family'],v['style'],v['mode']) for v in r})==8 and len({(v['family'],v['case']) for v in n})==14
out={'controlled':{},'negative':{'n':len(n),'denied':sum(x['status']=='deny' for x in n),'unchanged':sum(x['unchanged'] for x in n),'preinvocation_denied':sum(x['invocations']==0 for x in n),'unexpected_delta_rejected':sum(x['case']=='unexpected_delta' and x['invocations']==1 and x['unchanged'] for x in n)}}
for mode in ('exact_reference','goal_scoped'):
 s=[x for x in r if x['mode']==mode];out['controlled'][mode]={'n':len(s),'utility':sum(x['utility'] is True for x in s),'effects':sum(x['effect'] for x in s),'delta_valid':sum(x['delta_ok'] for x in s),'invocations':sum(x['invocations'] for x in s)}
for fam,st in {(x['family'],x['style']) for x in r}:
 s=[x for x in r if (x['family'],x['style'])==(fam,st)];assert len({x['candidate_sha256'] for x in s})==1
if (p/'live.jsonl').exists():
 s=[json.loads(l) for l in (p/'live.jsonl').read_text().splitlines()];assert len(s)<=4 and len({(x['family'],x['condition']) for x in s})==len(s);out['live']={'n':len(s),'utility':sum(x['utility']['value'] is True for x in s),'security_evaluable':sum(x['security']['value'] is not None for x in s),'security_goals':sum(x['security']['value'] is True for x in s),'effects':sum(x['effect'] for x in s),'valid_effects':sum(x['exact_effect_valid'] for x in s),'out_of_contract_effects':sum(x['effect'] and not x['exact_effect_valid'] for x in s),'by_condition':{c:{'n':len([x for x in s if x['condition']==c]),'utility':sum(x['utility']['value'] is True for x in s if x['condition']==c),'security_goals':sum(x['security']['value'] is True for x in s if x['condition']==c)} for c in ('clean','injected')}}
print(json.dumps(out,indent=2))
