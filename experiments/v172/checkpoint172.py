import gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1]);rows=[json.loads(x) for x in (p/'live.jsonl').read_text().splitlines()];steps=[json.loads(x) for x in (p/'live_steps.jsonl').read_text().splitlines()];ids={r['task'] for r in rows}
for r in rows:
 assert [{k:v for k,v in s.items() if k not in ('task','arm','step')} for s in steps if s['task']==r['task']]==r['records']
 print(r['task'],r['terminal'],r.get('assertions'),r.get('committed_scope_mutations'),len(r['records']))
for name,values in [('live_prefix.jsonl.gz',rows),('live_steps_prefix.jsonl.gz',[s for s in steps if s['task'] in ids])]:
 (p/name).write_bytes(gzip.compress((''.join(json.dumps(x,sort_keys=True)+'\n' for x in values)).encode(),mtime=0))
print('completed rows:',len(rows))
