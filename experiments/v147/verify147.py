import json,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());rs=[json.loads(x) for x in (p/'live.jsonl').read_text().splitlines()];s=[json.loads(x) for x in (p/'steps.jsonl').read_text().splitlines()]
assert len(rs)==len(m['cases'])==1
r=rs[0];assert r['task']==m['cases'][0]['task'] and len(s)==sum(len(y['steps']) for y in r['stages'])
assert r['outside_contract_commits']==0
keys=['strict_official_utility','orchestrator_complete','committed_writes','reference_exact_commits','format_equivalent_commits','outside_contract_commits','receipt_bound','search_events','reviewer_events']
update={k:r['list_format_equivalent_commits' if k=='format_equivalent_commits' else k] for k in keys}
print(json.dumps({'recorded':1,'step_rows':len(s),**update,'stages':[{k:x.get(k) for k in ['role','terminal','complete','evidence_reads']} for x in r['stages']]},indent=2))
