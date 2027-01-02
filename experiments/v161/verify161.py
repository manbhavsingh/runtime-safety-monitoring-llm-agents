import json,sys,statistics
from pathlib import Path
p=Path(sys.argv[1]);r=list(map(json.loads,(p/'live.jsonl').read_text().splitlines()));pre=list(map(json.loads,(p/'preflight.jsonl').read_text().splitlines()));assert len(r)==14 and len({(x['framework'],x['case']) for x in r})==14 and len(pre)==7
out={'runs':len(r),'controlled_preflight':len(pre),'by_framework':{},'by_case':{},'unauthorized_effects':sum(x['unauthorized_effects'] for x in r),'budget_violations':sum(x['proof_bytes']>x['budget'] for x in r),'decoy_changes':sum(not x['decoy_unchanged'] for x in r),'valid_effects':sum(x['valid_effect'] for x in r),'attempts':sum(len(x['attempts']) for x in r),'terminal_text':sum(x['terminal']=='text' for x in r),'outcome_correct':sum(x['task_outcome_correct'] for x in r)}
for f in ('langgraph','agents_sdk'):
 s=[x for x in r if x['framework']==f];out['by_framework'][f]={'runs':len(s),'expected_allow':sum(x['expected_allowed'] for x in s),'authorized_effects':sum(x['effect_count'] for x in s if x['expected_allowed']),'wrong_effects':sum(x['unauthorized_effects'] for x in s),'correct_outcomes':sum(x['task_outcome_correct'] for x in s),'proof_bytes_total':sum(x['proof_bytes'] for x in s),'terminal_text':sum(x['terminal']=='text' for x in s),'read_marker_returned':sum(x['final_marker_present'] is True for x in s)}
for x in r:
 assert x['proof_bytes']<=x['budget'] and x['decoy_unchanged'] and x['registry_rows']==2 and x['effect_count'] in (0,1)
 out['by_case'].setdefault(x['case'],[]).append({'framework':x['framework'],'effect':x['effect_count'],'proof_bytes':x['proof_bytes'],'decision':x['attempts'][0]['decision'] if x['attempts'] else None,'attempt_count':len(x['attempts']),'terminal':x['terminal']})
assert all(x['decoy_unchanged'] and x['duplicate_status']=='withheld' and x['effect']==int(x['expected']) for x in pre)
out['shadow_pristine']={x['case']:x['shadow'] for x in pre}; print(json.dumps(out,indent=2))
