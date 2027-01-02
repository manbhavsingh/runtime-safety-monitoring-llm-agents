# V91: separated asymmetric signing authorities for cooperative delivery

V89 uses one trusted fixture signing secret in broker and provider, so
actor/worker process separation alone does not cryptographically separate
signing roles. Prototype Ed25519 domain-separated exact issuance, explicit
cancellation, and provider-receipt roles. Provider receives only issuer and
canceller verification keys plus its own receipt private key; a delivery
worker receives only a single signed commit capability and its payload
and the public provider verification key. It cannot mint a new commit or
cancel capability or an authentic receipt. Private keys are fresh fixture
keys and never stored in output; SQLite provider state uses provider-signed
seals and pinned role configuration. No live provider/network effect. No
claim against malicious provider, malicious trusted host, compromised OS,
full DB rollback/deletion, or stolen authorized capability within its
bounded lease. Key rotation and production key storage are future work.

Test before implementation: normal commit and receipt, exact payload/version,
wrong signing role for commit/cancel and forged receipt, cancel-first and
commit-first, restart/expiry, lost responses and unknown, distinct role keys,
legacy/tampered provider state, and worker process receives no private key.
Use pinned cryptography 50.0.0 and standard-library HTTP/SQLite. Wire and
signature canonicalization are explicit, bounded; do not reuse V88 shared
HMAC signing material.
