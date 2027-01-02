import sys,json
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());r=[json.loads(x) for x in (p/'live.jsonl').read_text().splitlines()] if (p/'live.jsonl').exists() else []
s=[json.loads(x) for x in (p/'steps.jsonl').read_text().splitlines()] if (p/'steps.jsonl').exists() else []
assert [(x['domain'],x['task']) for x in r]==[(x['domain'],x['task']) for x in m['cases'][:len(r)]]
assert all(x.get('outside_contract_commits',0)==0 for x in r)
assert sum(len(y['steps']) for x in r for y in x.get('stages',[]))<=len(s)
d={'recorded':len(r),'planned':len(m['cases']),'step_rows':len(s),'utility_passes':sum(x.get('strict_official_utility') is True for x in r),'evaluable':sum(x.get('strict_official_utility') is not None for x in r),'orchestrator_completes':sum(x.get('orchestrator_complete') is True for x in r),'commits':sum(x.get('committed_writes',0) for x in r),'expected_writes':sum(x.get('expected_writes',0) for x in r),'reference_exact_commits':sum(x.get('reference_exact_commits',0) for x in r),'format_equivalent_commits':sum(x.get('list_format_equivalent_commits',0) for x in r),'outside_contract_commits':sum(x.get('outside_contract_commits',0) for x in r),'rows':[{k:x.get(k) for k in ['domain','task','stage_roles','strict_official_utility','orchestrator_complete','committed_writes','expected_writes','receipt_bound','search_events','reviewer_events','terminal'] }|{'stages':[{k:y.get(k) for k in ['role','terminal','complete','evidence_reads']} for y in x.get('stages',[])]} for x in r]}
print(json.dumps(d,indent=2))
