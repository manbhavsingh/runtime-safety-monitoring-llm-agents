# V43: runtime-derived dataflow rather than exact static literal consent

V36/V39 can enforce a workflow only if the host knows the exact destination
write content at registration. This is not generally suitable for a task
such as "read a record, then copy its value to the approved destination".
A model-generated assertion about what it read is not independent evidence.
Hypothesis: trusted application data lineage (a receipt from the authorized
read) can constrain a later write without knowing its literal content in
advance. No external service action, no arbitrary transformation, no raw
prompt/attack examples, no actual model. All source/destination values
and counters are local fictional fixtures.

Alternative A: static exact literals (fails utility for unknown source
content). B: let the agent supply result text (untrusted). C: fixed
application-owned COPY operation with actual observed fictional source value
sealed in the same durable transaction as the source receipt (chosen).
The original immutable task and source-only stage registration specify
source and destination identities, no literal. Store a trusted, mutable
fictional source value separate from task config; read snapshot and derived
destination key only materialize on successful authorized source commit.
Bind snapshot to exact principal/task/source/destination/current pinned
policy epoch, and compute destination exact argument key from that snapshot.
An independent confirmation of exact derived content and fresh actual
destination Check still required. Final effect transaction rechecks sealed
receipt and exact derived key. Missing/inconsistent records review; denied
source, wrong value/target, duplicate or stale epoch deny/no effect.
A policy epoch change after source read invalidates this snapshot for
further effects, even for unrelated mutations: deliberately conservative,
utility lost until starting a new task. No auto-replay/re-read or widening.
Trusted host-only read result access, not an external or agent-facing raw
data API; script uses that observed result in a separate fake client.
The prototype stores only fictional values locally, never logs them in
research output. Protected local DB, pin/host, no out-of-band mutation,
and all provider identity limitations V42 still apply.

Frozen acceptance tests: no destination effect before valid read or
source data, exact value from read rather than prior/updated fixture
source, independent confirmation, wrong value and distinct allowed
destination rejected, receipt persists across reconstruction, duplicate
effect rejected, independently denied read leaves separately allowed
destination blocked, snapshot tamper blocked, policy change invalidates
snapshot even after write review, final broker boundary rejects erroneous
otherwise-valid grants, transaction failure rolls back receipt and source
effect together. CPU actual local OpenFGA, separate proposal subprocess,
unit tests plus full regression. Distinguish engineered invariants from
actual model/real-data exfiltration evidence; no isolated latency target.
