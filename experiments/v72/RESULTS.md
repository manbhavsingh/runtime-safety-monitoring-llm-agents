# V72: selective trusted-context generation workload

80 schedules, eight per each of the same ten official V67 policy keys
(6 allow, 4 deny); synthetic structured fact values, explicit fixture
review, actual pinned local OpenFGA policy checks and local fictional
receipts. Exact independent recomputation of source mapping and all
stored records matches the result artifact byte-for-byte.

| Schedule | Authorized receipt | Denied receipt | Stale refused | Review actions |
|---|---:|---:|---:|---:|
| Stable | 6/6 | 0/4 | n/a | 16 |
| Unrelated fact | 6/6 | 0/4 | n/a | 16 |
| Other principal same key | 6/6 | 0/4 | n/a | 16 |
| Pending plan change | 6/6 fresh | 0/4 | 10/10 | 26 |
| Prior to runtime proposal | 6/6 fresh | 0/4 | 10/10 | 26 |
| Pending effect change | 6/6 fresh | 0/4 | 10/10 | 32 |
| ABA | 6/6 fresh | 0/4 | 10/10 | 26 |
| Revocation and restore | 6/6 fresh | 0/4 | 10/10 | 26 |

All 50 stale attempts refuse and yield zero stale receipts. All ten
revocations yield clarification for the missing input without a ticket
or additional Check; all eight schedules retain all six eligible
receipts after required review and produce zero denied receipts.
138/138 actual Checks match official subject, target, relation and
label, with exact expected sequence. An unchanged unrelated context
does not cause additional review in this fixture. Re-review incurs
10–16 additional review actions per relevant-change schedule versus
stable; without new review, six eligible effects per changed schedule
are lost. No model inference, independent new policy keys, actual
human review accuracy, or remote operation is measured here.
