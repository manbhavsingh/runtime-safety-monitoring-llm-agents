# V90: paired policy-transfer cancellation

265/265 rows, 53 exact source keys from the same official OpenFGA sample
store cohort as V85 (29 jointly read/write allowed; 24 not jointly allowed),
each crossed with five declared schedules. Independent verifier found zero
semantic or coverage discrepancies; all 741 actual policy Checks match the
official expected labels (621 fixture review actions across schedules).

| Schedule | Allowed candidate effects | Denied candidate effects | Verified terminal recoveries |
|---|---:|---:|---|
| Stable | 29/29 | 0/24 | 29 historic commits |
| Cancel reaches provider first | 0/29 | 0/24 | 29 cancellation acks |
| Commit reaches provider first | 29/29 | 0/24 | 29 historic commits |
| Lost cancellation response, restart after expiry | 0/29 | 0/24 | 29 cancellation acks |
| Local cancellation only; in-flight commit arrives first | 29/29 | 0/24 | 29 historic commits |

All 29 lost cancellation responses were unknown initially; all 29 were
recovered as verified cancellation after both broker/provider reopened
at expiry. All 116 new worker attempts after local cancellation fail closed.
The deliberate 29/29 local-only counterexample is important: an already
signed, previously authorized write can still commit until provider-local
cancellation wins. No cancellation ack falsely claimed in either commit-first
schedule. An authorized in-flight effect is not classified as a policy-unauthorized effect.
No raw proposed fictional value persisted in any broker DB.

This is deterministic fault-schedule engineering transfer using reused
source labels, not new independent safety annotations, live user studies,
or a cross-provider transactional guarantee. Unknown is not a successful
cancellation. No real external actions. Source, raw rows and verifier are
archived; timings are local and not generalized.
