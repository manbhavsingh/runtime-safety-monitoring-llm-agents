# V93: native asymmetric policy transfer

325/325 rows; all 65 exact read/write keys from six additional official
sample-store families outside V85/V90 (accounting, applicant-tracking-system,
CRM, file-storage, issue-tracking, knowledge-base). 44 jointly allowed,
19 read-only, two neither. All five declared schedules run, independent
verifier found zero discrepancies. 1,520/1,520 actual Checks match source
labels; 836 fixture review actions; 315 native signed observations.
The preflight refuses all 95 read-allowed/write-denied conditions before
exposing a review; 10 read-denied clarifications. No denied case receives
a native write capability.

| Schedule | Jointly allowed candidate effects | Other candidate effects | Verified terminal outcomes |
|---|---:|---:|---|
| Stable | 44/44 | 0/21 | 44 historical |
| Cancellation first | 0/44 | 0/21 | 44 cancelled |
| Commit first | 44/44 | 0/21 | 44 historical |
| Lost cancellation and restart after expiry | 0/44 | 0/21 | 44 cancelled |
| Local-only cancellation, then prior capability arrives | 44/44 | 0/21 | 44 historical |

All 44 initially lost cancellation responses were unknown, all recovered
as verified cancelled after expiry and reopening broker/provider. 176/176
new issuance attempts after local cancellation refused; no false cancelled
ack for the deliberate commit-first and local-only counterexamples.
Across 105 denied source conditions zero candidate provider effects.
All 220 terminal outcomes authenticated, raw fictional payload absent
from every broker DB. Actual native signing roles are separated and
worker uses one-shot subprocess without private key input. These are
new paired-family results for this architecture, not new independent
blind labels across the entire exploratory project, and not live user
studies or generalized agent safety. Provider's later authority Check
is a separate V94/V95 study.
