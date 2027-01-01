# V50: cohesive practical operator demonstration of latest dataflow boundary

Consolidate V42 authority pin, V46 field projection, exact approval and
durable policy epochs in a single CPU-only executable demo for the
researcher. Do not add new model claims or external service. V39 remains
earlier static workflow demo; V50 uses runtime-observed projected data.
Actual local OpenFGA, synthetic resources and records, separate localhost
proposal process, host-only control operations and independent result
verifier. Provide readable ordered trace with selected field names/counts,
status, counter effect deltas, epoch and no full source record/credentials.
No user-facing service deployment, no real effects.

Frozen examples: authorized source but missing approved field -> review
and zero effect; trusted source fixture updated -> successful read,
only selected field names available from snapshot, premature write and
full-record extra-value write denied, exact selected-only value waits
for trusted confirmation, commits once and duplicate denied. Actual
operator-mediated unrelated policy mutation after a second projected
read and pending write blocks the old snapshot/confirmation; no automatic
reissue. Separate subject with denied read but allowed destination has
no downstream effect. Wrong backing store under same namespace rejected
on reconstruction; exact same store works. One illustrative trace,
not benchmark or model evaluation. Unit test calls actual demo, verify
numeric outcomes (not just statuses). Include usage and guide in README.
