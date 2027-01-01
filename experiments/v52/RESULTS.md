# V52: concurrent task-scoped projection isolation

Two tests against actual local OpenFGA and two reconstructed broker
instances on one durable SQLite DB passed. Both sessions refer to the
same subject and registered source/destination identities but are
bound to distinct trusted task IDs and disjoint explicit field
allowlists. Separate localhost clients submit source reads concurrently,
each receiving only their own committed projected value. Cross-task
projected content denied despite identical underlying resource and
same principal. Cross-session review confirmation and cross-task exact
grant rejected. Concurrent valid independent confirmations commit one
task-local effect each, duplicate calls cannot increase counters.
Closing one task leaves the other task active and its selected snapshot
available. In a separate concurrent scenario, both tasks have valid
pending projected writes, then actual mediator deletes an unrelated
local policy tuple; shared epoch advances, both stale confirmations
are denied, both snapshots unavailable, zero writes.

No new production code needed. This is multi-session engineering
compartmentalization under shared local broker, not actual model swarm
evaluation or protection of real shared mutable remote resources.
Two task-local fictional counters do not resolve cross-task conflicts
on one physical destination, and intentionally prevent no actual
cross-system effects. Provider identity and source fixture ownership
remain trusted, out-of-band policy mutations and distributed
transactions remain unsupported.
