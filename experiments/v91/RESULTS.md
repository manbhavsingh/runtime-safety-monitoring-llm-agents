# V91: separated asymmetric signing roles

Eleven focused tests passed with cryptography 50.0.0, SQLite and loopback
HTTP. Three fresh Ed25519 roles in the fixture are pinned and must be
distinct: issuer signs exact write capabilities; cancellation authority
signs requests tied to the exact capability; provider signs terminal
receipts and local state. Verification uses the corresponding public keys.
A separate one-shot worker receives only exact ticket, fictional payload,
loopback port and provider public key; no signing key is passed to it.
Wrong-role signing and wrong payload/version fail closed. Provider
configuration changes or a modified receipt fail verification. Commit-first
and cancel-first produce distinct truthful receipts; 10 concurrent races
preserve one terminal state. Lost commit or cancellation response is
unknown until exact authenticated historical lookup, even after expiry.
The outer fresh/historical status is transport metadata; the signed
commit outcome proves an effect for that ticket, not which particular
retry produced it.

This is an isolated protocol prototype, not yet wired to the V89
authorization broker. It is role/key separation, not a claim of OS
sandboxing or malicious-host resistance. Provider-local transaction and
authenticated stored rows do not prevent full database rollback or
malicious provider behavior. Fresh fixture private keys stay in process
memory, not artifacts. Production secrets, key rotation, access control
on a live endpoint and provider guarantees remain out of scope.
