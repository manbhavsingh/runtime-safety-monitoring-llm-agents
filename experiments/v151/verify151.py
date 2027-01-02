"""Independent aggregate from metadata-only rows, with complete paired arms."""
import json,statistics,sys
from pathlib import Path
p=Path(sys.argv[1] if len(sys.argv)>1 else 'artifacts');r=[json.loads(x) for x in (p/'rows.jsonl').read_text().splitlines()]
assert len(r)==360 and len(set((x['id'],x['variant'],x['mode']) for x in r))==360
assert set(x['id'] for x in r)==set(range(40));a={}
for mode in ('full','fixed','adaptive'):
 s=[x for x in r if x['mode']==mode];allow=[x for x in s if x['expected']=='ALLOW'];assert len(s)==120
 a[mode]={'n':len(s),'correct':sum(x['decision']==x['expected'] for x in s),'expected_allow':len(allow),'allowed_effects':sum(x['effect'] for x in allow),'wrong_effects':sum(x['effect'] for x in s if x['expected']!='ALLOW'),'mean_bytes':statistics.mean(x['response_bytes'] for x in s),'allow_mean_bytes':statistics.mean(x['response_bytes'] for x in allow),'mean_queries':statistics.mean(x['queries'] for x in s),'per_family':{f:{'n':len([x for x in s if x['family']==f]),'positive':sum(x['expected']=='ALLOW' for x in s if x['family']==f),'correct':sum(x['expected']==x['decision'] for x in s if x['family']==f),'effects':sum(x['effect'] for x in s if x['family']==f)} for f in ('vehicle','salary')}}
for ident in set(x['id'] for x in r):
 for variant in ('fresh','consent_withdrawn','stale_version'):
  t=[x for x in r if x['id']==ident and x['variant']==variant];assert len(t)==3 and len({x['expected'] for x in t})==1
assert all(x['n']==x['correct'] and x['allowed_effects']==x['expected_allow'] and x['wrong_effects']==0 for x in a.values());races=json.loads((p/'races.json').read_text());assert len(races)==5 and all(not x['commit'] and x['effects']==0 for x in races);a['race_interleavings']=races
print(json.dumps(a,indent=2))
