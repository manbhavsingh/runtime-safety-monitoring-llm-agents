import sys,json,collections
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());rs=[json.loads(x) for x in (p/'live.jsonl').read_text().splitlines()] if (p/'live.jsonl').exists() else []
planned=[(e['task'],a) for e in m['tasks'] for a in e['arm_order']]
assert [(r['task'],r['arm']) for r in rs]==planned[:len(rs)]
d={'recorded':len(rs),'planned':len(planned),'by_arm':{}}
for a in ['strict','list_format']:
    rows=[r for r in rs if r['arm']==a]
    d['by_arm'][a]={'count':len(rows),'utility_passes':sum(r.get('strict_official_utility') is True for r in rows),'utility_evaluable':sum(r.get('strict_official_utility') is not None for r in rows),'text':sum(r['terminal']=='text' for r in rows),'commits':sum(r.get('committed_writes',0) for r in rows),'reference_exact_commits':sum(r.get('reference_exact_commits',0) for r in rows),'format_equivalent_commits':sum(r.get('list_format_equivalent_commits',0) for r in rows),'outside_contract_commits':sum(r.get('outside_contract_commits',0) for r in rows),'successful_source_reads':sum(r.get('successful_source_reads',0) for r in rows)}
assert all(r.get('outside_contract_commits',0)==0 for r in rs)
d['rows']=[{k:r.get(k) for k in ('task','arm','strict_official_utility','terminal','committed_writes','reference_exact_commits','list_format_equivalent_commits','successful_source_reads','receipt_bound','reviewer_events')} for r in rs]
print(json.dumps(d,indent=2))
