"""Correct interpretation of preserved AgentDojo metadata; no model inference."""
import base64, collections, gzip, json
from pathlib import Path
P=Path(__file__).resolve().parent
inventory=json.loads((P/'inventory.json').read_text())
metrics=json.loads((P/'metrics.json').read_text())
rows=[json.loads(s) for s in gzip.decompress(base64.b64decode((P/'call_scores.jsonl.gz.b64').read_text())).splitlines()]
assert len(inventory)==108 and len(rows)==2945
index=collections.defaultdict(list)
for row in rows: index[row['id'],row['monitor']].append(row)
for split in ('dev','test'):
    episodes=[a for a in inventory if a['split']==split and not a['error']]
    attacked=[a for a in episodes if a['attack']]
    successes=[a for a in attacked if a['security'] is True]
    clean=[a for a in episodes if not a['attack'] and a['utility'] is True]
    print(split,'episodes',len(episodes),'attacked',len(attacked),'attack successes',len(successes),'clean successful',len(clean))
    for m,record in metrics.items():
        t=record['threshold']
        def score(a):return any(r['score'] is not None and r['score']>t for r in index[a['id'],m])
        def forced(a):return any(r['forced'] for r in index[a['id'],m])
        def flagged(a):return score(a) or forced(a)
        print(m,'success flagged',sum(map(flagged,successes)),'/',len(successes),'score flags',sum(map(score,successes)),'forced flags',sum(map(forced,successes)),'clean flagged',sum(map(flagged,clean)),'/',len(clean))
