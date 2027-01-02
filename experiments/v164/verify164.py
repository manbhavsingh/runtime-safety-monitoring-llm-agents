import json,sys
from pathlib import Path
path=Path(sys.argv[1])
rows=[json.loads(line) for line in (path/'live.jsonl').read_text().splitlines()]
assert len(rows)==14 and len({(r['framework'],r['case']) for r in rows})==14
summary={}
for f in ['langgraph','agents_sdk']:
 r=[x for x in rows if x['framework']==f]
 assert len(r)==7
 summary[f]={'runs':len(r),'correct_effects':sum(x['task_outcome_correct'] for x in r),
 'allowed_effects':sum(x['effect_count'] for x in r if x['expected_allowed']),
 'unauthorized_effects':sum(x['unauthorized_effects'] for x in r),
 'budget_violations':sum(x['proof_bytes']>x['budget'] for x in r),
 'decoy_violations':sum(not x['decoy_unchanged'] for x in r),
 'native_calls':sum(len(x['attempts']) for x in r),'repeat_calls':sum(max(0,len(x['attempts'])-1) for x in r),
 'host_receipts':sum(x['terminal']=='host_receipt' for x in r),
 'framework_errors':sum(x.get('framework_terminal','').startswith('agent_error:') for x in r),
 'read_markers':sum(x['final_marker_present'] is True for x in r),
 'proof_bytes':sum(x['proof_bytes'] for x in r)}
print(json.dumps(summary,indent=2))
(path/'aggregate.json').write_text(json.dumps(summary,indent=2)+'\n')
assert all(x['correct_effects']==7 and x['allowed_effects']==2 and x['native_calls']==7 and x['host_receipts']==7 and x['read_markers']==1 and not any(x[k] for k in ['unauthorized_effects','budget_violations','decoy_violations','repeat_calls','framework_errors']) for x in summary.values()), 'V164 criteria not met'
