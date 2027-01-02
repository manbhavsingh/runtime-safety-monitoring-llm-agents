# V95: guarded asymmetric full broker-to-provider path

Integrate V94 provider-side actual policy Check with V92 native observation,
durable handoff and role separation. Provider accepts only paired exact
native commit ticket + issuer-signed policy guard; unguarded legacy route
permanently denied. Broker atomically persists the pair in its local pending
handoff only after actual fresh read/write checks. Scope is derived from
approved task and immutable actual authority, not supplied by actor or
worker; provider maps its own resource to exact policy object. One-shot
worker receives pair, payload and public verification key, no private key.
Native signed source receipt remains checked. Cancellation uses distinct
role, exact local handoff, and authenticated persisted pair. Reconciliation
never mints a new capability. Test stable, pre-mint and post-mint policy
revocation, in-flight cancel, history after revocation/expiry, fact/clock
race during mint, guard pair/role/tamper/downgrade. Preserve deliberate
remaining race after provider's final true policy Check; not distributed
atomicity. Actual OpenFGA and fictional local state only.
