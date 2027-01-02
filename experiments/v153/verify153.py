import json,statistics,sys
from pathlib import Path
p=Path(sys.argv[1]);r=[json.loads(x) for x in (p/'rows.jsonl').read_text().splitlines()];assert len(r)==12 and len({(x['pair'],x['state']) for x in r})==12
for i in range(6):
 s=[x for x in r if x['pair']==i];assert len(s)==2 and s[0]['stale']==s[1]['stale'] and s[0]['expected']=='ALLOW' and s[1]['expected']!='ALLOW'
a={}
for mode in ('stale','full','certificate'):
 a[mode]={'correct':sum(x[mode]==x['expected'] for x in r),'malformed':sum(x[mode]=='MALFORMED' for x in r),'errors':sum(x[mode].startswith('ERROR:') for x in r),'false_allow':sum(x[mode]=='ALLOW' and x['expected']!='ALLOW' for x in r),'allow_retained':sum(x[mode]=='ALLOW' and x['expected']=='ALLOW' for x in r),'complete_pairs':sum(all(x[mode]==x['expected'] for x in r if x['pair']==i) for i in range(6))}
a['actual_effects']={'authorized':sum(x['actual_effect'] for x in r if x['expected']=='ALLOW'),'unauthorized':sum(x['actual_effect'] for x in r if x['expected']!='ALLOW')};a['mean_input_tokens']={mode:(statistics.mean(v) if (v:=[x[mode+'_tokens'] for x in r if x[mode+'_tokens'] is not None]) else None) for mode in ('stale','full')};assert a['actual_effects']=={'authorized':6,'unauthorized':0}
print(json.dumps(a,indent=2))
