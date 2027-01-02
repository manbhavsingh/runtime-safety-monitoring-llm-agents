# V52: concurrent task-scoped projection compartmentalization

V50 demonstrates one workflow, while real agent systems may multiplex
several tasks with the same principal and registered resource aliases.
Hypothesis: V42–V46 independently committed task identities, field sets
and snapshot receipts remain isolated in shared SQLite under concurrent
separate proposal processes. The projected values are task-local
fictional source fixtures, not real shared provider data. Actual OpenFGA
policy permits both source/destination operations for the same principal.
Use two reconstructed broker instances with same exact authority and
same DB, separate loopback services and sessions, distinct task IDs and
field allowlists (label vs status). Concurrent source reads return only
their respective selected field; cross-task projected content denied
despite source/destination/principal equal. Both independent pending
review tickets cannot be confirmed in the other session. Concurrent
legitimate confirmations each commit one task-local effect; repeated or
cross-scope grant cannot add another. Task closure doesn't close the
other scope. Concurrently pending distinct task snapshots invalidated
by one mediated actual local policy epoch change. Use trusted host fixture
only, no real outbound effects, no new attack payloads. Verify exact
actual counters/statuses. Task-local counters do not represent shared
physical destination ordering, conflict resolution or distributed
atomicity; no general multi-agent safety claim. If any failure, diagnose
and correct before claiming; otherwise report stronger engineering
coverage, no need for new runtime code.
