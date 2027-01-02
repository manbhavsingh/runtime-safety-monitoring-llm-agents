# V88: provider-received cancellation fence

V84 bounds local cancellation and authorization rechecks before dispatch,
but cannot recall an already-sent signed capability. Test a cooperative
fictional provider protocol: a separate exact signed cancellation request
can be registered inside the same provider-local SQLite transaction domain
as commit. The provider must serialize cancellation and effect for the
same immutable operation ID and ticket digest. Cancel before commit
creates a durable, domain-separated signed acknowledgement/tombstone
without changing document state; exact retry/lookup returns cancellation.
Commit before cancel returns the original verified historical commit
receipt, never a statement that the effect was cancelled. Any conflict,
invalid signature, altered identity/ticket, malformed envelope, old
provider version or tampered state fails closed or unknown. An absent
status is unknown. A lost cancellation response can be reconciled with
a separate read-only exact lookup; repeated cancellation is idempotent.

This is a fictional cooperative provider with protected key/database,
not distributed atomic revocation. An acknowledgement before commit is
a provider-local no-effect fence; local cancellation alone or a lost
unreconciled response remains uncertain. There is no guarantee before
provider receipt, against rollback/compromise or when a real service
does not implement this protocol. Keep V74/V84 evidence unchanged.

Focused tests: cancel-first, commit-first, exact lookup/retry, conflicts
and bad signatures, clock/expiry, lost cancellation response, repeated
restart, concurrent race (each operation has exactly one durable
terminal state and appropriate version), legacy provider refuses a V88
database and vice versa. No model, credentials or real external effects.
