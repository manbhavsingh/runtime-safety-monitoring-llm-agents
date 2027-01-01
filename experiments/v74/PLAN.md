# V74: provider-side conditional fictional effect with signed receipt

Local SQLite receipt in V73 is not remote execution. Prototype a
separate loopback-only fictional document provider with its own durable
DB and protected host/provider shared key, modeling a service that
supports idempotency and optimistic concurrency. A trusted signed
commit envelope binds exact provider identity, operation, resource,
expected version, canonical payload digest, random unique operation ID
and absolute expiry. Provider verifies signature and strict types,
then atomically checks idempotency, current version and lease time
inside its own writer transaction before fictional state change and
a signed receipt. Same exact operation replay returns historical
receipt (not a new effect), conflicting same ID denies; request lost
after commit is recovered via exact signed envelope without reissuing
the effect. Provider's clock watermark prevents extending expired
leases on observed clock rollback; invalid envelope, unknown identity,
stale version, expiration, receipt tampering, and competing writers
must be tested. The actor has no endpoint credentials or signing key;
the local provider is fictional only, no real accounts or APIs.

This is a capability/precondition boundary, NOT yet integrated with a
V73 authenticated admission and OpenFGA. A separately planned adapter
must connect approved task/provenance and actual current policy to
issuance. No distributed revocation/atomic commit guarantee, no
protection against compromised host/provider/clock or rolled-back DB.
Signed history confirms the exact stored fictional effect, not external
proof of action. Run actual loopback HTTP against a separate DB,
including concurrent independent clients and lost response; logs retain
only digests and status, not raw prompt/payload.
