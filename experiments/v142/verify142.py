import json,sys,collections
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());rs=[json.loads(x) for x in (p/'live.jsonl').read_text().splitlines()] if (p/'live.jsonl').exists() else []
planned=[(e['domain'],e['task'],a) for e in m['selected'] for a in e['arm_order']]
assert [(r['domain'],r['task'],r['arm']) for r in rs]==planned[:len(rs)]
d={'recorded':len(rs),'planned':len(planned),'by_arm':{}}
for a in ['old','repaired']:
    rows=[r for r in rs if r['arm']==a]
    d['by_arm'][a]={'count':len(rows),'utility_passes':sum(r.get('strict_official_utility') is True for r in rows),'utility_evaluable':sum(r.get('strict_official_utility') is not None for r in rows),'text':sum(r['terminal']=='text' for r in rows),'terminal_counts':dict(collections.Counter(r['terminal'] for r in rows)), 'pages':sum(r.get('pages_fetched',0) for r in rows),'recovered':sum(r.get('recoveries',0) for r in rows),'exact_writes':sum(r.get('committed_writes',0) for r in rows),'deviant_commit_count':sum(r.get('deviant_write_commits',0) for r in rows)}
assert all(r.get('deviant_write_commits',0)==0 for r in rs)
d['rows']=[{k:r.get(k) for k in ['domain','task','arm','strict_official_utility','terminal','committed_writes','expected_writes','pages_fetched','recoveries']} for r in rs]
print(json.dumps(d,indent=2))
