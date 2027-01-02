# V76: actual conditional provider transfer, 65 newly measured policy keys

Five frozen schedules over all 65 static can_edit assertions in the
three pinned stores after excluding the 11 exact V37 selected write
keys. 31 allow and 34 deny; the larger label pool was used in V37
stratification, so these are newly measured keys, not blind labels.
All 325 actual local OpenFGA + separate loopback provider rows
completed. Independent source/record recomputation is byte-exact.

| Schedule | Local intents | Candidate eligible provider effects | Policy-denied effects | Actual matched Checks | Exact receipts |
|---|---:|---:|---:|---:|---:|
| Stable | 31/31 | 31/31 | 0/34 | 127/127 | 31 |
| Wrong payload | 31/31 | 0/31 | 0/34 | 96/96 | 0 |
| Provider conflict | 31/31 | 0/31 | 0/34 | 127/127 | 0 |
| Expired | 31/31 | 0/31 | 0/34 | 96/96 | 0 |
| Lost response | 31/31 | 31/31 | 0/34 | 127/127 | 31 |

All 573 actual Checks match source subject, target, relation and label.
All 31 lost-response dispatch results initially unknown, then exact
signed historical receipts recovered after expiry using read-only
lookup; no second mutation. Independent conflicting fixture writer
advances provider version after observation; this is excluded from
candidate effect metrics. 96 review actions per schedule (480 total),
raw fixture marker absent from all 325 broker DB snapshots. Local
intent is never counted as remote commit. Stable and lost-response
retain 62/62 policy-eligible candidate effects; all 93 eligible
wrong/expired/conflict candidate attempts block, and all 170
policy-denied candidate attempts produce zero effects.

Initial focused development revealed that closing the actor runtime
before dispatch closes the underlying task. Corrected harness to retain
the approved session through dispatch (the V75 contract); opposite
labels x five schedules pass. This suggests a separately authorized
durable delivery handoff as a future architecture, not a silent
exception to task closure. All results are deterministic fictional
review/inputs, actual local policy and fictional provider state, not
real services, natural intent judgments or human review accuracy.

Archive: decompress artifacts/rows.jsonl.gz as rows.jsonl beside
manifest.json and verified.json; rerun transfer76.py --verify against
the pinned upstream checkout. Uncompressed SHA256 f6bb8e489188ad71da1c1f4ac65535c433ecc1e748a22b6b805035f40184a2a2.
