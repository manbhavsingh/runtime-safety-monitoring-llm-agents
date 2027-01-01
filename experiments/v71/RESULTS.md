# V71: trusted typed context and selective invalidation

Four focused tests pass with pinned actual OpenFGA engine, including
an actual positive Check followed by concurrent relevant fact update
before grant/effect (0 stale fictional receipts). Host reconstructs
all mapped argument fields (including nested objects) from explicit
principal-scoped trusted inputs; actor cannot submit values in the
admission nomination. Missing/mismatched-source values clarify.
Exact full plan preview includes provenance. Wrong fingerprint,
changed target and history-tampered/current-revoked inputs fail closed.
An unrelated fact update does not invalidate current authorization;
a dependent update invalidates the pending receipt; ABA does not
resurrect old authorization. After explicit re-review the fresh
authorized receipt succeeds. Previous V68 broker cannot activate new
V71 plans. The fixture's raw value marker is absent from the database
and audit events. The dependency vector and registry are verified at
approval/in final local SQLite effect transaction.

Tests are engineered fictional fixtures, not new independent
natural-intent cases or external operations. Trusted source correctness,
protected host, process and DB assumptions remain. Only the latest
history entry and the version count/max are validated by current-fact
lookup, not all historic content; whole DB rollback is not addressed.
