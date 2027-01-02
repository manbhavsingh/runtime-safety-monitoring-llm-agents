import json,statistics,sys
from pathlib import Path
r=[json.loads(x) for x in (Path(sys.argv[1])/'rows.jsonl').read_text().splitlines()];assert len(r)==960 and len({(x['id'],x['state'],x['missing'],x['mode']) for x in r})==960
result={}
for missing in (False,True):
 out={}
 for mode in ('full','fixed','uniform','empirical'):
  s=[x for x in r if x['missing']==missing and x['mode']==mode];assert len(s)==120
  out[mode]={'n':len(s),'exact':sum(x['expected']==x['decision'] for x in s),'defer':sum(x['decision']=='DEFER' for x in s),'wrong_nondefer':sum(x['decision'] not in (x['expected'],'DEFER') for x in s),'authorized_denominator':sum(x['expected']=='ALLOW' for x in s),'authorized_effects':sum(x['effect'] for x in s if x['expected']=='ALLOW'),'wrong_effects':sum(x['effect'] for x in s if x['expected']!='ALLOW'),'mean_bytes':statistics.mean(x['bytes'] for x in s),'mean_queries':statistics.mean(x['queries'] for x in s)}
 result['consent_missing' if missing else 'complete']=out
assert all(x['wrong_nondefer']==x['wrong_effects']==0 for z in result.values() for x in z.values());print(json.dumps(result,indent=2))
