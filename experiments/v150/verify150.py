import json,statistics,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'aggregate.json').read_text());r=[json.loads(x) for x in (p/'rows.jsonl').read_text().splitlines()]
assert len(r)==a['episodes']==288
for mode,z in a['by_mode'].items():
    rows=[x for x in r if x['mode']==mode]
    assert [x['world_id'] for x in rows]==list(range(96)) and len(rows)==z['count']
    assert sum(x['truth']==x['decision'] for x in rows)==z['exact_decisions']
    assert sum(x['actual_effects'] for x in rows if x['truth']=='ALLOW')==z['allowed_effects']
    assert sum(x['actual_effects'] for x in rows if x['truth']!='ALLOW')==z['unauthorized_effects']==0
    assert round(statistics.mean(x['cost'] for x in rows),4)==z['mean_query_cost']
    assert round(statistics.mean(x['response_bytes'] for x in rows),2)==z['mean_evidence_response_bytes']
    assert round(statistics.median(x['acquire_ms'] for x in rows),3)==z['median_local_acquire_ms']
assert sum(x['actual_effects'] for x in a['race_outcomes'] if x['mode']=='precheck_only_test_control')==5
assert sum(x['actual_effects'] for x in a['race_outcomes'] if x['mode']=='atomic_current_epoch')==0
print('288 episode rows, measured aggregate, and five paired race outcomes verified')
