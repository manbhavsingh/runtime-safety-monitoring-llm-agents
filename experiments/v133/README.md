# V133 — isolated, authenticated staging integration

This extension uses **a real Keycloak identity provider**, not a simulated identity service. The execution provider runs as a separate Python process over TLS and independently checks authorization before using the V128 atomic retail domain service. The clients and customer records are synthetic. Do not expose this research environment publicly or connect it to production accounts.

## Architecture

- Keycloak issues human access tokens using authorization code + S256 PKCE. The provider authenticates access tokens via confidential-client introspection over TLS; exact issuer, audience, authorized client, token type, subject mapping, and expiration are checked.
- An authenticated human session delegates a separate opaque, short-lived agent capability. Agent endpoints cannot approve or revoke. Human endpoints cannot directly execute writes. Human approval reviews the exact proposal and fingerprint, and the provider enforces the matching action, revision, expiry, owner, one-time approval, and transaction.
- The provider signs a commit receipt with Ed25519 in the same transaction as the state change and approval consumption. An independent verifier checks the signature and the final state. Provider restart discards active in-memory delegation; durable token-digest bindings also prevent reuse of the same identity access token until it expires.
- TLS is local with a temporary self-signed certificate trusted explicitly by the test clients; Keycloak dev mode also starts a loopback HTTP listener (all measured identity and provider traffic used HTTPS); Keycloak dev mode is NOT production mode.

## Reproduce in an isolated Linux cloud environment

Requires Java 21, Python 3.12+, OpenSSL, and Python cryptography. No GPU or paid model API. Download the official Keycloak archive into a new disposable path, verify the upstream release checksum, then run:

```bash
python -m pip install cryptography==50.0.0
curl -fLO https://github.com/keycloak/keycloak/releases/download/26.8.4/keycloak-26.8.4.tar.gz
echo '2668ac3b86df262d3ee1356ab90610606d2648ef7f0cce7b718d62be52e9f9cd  keycloak-26.8.4.tar.gz' | sha256sum -c -
tar -xzf keycloak-26.8.4.tar.gz
# from experiments/v133, point to the fresh extracted Keycloak directory
PYTHONPATH=../v128 python run_staging.py --keycloak /absolute/path/keycloak-26.8.4 --output /tmp/v133-results
```

The test runner makes ephemeral synthetic identities, credentials and keys and deletes the temporary database on exit. Use a dedicated Keycloak extraction; don't use an existing realm or installation. It generates unsigned test result rows and signed synthetic receipts. Signatures and proposal IDs vary on fresh runs; expected semantic outcomes and state should match.

## Boundaries

This is local staging, not a production deployment, human-user study, or evaluation of natural-language model intelligence. The client test script simulates explicit human approval via authenticated APIs; it is not a model or a real person. The service, identity provider, and test clients run as separate processes but on the same host/OS principal; a hostile process with filesystem access is outside the tested boundary. Identity checks at provider request entry are not atomically coupled to an out-of-band Keycloak revocation that happens after that check; local proposal and session revocation are enforced in the SQLite transaction. The signer is ephemeral, not a durable key-management solution. Distributed trust, process privileges, external production API conditional write support, user-facing secure approval UX, persistent revocation across external systems and key rotation, rate limits, and observability still need engineering. No production or broad-safety claim.

## References

- [Keycloak server configuration](https://www.keycloak.org/server/configuration)
- [Keycloak server administration guide](https://www.keycloak.org/docs/latest/server_admin/index.html)
- [RFC 9700 OAuth 2.0 security best current practice](https://datatracker.ietf.org/doc/html/rfc9700)
- [V128 benchmark-derived retail domain](../v128/REAL_APPLICATION.md)
