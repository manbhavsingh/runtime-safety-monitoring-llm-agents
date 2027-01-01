# V84: unify signed observed state and explicit asynchronous handoff

Current V83 proves the provider revision comes from an authorized
signed read, but the direct V75 worker still needs an active actor task.
V77 proves explicit closed-actor handoff, but its observed revision is
a fixture. Unify them without weakening either boundary: actual
can_view acquisition of exact resource, signed source observation,
lease-bounded durable fact with exact receipt proof, full host plan
and effect preview including observation, signed local dispatch intent,
and a separately reviewed durable handoff that includes the exact
observation witness. A closed actor can never reopen; protected worker
restarts, verifies exact witness/source/registry/current policy/epoch,
and sends one conditional provider effect. Cancellation/expiry, cross
target, revoked read, changed provider version and lost response
conditions remain fail closed or reconcile read-only. No manual observed
revision fallback, no implicit compound consent; V82 separate variant
preserved. New domains for provider binding, delivery and observation
review must keep older incompatible broker from retrieving signed
intent. Actual fixture tests and simple runnable demo, no real service.
