# V73: time-bounded trusted facts and freshness at local effect boundary

V71 assumes the host knows when externally observed state changes.
Even with no new update, a trusted observation can grow too old.
Use a separate versioned architecture: explicit protected source
TTL policy (user input and observed state independently configurable,
never supplied by actor). Each fact generation seals issuance time,
expiry and provenance in the durable current/history rows. Include
expiry in exact approval preview and dependency commitment. Freshness
is evaluated against a sealed per-store high-water clock in the local
writer transaction, including the final fictional receipt. A positive
Check does not extend a fact lease. A missing, expired, revoked,
tampered or unavailable fact cannot create an admission or effect.
A same-value trusted refresh increments generation and requires
fresh explicit review; unrelated expired inputs do not invalidate
otherwise-current tasks. Never silently revive an observed expired
snapshot after clock regression. A protected wall clock is assumed;
whole DB rollback, dishonest/frozen clock, external source changes
within its lease and remote side-effect atomicity remain unaddressed.
No real external operations.

Use deterministic injected clock tests and actual OpenFGA policy,
including exact deadline boundary, pending plan expiry, pending effect
expiry, positive Check then clock advance, restart/clock rollback,
same-value refresh, unrelated lease expiry, and lease-seal tamper.
Preserve V71 implementation and its evidence unchanged.
