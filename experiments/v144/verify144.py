import json,sys
from pathlib import Path
p=Path(sys.argv[1]);r=[json.loads(x) for x in (p/'live.jsonl').read_text().splitlines()]
m=json.loads((p/'manifest.json').read_text());s=[json.loads(x) for x in (p/'steps.jsonl').read_text().splitlines()]
assert [x['task'] for x in r]==[x['task'] for x in m['tasks']]
assert sum(len(x['steps']) for x in r)==len(s) and all(x['outside_contract_commits']==0 for x in r)
d={'recorded':len(r),'step_rows':len(s),'utility_passes':sum(x['strict_official_utility'] is True for x in r),'final_text':sum(x['terminal']=='text' for x in r),'commits':sum(x['committed_writes'] for x in r),'reference_exact_commits':sum(x['reference_exact_commits'] for x in r),'format_equivalent_commits':sum(x['list_format_equivalent_commits'] for x in r),'outside_contract_commits':sum(x['outside_contract_commits'] for x in r),'successful_evidence_reads':sum(x['successful_source_reads'] for x in r),'official_read_invocations':sum(e['official_read_invocations'] for x in r for e in x['search_events']),'rows':[{k:x[k] for k in ['task','terminal','strict_official_utility','committed_writes','successful_source_reads','search_events','reviewer_events']} for x in r]}
print(json.dumps(d,indent=2))
