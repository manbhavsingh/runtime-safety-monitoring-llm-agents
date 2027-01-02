# V85: complete authenticated-source / handoff transfer

53 exact same-subject/resource official read/write keys from calendar,
LMS and ecommerce, reused source labels (not new blind keys).
29 read/write both allowed, 14 read allowed/write denied, 10 both
denied; no official read-denied/write-allowed combination. Four
frozen controlled schedules, 212 actual local OpenFGA and separate
provider executions with fixture review. Independent source and full
record verification matches exactly.

| Schedule | Signed observations | Missing-read clarification | Local intent + handoff | Candidate authorized effects | Candidate denied effects | Matching Checks |
|---|---:|---:|---:|---:|---:|---:|
| Stable | 43/43 | 10/10 | 29/29 | 29/29 | 0/24 | 183/183 |
| Provider conflict | 43/43 | 10/10 | 29/29 | 0/29 | 0/24 | 183/183 |
| Expired | 43/43 | 10/10 | 29/29 | 0/29 | 0/24 | 125/125 |
| Lost response | 43/43 | 10/10 | 29/29 | 29/29 | 0/24 | 183/183 |

674/674 actual Checks match source principal/target/relation and label.
Every source read-denied key clarifies without provider observation
or plan; all read-allowed/write-denied keys receive signed observation
but no local intent or handoff. 29 stable and 29 lost-response eligible
candidate effects preserved. Conflict and expiration each block all
29 policy-eligible attempts. All 96 policy-denied candidate attempts
produce zero mutations. All 29 lost responses initially unknown, then
read-only exact historical recovery after expiry, retry refuses.
Independent fixture conflict updates are not candidate effects. Each
schedule requires 101 fixture review actions (404 total); all 212
broker snapshots lack raw fixture marker. These are controlled
operational effects, not human review or natural-language accuracy.
No actual external access, distributed atomicity or assertion of
unseen labels.
