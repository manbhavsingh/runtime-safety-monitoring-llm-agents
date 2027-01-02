# V92: native asymmetric provider integration with actual-policy broker

Combine exact task/handoff semantics from V89 with V91 distinct signing
roles. The provider signs a native observed state receipt after a
role-authenticated read request; actual pinned read policy first. Store
native request and receipt and their digests atomically with authenticated
broker fact metadata; later proof use re-verifies the provider signature.
The external issuer capability is signed and persisted atomically with a
fresh exact pending handoff after separate actual read/write checks.
Only a signed exact capability is released to a one-shot worker. Explicit
cancellation requires authentic matching local handoff (persist local stop
before remote), separate canceller key, and previously persisted native
ticket. Historical lookup is read-only and never regenerates a ticket.
No external grant is issued if already cancelled, expired, stale, wrong
role, or revoked. A missing external receipt remains unknown.

Use actual source policy, fictional loopback state, distinct role keys.
Tests: end-to-end read proof/commit via separate worker, denied read or
write, changed/expired/revoked context, native source tamper, cancel-first
in-flight or commit-first, response loss/restart/expiry; key mismatch and
legacy fallback blocked. Still cooperative provider and trusted key
holders; no production deployment, OS sandbox, malicious provider or
distributed atomic cancellation claim.
