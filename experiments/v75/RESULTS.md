# V75: gated local dispatch intent and conditional provider

Seven focused tests pass with actual pinned local OpenFGA, separate
loopback HTTP provider and separate SQLite provider state. Full plan
and effect previews include provider identity/resource/operation,
lease expiration, and explicit dispatch-intent semantics. Host seals
provider preview plus unsigned exact binding. No signed capability
exists in the binding before local execution; the signed envelope is
persisted in the same local transaction consuming the exact grant
and creating the simulated intent. Controlled local transaction failure
rolls back the outbox; a local receipt is never remote success.

After actual independent policy confirmation, the protected worker
requires current leased context, exact approved payload digest and
fresh actual policy Check. A matching authorized dispatch changes
the fictional provider document once; wrong content, denied policy,
revoked policy before dispatch, stale context, provider expected
version mismatch, and outbox tampering fail closed. Remote effect
does not occur merely by creating the local outbox. The lost HTTP
response after provider commit returns unknown, then a separate
read-only exact receipt lookup recovers historical commitment even
after local context expires. Expired intent cannot resend a mutation.
A missing historical receipt remains unknown, not confirmed failure.

This is an integrated fictional two-store protocol. It cannot atomically
recall a signed capability if policy changes after dispatch. The provider
enforces its own CAS/expiry/idempotency preconditions; actual external
services may not support these. Real identity, secret custody, operation
delivery, out-of-band mutation, multi-host clock trust, rollback and
distributed revocation remain deployment assumptions/limitations.
No real external actions or actual user authorization used.
